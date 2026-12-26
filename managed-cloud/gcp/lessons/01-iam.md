# GCP 01. IAM — 서비스 계정 impersonation과 거부 원인 찾기

[← GCP 00](00-project-guardrails.md) · [GCP 코스](../README.md) · [공통 강의 01](../../shared/lessons/01-iam.md) · [다음: GCP 02 네트워크 →](02-network.md)

프로그램에 읽기 권한만 줬는지 확인하려면 조회와 생성을 모두 시도해야 합니다. 서비스 계정의 권한을 잠시 위임받아(impersonation) 키 파일 없이 두 요청을 보냅니다. 거부 사유는 Policy Troubleshooter와 감사 로그에서 찾습니다.

## 1. GCP에서의 이름

| 공통 개념 | GCP |
| --- | --- |
| 사람 신원 | Google 계정 (`user:me@gmail.com`), Google 그룹 |
| 프로그램 신원 | Service account (`name@PROJECT.iam.gserviceaccount.com`) |
| 권한 묶음 | Role: 기본(`roles/viewer`·`editor`·`owner`) / 사전 정의(`roles/compute.viewer`) / 커스텀 |
| 연결 | IAM policy의 binding: `{role, members[], condition?}` — **리소스에 붙음** |
| 임시로 다른 신원 | Impersonation (`roles/iam.serviceAccountTokenCreator` 필요) |
| 거부 진단 | Policy Troubleshooter, Cloud Audit Logs |
| 과한 권한 찾기 | IAM Recommender (90일 사용 기록 기반) |

**그림 1-1. 논리 구조: 가장(impersonation)과 프로젝트 바인딩**

```mermaid
flowchart LR
    ME["user:나"] -- "serviceAccountTokenCreator<br/>(SA에 대한 바인딩)" --> SA["efl...-viewer SA"]
    SA -- "roles/viewer<br/>(프로젝트 바인딩)" --> P["Project"]
    P --> OK["compute.networks.list 허용"]
    P --> NO["compute.networks.create 거부"]
```

**그림 1-2. 물리 구조: 토큰을 받는 곳과 권한을 평가하는 곳**

```mermaid
flowchart TB
    subgraph PC["작업 PC"]
        GC["gcloud<br/>--impersonate-service-account"]
        UCRED[("사용자 자격 증명<br/>~/.config/gcloud")]
    end
    subgraph GOOGLE["Google Cloud"]
        IAMCRED["IAM Credentials API<br/>generateAccessToken"]
        IAMPOL[("IAM 정책<br/>프로젝트 · SA에 붙음")]
        COMPUTE["Compute Engine API<br/>권한 평가"]
        AUDIT[("Cloud Audit Logs")]
    end
    GC -->|"읽기"| UCRED
    GC -->|"SA 토큰 요청"| IAMCRED
    IAMCRED -->|"tokenCreator 확인"| IAMPOL
    GC -->|"SA 토큰으로 호출"| COMPUTE
    COMPUTE -->|"roles/viewer 확인"| IAMPOL
    COMPUTE -.->|"기록"| AUDIT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class GC,IAMCRED,COMPUTE proc
    class UCRED,IAMPOL,AUDIT store
```

**바인딩은 두 군데**에 있습니다. 프로젝트 IAM policy(SA가 프로젝트에서 무엇을 하나)와 SA 자신의 IAM policy(누가 이 SA가 될 수 있나).

## 2. 실습 비용

| 리소스 | 요금 | 공식 |
| --- | --- | --- |
| IAM·서비스 계정·Policy Troubleshooter | 무료 | [IAM 개요](https://cloud.google.com/iam/docs/overview) |
| Admin Activity 감사 로그 | 무료 (400일 보관) | [Cloud Logging 요금](https://cloud.google.com/stackdriver/pricing) |

## 3. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　역할과 부여 위치 → 주체별로 가능한 작업

1. **Skydive에 요청** “이 실습에서 ‘역할과 부여 위치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 1-1. 서비스 계정과 프로젝트 바인딩’입니다.
3. **결과 확인** **주체별로 가능한 작업**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** impersonation과 SA 키 파일 방식은 "유출되면 무엇이 새나"의 관점에서 어떻게 다른가요?

실행기 계획 · 기본 제외 8 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/gcp/labs/env.sh
ME=$(gcloud config get account)
SA="$PREFIX-viewer@$PROJECT.iam.gserviceaccount.com"; lab_save SA_VIEWER "$SA"
```

### LAB 1-1. 서비스 계정과 프로젝트 바인딩

<!-- lab: paid tier=cloud -->
```bash
gcloud iam service-accounts create "$PREFIX-viewer" --display-name="efl read-only"
gcloud projects add-iam-policy-binding "$PROJECT" \
  --member="serviceAccount:$SA" --role=roles/viewer --condition=None
gcloud projects get-iam-policy "$PROJECT" --flatten='bindings[].members' \
  --filter="bindings.members:$SA" --format='table(bindings.role, bindings.members)'
```

### LAB 1-2. 키 없이 그 계정이 되기 (impersonation)

<!-- lab: paid tier=cloud -->
```bash
gcloud iam service-accounts add-iam-policy-binding "$SA" \
  --member="user:$ME" --role=roles/iam.serviceAccountTokenCreator
sleep 60                                          # IAM 반영 대기

gcloud compute networks list --impersonate-service-account="$SA"                 # 성공 (default 네트워크)
gcloud compute networks create efl-denied --subnet-mode=custom \
  --impersonate-service-account="$SA" 2>&1 | tail -2                              # 거부
```

예상 오류: `Required 'compute.networks.create' permission for 'projects/.../global/networks/efl-denied'`. **어떤 권한이 빠졌는지**가 그대로 나옵니다.

### LAB 1-3. Policy Troubleshooter로 이유 확인

<!-- lab: paid tier=cloud -->
```bash
gcloud policy-intelligence troubleshoot-policy iam \
  "//cloudresourcemanager.googleapis.com/projects/$PROJECT" \
  --principal-email="$SA" --permission=compute.networks.create \
  --format='yaml(accessState, allowPolicyExplanation.allowAccessState)'
gcloud policy-intelligence troubleshoot-policy iam \
  "//cloudresourcemanager.googleapis.com/projects/$PROJECT" \
  --principal-email="$SA" --permission=compute.networks.list \
  --format='value(accessState)'
```

`compute.networks.create`는 `ACCESS_STATE_NOT_GRANTED`, `list`는 `ACCESS_STATE_GRANTED`입니다. 거부 정책(deny policy)이나 조직 정책이 막았다면 설명에 그 정책이 나옵니다.

### LAB 1-4. 감사 로그에서 거부 기록 찾기

<!-- lab: paid tier=cloud -->
```bash
sleep 60
gcloud logging read \
  "logName=\"projects/$PROJECT/logs/cloudaudit.googleapis.com%2Factivity\"
   AND protoPayload.authenticationInfo.principalEmail=\"$SA\"
   AND protoPayload.status.code=7" \
  --freshness=30m --limit=5 \
  --format='table(timestamp, protoPayload.methodName, protoPayload.status.message)'
```

`status.code=7`은 gRPC `PERMISSION_DENIED`입니다. impersonation으로 한 호출은 `protoPayload.authenticationInfo.serviceAccountDelegationInfo`에 **원래 사람(나)**이 남습니다.

<!-- lab: paid tier=cloud -->
```bash
gcloud logging read \
  "logName=\"projects/$PROJECT/logs/cloudaudit.googleapis.com%2Factivity\"
   AND protoPayload.authenticationInfo.principalEmail=\"$SA\"" \
  --freshness=30m --limit=1 --format=json \
  | jq '.[0].protoPayload.authenticationInfo'
```

### LAB 1-5. 키 파일 금지 정책과 IAM 추천

<!-- lab: paid tier=cloud -->
```bash
gcloud resource-manager org-policies describe iam.disableServiceAccountKeyCreation \
  --project="$PROJECT" --effective 2>/dev/null | head -5
gcloud iam service-accounts keys list --iam-account="$SA" --managed-by=user   # 비어 있어야 정상
gcloud recommender recommendations list --project="$PROJECT" --location=global \
  --recommender=google.iam.policy.Recommender --format='table(description, stateInfo.state)'
```

IAM 추천은 90일 사용 기록이 쌓여야 나옵니다. 새 프로젝트는 비어 있는 것이 정상입니다.

## 4. 정리

<!-- lab: paid tier=cloud -->
```bash
gcloud projects remove-iam-policy-binding "$PROJECT" --member="serviceAccount:$SA" --role=roles/viewer --condition=None
gcloud iam service-accounts delete "$SA" --quiet
```

## 5. 제약·함정

| 함정 | 설명 |
| --- | --- |
| `roles/editor` 남용 | 기본 역할은 너무 넓음. 사전 정의 역할을 우선 |
| 상속 | Folder·Organization에 준 역할이 프로젝트로 내려옴 → `get-iam-policy`에 안 보여도 권한이 있을 수 있음 (`gcloud asset analyze-iam-policy`) |
| 바인딩 조건 | `--condition`을 쓰면 정책 버전 3이 되어 이후 명령에 `--condition=None` 등 명시 필요 |
| 기본 Compute SA | 새 프로젝트의 기본 Compute Engine SA에 Editor가 자동 부여될 수 있음 → 운영에서는 전용 SA |

## 6. 문제 해결

| 증상 | 조치 |
| --- | --- |
| impersonation `Permission 'iam.serviceAccounts.getAccessToken' denied` | Token Creator 바인딩 누락 또는 반영 대기 |
| `gcloud projects add-iam-policy-binding` 409 충돌 | 동시에 정책을 바꿈 → 재시도 (etag) |
| 감사 로그가 비어 있음 | 시간 범위(`--freshness`), 로그 이름의 `%2F` 인코딩 |

## 7. 확인 문제

1. impersonation과 SA 키 파일 방식은 "유출되면 무엇이 새나"의 관점에서 어떻게 다른가요?
2. 프로젝트 IAM에 SA가 안 보이는데 그 SA가 리소스를 만들 수 있다면, 어디를 봐야 하나요?
