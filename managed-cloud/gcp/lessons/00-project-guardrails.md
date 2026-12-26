# GCP 00. 실습 프로젝트·결제 연결·예산 알림

[GCP 코스](../README.md) · [공통 강의 00](../../shared/lessons/00-overview.md) · [다음: GCP 01 IAM →](01-iam.md)

같은 사람이 만든 파일 저장 공간이라도 어느 프로젝트에 속하느냐에 따라 청구되는 곳이 달라질 수 있습니다. Google Cloud에서는 **프로젝트**에 자원을 만들고, 그 프로젝트와 연결된 **결제 계정**으로 요금을 청구하기 때문입니다. 결제 계정 하나에 여러 프로젝트가 연결될 수도 있습니다.

그렇다면 다른 프로젝트의 비용을 섞지 않고 이번 실습에서 쓴 금액만 어떻게 확인할까요? 연습용 프로젝트를 새로 만들고 결제 계정을 연결한 다음, 예산 설정의 `--filter-projects`에 그 프로젝트만 지정합니다.

여기서 만드는 **월 10달러 예산은 알림 전용**입니다. [알림만으로는 지출이 멈추지 않으므로](https://cloud.google.com/billing/docs/how-to/budgets) 실제 계정에 만들 저장 공간을 어떻게 찾아서 지울지까지 미리 살펴보세요. 첫 실습에서 만든 버킷은 오늘 정리하고, 프로젝트는 다음 실습에서 다시 씁니다.

## 1. GCP에서의 이름

| 공통 개념 | GCP |
| --- | --- |
| 프로젝트 | **Project**는 자원을 만들고 권한을 부여하는 단위입니다. 프로젝트 ID는 전 세계에서 고유하며 바꿀 수 없습니다. |
| 결제 계정 | Billing account 하나로 여러 프로젝트의 요금을 낼 수 있습니다. |
| 조직 | Organization → Folder (Google Workspace·Cloud Identity가 있을 때) |
| 기능 켜기 | 서비스 API 활성화 (`gcloud services enable`) — 꺼져 있으면 해당 리소스를 못 만듦 |
| 예산 | Cloud Billing budgets |
| 이름표 | Label (소문자 key=value, 청구 데이터에 자동 포함) |

**그림 0-1. 논리 구조: 결제 계정·프로젝트·예산·라벨**

```mermaid
flowchart LR
    BA["Billing account<br/>(결제 수단)"] -- "연결" --> P["Project efl...-lab"]
    BA --> BUD["Budget $10/월<br/>50%·90%·예측 100%"]
    P --> API["활성화한 API<br/>compute·container<br/>·sqladmin..."]
    P --> RES["리소스 (라벨 labid=...)"]
    DEL["gcloud projects delete"] -. "코스 끝" .-> P
```

**그림 0-2. 물리 구조: gcloud가 닿는 전역·리전 엔드포인트**

```mermaid
flowchart TB
    subgraph PC["작업 PC"]
        GC["gcloud CLI"]
        CONF[("~/.config/gcloud<br/>계정 · 기본 프로젝트")]
    end
    subgraph GOOGLE["Google Cloud"]
        CRM["Resource Manager (전역)<br/>프로젝트 생성·삭제"]
        BILLAPI["Cloud Billing API (전역)<br/>결제 연결 · 예산"]
        SU["Service Usage<br/>API 활성화"]
        subgraph REG["리전 us-central1"]
            RES["라벨 붙은 리소스"]
        end
    end
    GC -->|"읽기"| CONF
    GC -->|"projects create · delete"| CRM
    GC -->|"billing link · budgets create"| BILLAPI
    GC -->|"services enable"| SU
    GC -->|"생성"| RES
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class GC proc
    class CONF store
    class CRM,BILLAPI,SU ctrl
```

## 2. 실습 비용

| 리소스 | 요금 | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| 프로젝트·API 활성화·예산 | 무료 | — | [예산 문서](https://cloud.google.com/billing/docs/how-to/budgets) |
| Cloud Storage 버킷(빈 버킷, 몇 분) | 사실상 0원 | 항상 무료 5GB(미국 리전) | [Cloud Storage 요금](https://cloud.google.com/storage/pricing) |
| 신규 체험 | **$300 크레딧, 90일** | — | [Google Cloud 무료 프로그램](https://cloud.google.com/free/docs/free-cloud-features) |

## 3. 준비

[GCP 환경 준비](../environment.md)에서 `gcloud` 설치와 `gcloud auth login`을 마칩니다.

<!-- lab: skip reason="결제 계정 ID를 손으로 넣는 준비 블록(러너로 실행할 때는 export BILLING_ACCOUNT=... 후 실행)" -->
```bash
cd ~/engineering-foundations-lab
gcloud billing accounts list                     # ACCOUNT_ID 확인 (예: 0X0X0X-0X0X0X-0X0X0X)
export BILLING_ACCOUNT="0X0X0X-0X0X0X-0X0X0X"    # 본인 값으로
source managed-cloud/gcp/labs/env.sh
lab_save BILLING_ACCOUNT "$BILLING_ACCOUNT"
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　프로젝트와 결제 계정 → 예산 알림이 걸리는 비용 범위

1. **Skydive에 요청** “이 실습에서 ‘프로젝트와 결제 계정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 0-1. 나는 누구이고 어떤 설정인가’입니다.
3. **결과 확인** **예산 알림이 걸리는 비용 범위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** GCP에서 실습 리소스를 하나도 빠짐없이 정리하는 가장 확실한 방법은?

실행기 계획 · 기본 제외 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 0-1. 나는 누구이고 어떤 설정인가

<!-- lab: paid tier=cloud -->
```bash
gcloud auth list                                 # 활성 계정 앞에 *
gcloud config list                               # account, project(=환경 변수 값)
gcloud organizations list 2>/dev/null || echo "(조직 없음: 개인 계정)"
```

### LAB 0-2. 실습 프로젝트 만들고 결제 연결

<!-- lab: paid tier=cloud -->
```bash
gcloud projects create "$PROJECT" --name="efl managed cloud lab" --labels="$LABELS"
gcloud billing projects link "$PROJECT" --billing-account="$BILLING_ACCOUNT"
gcloud billing projects describe "$PROJECT"      # billingEnabled: true

PROJECT_NUMBER=$(gcloud projects describe "$PROJECT" --format='value(projectNumber)')
lab_save PROJECT_NUMBER "$PROJECT_NUMBER"

gcloud services enable compute.googleapis.com container.googleapis.com sqladmin.googleapis.com \
  monitoring.googleapis.com logging.googleapis.com cloudasset.googleapis.com \
  recommender.googleapis.com billingbudgets.googleapis.com cloudbilling.googleapis.com \
  iam.googleapis.com policytroubleshooter.googleapis.com servicenetworking.googleapis.com
gcloud services list --enabled --format='value(config.name)' | sort
```

API를 켜면 서비스 에이전트(Google이 관리하는 서비스 계정)가 프로젝트에 생깁니다. 03 GKE에서 다시 봅니다.

### LAB 0-3. 월 $10 예산 알림

아래는 달러 결제 예시입니다. [예산 통화는 결제 계정 통화와 일치해야 합니다](https://docs.cloud.google.com/billing/docs/reference/budget/rest/v1/billingAccounts.budgets). 원화 계정이면 실행 전에 금액과 이름을 함께 바꾸세요. 예를 들어 `--budget-amount=5000KRW`, `--display-name=efl-monthly-5000krw`로 지정할 수 있습니다. 알림은 지연될 수 있습니다.

<!-- lab: paid tier=cloud -->
```bash
gcloud billing budgets create --billing-account="$BILLING_ACCOUNT" \
  --display-name="efl-monthly-10usd" --budget-amount=10USD \
  --filter-projects="projects/$PROJECT" \
  --threshold-rule=percent=0.5 --threshold-rule=percent=0.9 \
  --threshold-rule=percent=1.0,basis=forecasted-spend
gcloud billing budgets list --billing-account="$BILLING_ACCOUNT" \
  --format='table(displayName, amount.specifiedAmount.units, thresholdRules[].thresholdPercent.list())'
```

기본 알림은 **결제 계정 관리자·사용자 역할을 가진 사람의 이메일**로 갑니다. 다른 주소로 받으려면 05 강의의 알림 채널을 `--notifications-rule-monitoring-notification-channels`로 연결합니다.

### LAB 0-4. 라벨 붙은 첫 리소스

<!-- lab: paid tier=cloud -->
```bash
BUCKET="gs://$PREFIX-first-$PROJECT_NUMBER"
gcloud storage buckets create "$BUCKET" --location="$REGION" --uniform-bucket-level-access
gcloud storage buckets update "$BUCKET" --update-labels="$LABELS"
gcloud storage buckets describe "$BUCKET" --format='yaml(labels,location)'
sleep 30; lab_resources                          # storage.googleapis.com/Bucket ... 보이면 성공
```

## 5. 정리

<!-- lab: paid tier=cloud -->
```bash
gcloud storage rm --recursive "$BUCKET"
# 프로젝트·예산은 코스 끝까지 유지. 코스 끝 정리(07)는 프로젝트 삭제:
# gcloud projects delete "$PROJECT"
```

## 6. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 프로젝트 ID 재사용 불가 | 지운 프로젝트 ID는 다시 못 씀. 그래서 `LAB_ID` 접미사를 붙임 |
| 삭제 유예 30일 | `projects delete` 후 30일간 복구 가능 상태. 과금은 즉시 멈추고 리소스는 종료됨 |
| 프로젝트 수 한도 | 신규 계정은 만들 수 있는 프로젝트 수가 적음(보통 수십 개) |
| 결제 연결 한도 | 결제 계정에 연결 가능한 프로젝트 수 한도 |

## 7. 문제 해결

| 증상 | 조치 |
| --- | --- |
| `billing account ... is not open` / `Cloud billing quota exceeded` | 결제 계정 상태, 연결된 프로젝트 수 |
| `SERVICE_DISABLED` | 해당 API를 `gcloud services enable` |
| 예산 생성 `PERMISSION_DENIED` | 결제 계정에 `roles/billing.admin` 또는 `billing.costsManager` 필요 |

## 8. 확인 문제

1. GCP에서 실습 리소스를 하나도 빠짐없이 정리하는 가장 확실한 방법은?
2. API를 켜지 않은 상태에서 `gcloud sql instances create`를 실행하면 어떤 오류가 나나요?
