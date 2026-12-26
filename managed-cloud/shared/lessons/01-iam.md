# 01. IAM — 누가, 무엇을, 어디에 할 수 있나

[← 00 한눈에 보기](00-overview.md) · [학습 순서](../README.md) · [다음: 02 네트워크 →](02-network.md)

[용어 사전](../glossary.md#iam) · [3사 비교표](../comparison.md#iam)

누가 가상 머신을 새로 만들 수 있을까요? **IAM**은 사용자나 프로그램이 어떤 자원에 어떤 작업을 할 수 있는지 정합니다. 사람의 로그인과 프로그램의 접속을 구분하고, 장기 키를 저장하는 대신 짧게 유효한 자격 증명을 받는 방법을 비교합니다.

이 강의를 마치면:

- 세 클라우드의 권한 모델을 "신원 / 권한 묶음 / 연결 / 범위" 네 칸으로 비교합니다.
- 권한 거부 오류를 보고 "권한 부족 / 조직 정책 / 잘못된 범위" 중 무엇인지 구분합니다.
- 장기 키 대신 역할 위임(assume role, impersonation, managed identity)을 써 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Principal (주체) | 출입증을 받는 사람 | 권한을 부여할 대상입니다. 사용자, 그룹, 서비스 계정, 역할, 관리 ID 등이 해당합니다. |
| 권한 (permission / action) | 문 하나를 여는 열쇠 | 자원에 수행할 작업 하나를 가리킵니다. VM 생성은 서비스에 따라 `ec2:RunInstances`, `compute.instances.create`, `Microsoft.Compute/virtualMachines/write` 등으로 표시합니다. |
| Role / Policy | 열쇠 꾸러미 | 여러 작업의 권한을 묶어 부여합니다. AWS에서는 정책(policy), GCP와 Azure에서는 역할(role)을 사용합니다. |
| 바인딩 / 할당 | 꾸러미를 사람에게 주는 기록 | AWS: policy를 role에 붙임 / GCP: IAM policy binding / Azure: role assignment |
| Scope (범위) | 어느 건물에서 유효한가 | AWS: 정책의 Resource 칸 / GCP: Org·Folder·Project·리소스 / Azure: MG·Subscription·RG·리소스 |
| 서비스 계정 / 관리 ID | 로봇 직원 | 사람이 아닌 프로그램용 신원. 비밀번호 없이 토큰을 받음 |
| 역할 위임 | 임시 출입증 발급 | AWS `sts:AssumeRole`, GCP impersonation, Azure managed identity |
| Workload identity federation | 외부 출입증을 우리 회사 출입증으로 교환 | Kubernetes SA 토큰·GitHub OIDC 토큰을 클라우드 토큰으로 교환 |
| 거부 우선 | "출입 금지" 표지가 우선 | 명시적 Deny는 Allow보다 강함 (AWS policy, SCP, GCP deny policy, Azure deny assignment) |

## 2. 구조

**그림 1-1. 논리 구조: 신원 → 토큰 교환 → 권한 평가**

```mermaid
flowchart LR
    subgraph WHO["누가"]
        H["사람<br/>(SSO 로그인)"]
        W["프로그램<br/>(파드·VM·CI)"]
    end
    subgraph EXCH["토큰 교환"]
        T["STS / IAM Credentials /<br/>Entra ID 토큰"]
    end
    subgraph EVAL["권한 평가"]
        ORG["조직 가드레일<br/>SCP · Org Policy · Azure Policy"]
        POL["허용 기록<br/>policy · binding · assignment"]
        DENY["명시적 거부"]
    end
    R["리소스 API"]
    H --> T
    W -- "OIDC 토큰 / 메타데이터 서버" --> T
    T --> R
    R --> EVAL
    ORG --> POL --> DENY
```

**그림 1-2. 물리 구조: 자격 증명이 놓이는 곳과 토큰을 받는 곳**

```mermaid
flowchart TB
    subgraph PC["작업 PC"]
        CLI["클라우드 CLI"]
        CACHE[("SSO 토큰 캐시<br/>~/.aws/sso · gcloud · az 폴더")]
    end
    subgraph CLUSTER["K8s 노드 (VM)"]
        POD["파드 컨테이너"]
        SAT[("투영된 SA 토큰 파일<br/>/var/run/secrets/...")]
        MDS["메타데이터 서버<br/>169.254.169.254"]
    end
    STS["토큰 서비스 엔드포인트<br/>STS · IAM Credentials · Entra ID"]
    RAPI["리소스 API 엔드포인트<br/>권한 평가는 여기서"]
    CLI -->|"읽기"| CACHE
    CLI -->|"임시 자격 증명 교환"| STS
    POD -->|"읽기"| SAT
    POD -->|"OIDC 토큰 교환"| STS
    POD -->|"노드 신원 토큰 요청"| MDS
    CLI -->|"서명된 API 호출"| RAPI
    POD -->|"서명된 API 호출"| RAPI
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class CLI,POD,MDS proc
    class CACHE,SAT store
    class STS,RAPI ctrl
```

평가 순서는 클라우드마다 표현이 다르지만 원리는 같습니다. **명시적 거부 → 조직 가드레일 → 허용 기록이 있나 → 없으면 기본 거부.**

## 3. 동작 흐름 — 파드가 스토리지를 읽을 때

**그림 1-3. 동작 흐름: 파드가 스토리지를 읽을 때**

```mermaid
sequenceDiagram
    autonumber
    participant P as Pod (Kubernetes SA)
    participant K as 클러스터 OIDC 발급자
    participant S as 클라우드 토큰 서비스
    participant IAM as 권한 평가
    participant B as 스토리지 API
    P->>K: (자동) 프로젝션된 SA 토큰 받음
    P->>S: SA 토큰을 클라우드 토큰으로 교환 요청
    S->>S: 발급자·subject(ns/sa)·audience 검증, 신뢰 관계 확인
    S-->>P: 1시간짜리 클라우드 토큰
    P->>B: 객체 읽기 + 토큰
    B->>IAM: 이 역할/SA/ID가 읽기 권한 있나?
    IAM-->>B: 허용
    B-->>P: 데이터
```

클라우드별 이름: AWS는 **EKS Pod Identity**(또는 IRSA), GCP는 **GKE Workload Identity Federation**, Azure는 **AKS Workload ID**(Entra ID 페더레이션). 설정 LAB은 03 Kubernetes 강의에서 합니다.

## 4. 운영 작업 한눈에

| 작업 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 지금 나는 누구인가 | `aws sts get-caller-identity` | `gcloud auth list`, `gcloud config list` | `az account show`, `az ad signed-in-user show` |
| 프로그램용 신원 만들기 | `aws iam create-role` (trust policy) | `gcloud iam service-accounts create` | `az identity create` |
| 권한 주기 | `aws iam attach-role-policy` | `gcloud projects add-iam-policy-binding` | `az role assignment create` |
| 임시로 다른 신원 되기 | `aws sts assume-role` | `--impersonate-service-account` | managed identity / `az login --service-principal` |
| 왜 거부됐나 | `aws iam simulate-principal-policy`, CloudTrail | Policy Troubleshooter | `az role assignment list`, Activity log |
| 너무 넓은 권한 찾기 | IAM Access Analyzer | IAM Recommender | Entra ID 액세스 검토, Defender for Cloud 권장 |

## 5. 3사 차이 — 꼭 알아야 할 것

| 항목 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 권한을 붙이는 방향 | **신원에** 정책을 붙임 (리소스 정책도 있음) | **리소스(범위)에** "누가 어떤 역할" 바인딩 | **범위에** role assignment |
| 사람 신원 | IAM Identity Center(SSO) 권장, IAM 사용자는 비권장 | Google 계정 / Cloud Identity | Entra ID 사용자 |
| 두 종류의 권한 체계 | 하나 (IAM) | 하나 (IAM) | **둘: Entra ID 역할(디렉터리 관리) ≠ Azure RBAC(리소스 관리)** |
| 상속 | 없음 (Organization SCP는 상한선) | Org → Folder → Project → 리소스로 **허용이 상속** | MG → Subscription → RG → 리소스로 **할당이 상속** |
| 장기 키 | IAM 사용자 액세스 키 | SA 키 (JSON) | SP 비밀/인증서 |
| 반영 지연 | 수 초 (전역 복제) | 보통 수십 초~수 분 | 최대 수 분 (토큰 캐시) |

## 6. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　사용자와 서비스의 역할 → 각 주체가 조작할 수 있는 자원 범위

1. **Skydive에 요청** “이 실습에서 ‘사용자와 서비스의 역할’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문의 세 환경에서 같은 역할을 하는 항목을 한 줄씩 짝지어 보세요. 계정에 접속할 필요는 없습니다.
3. **결과 확인** ‘각 주체가 조작할 수 있는 자원 범위’에 해당하는 근거를 각 환경의 설명에서 찾아 표로 정리하세요. 실측이 필요한 칸은 비워 두세요.

**마무리 질문** GCP 프로젝트에 roles/viewer를 준 사용자가 같은 Folder의 다른 프로젝트도 볼 수 있나요? Folder에 줬다면?

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

| 클라우드 | LAB | 비용 |
| --- | --- | --- |
| AWS | [AWS 01 — 역할 위임과 거부 원인 찾기](../../aws/lessons/01-iam.md) | 0원 (IAM·STS 무료) |
| GCP | [GCP 01 — 서비스 계정 impersonation](../../gcp/lessons/01-iam.md) | 0원 |
| Azure | [Azure 01 — 관리 ID와 RBAC 범위](../../azure/lessons/01-iam.md) | 0원 |

세 LAB 모두 같은 실험입니다. **읽기 전용 신원을 만들고 → 그 신원으로 조회는 성공, 생성은 거부되는 것을 확인 → 거부 기록을 감사 로그에서 찾기.**

## 7. 제약사항

| 제약 | 내용 |
| --- | --- |
| 반영 지연 | 권한을 준 직후 바로 쓰면 거부될 수 있음. 재시도 루프에 `sleep`을 둠 |
| 범위 실수 | GCP·Azure는 상위 범위에 준 권한이 하위 전체로 상속됨. 실습은 Project·RG 범위로만 |
| 키 발급 금지 정책 | 회사 조직에서는 SA 키·IAM 사용자 키 생성이 조직 정책으로 막혀 있을 수 있음 (정상) |
| Azure 앱 등록 권한 | 테넌트 설정에 따라 일반 사용자는 서비스 주체를 못 만듦 → 관리 ID로 대체 |

## 8. 문제 해결

| 증상 | 의미 | 먼저 볼 곳 |
| --- | --- | --- |
| AWS `AccessDenied ... no identity-based policy allows` | 허용 정책 없음 | 붙은 정책, `simulate-principal-policy` |
| AWS `... with an explicit deny in a service control policy` | 조직 SCP가 막음 | Organization 관리자 |
| GCP `PERMISSION_DENIED: Permission 'x' denied on resource` | 바인딩 없음 또는 잘못된 프로젝트 | `gcloud config get project`, Policy Troubleshooter |
| GCP `constraints/... violated` | 조직 정책 위반 | `gcloud resource-manager org-policies list` |
| Azure `AuthorizationFailed ... does not have authorization to perform action` | RBAC 할당 없음 또는 범위 다름 | `az role assignment list --assignee` |
| Azure `RequestDisallowedByPolicy` | Azure Policy가 막음 | `az policy assignment list` |

## 9. 확인 문제

1. GCP 프로젝트에 `roles/viewer`를 준 사용자가 같은 Folder의 다른 프로젝트도 볼 수 있나요? Folder에 줬다면?
2. Azure에서 "전역 관리자(Global Administrator)"는 구독의 VM을 지울 수 있나요? (힌트: 두 권한 체계)
3. 파드에 액세스 키를 Secret으로 넣는 방식과 workload identity 방식의 차이를 "키 수명"과 "유출 시 범위"로 설명하세요.
4. `AccessDenied`와 `RequestDisallowedByPolicy`를 받았을 때 각각 누구에게 요청해야 하나요?

## 참고 자료

- [AWS IAM 정책 평가 로직](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html) · [EKS Pod Identity](https://docs.aws.amazon.com/eks/latest/userguide/pod-identities.html)
- [GCP IAM 개요](https://cloud.google.com/iam/docs/overview) · [서비스 계정 impersonation](https://cloud.google.com/iam/docs/service-account-impersonation) · [GKE Workload Identity Federation](https://cloud.google.com/kubernetes-engine/docs/concepts/workload-identity)
- [Azure RBAC 개요](https://learn.microsoft.com/azure/role-based-access-control/overview) · [Entra 역할과 Azure 역할의 차이](https://learn.microsoft.com/azure/role-based-access-control/rbac-and-directory-admin-roles) · [AKS Workload ID](https://learn.microsoft.com/azure/aks/workload-identity-overview)
- 비밀 저장소와의 경계: [Vault·OpenBao 인증 강의](../../../secrets-management/README.md)
