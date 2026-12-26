# 00. 매니지드 클라우드 운영 한눈에 보기 — 무엇을 맡기고 무엇을 운영하나

[학습 순서](../README.md) · [다음: 01 IAM →](01-iam.md)

관리형 데이터베이스를 쓰면 클라우드 업체가 서버를 관리해 줍니다. 그런데 어제 실수로 지운 주문 한 건을 오늘 아침에 되살려야 한다면 어디까지 맡길 수 있을까요?

백업을 자동으로 만들어 주는 서비스라도 얼마 동안 보관할지, 어느 시점의 데이터가 필요한지, 복구한 주문이 맞는지 확인할 사람은 필요합니다. 권한과 비용도 마찬가지입니다. 예를 들어 실습이 끝나도 켜 둔 자원을 업체가 알아서 정리해 주지는 않습니다.

처음부터 세 클라우드에 가입할 필요는 없습니다. 우선 아래 비교표에서 평소 쓰는 클라우드 한 곳을 고르고, **어디에 자원을 만들고 누가 요금을 내는지** 찾아보세요. 실제로 실행할 때는 [실습 비용](../cost.md)과 정리 방법을 먼저 읽습니다. 예산 알림을 설정한 뒤 이름표를 붙인 자원 하나를 만들고, 그 이름표로 찾아서 정리해 보는 것이 첫 연습입니다.

[용어 사전](../glossary.md) · [3사 비교표](../comparison.md) · [실습 비용 총정리](../cost.md)

이 강의를 마치면:

- AWS·GCP·Azure의 계정·프로젝트·구독 계층을 같은 그림으로 설명합니다.
- "클라우드가 하는 일 / 내가 하는 일"을 서비스별로 나눌 수 있습니다.
- 첫 LAB에서 **예산 알림을 먼저 만들고** 태그(라벨)가 붙은 리소스 하나를 만들었다 지웁니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 매니지드 서비스 | 관리인이 있는 오피스텔 | 서버 설치나 운영체제·DB 엔진 패치 같은 작업을 클라우드 업체가 맡는 서비스입니다. 사용자는 필요한 설정을 지정합니다. |
| 책임 공유 모델 | 관리인은 건물, 입주자는 집 안 | 업체는 기반 시설을 보호하고 고객은 사용하는 자원의 권한과 데이터, 설정을 관리하는 방식입니다. |
| 리소스 계층 | 회사 → 부서 → 팀 금고 | AWS Organization → OU → Account / GCP Organization → Folder → Project / Azure Tenant → Management group → Subscription → Resource group |
| 리전(Region) | 도시 | 데이터센터 묶음이 있는 지역. 가격과 지원 서비스가 다름 |
| 가용 영역(Zone, AZ) | 도시 안의 건물 | 전원·냉각이 분리된 데이터센터. HA는 "여러 존에 나눠 두기" |
| Control plane | 관리 사무소 | API로 리소스를 만들고 바꾸는 쪽. 클라우드가 운영 |
| Data plane | 실제 집 | VM·파드·DB 데이터·패킷이 흐르는 쪽. 상당 부분이 고객 책임 |
| 태그 / 라벨 | 물건에 붙인 이름표 | 비용 집계, 정리 대상 찾기, 권한 조건에 쓰는 key=value |
| 예산 알림 | 카드 사용액 문자 | 월 비용이 정한 기준에 도달하면 이메일을 보냅니다. **알림만으로 자원 사용이나 과금이 멈추지는 않습니다.** |

## 2. 구조

세 클라우드 모두 "조직 → 결제 단위 → 리소스 묶음 → 리소스"의 네 층입니다. 이름과 경계가 조금씩 다릅니다.

**그림 0-1a. 논리 구조: AWS에서 리소스가 속한 계정 찾기**

```mermaid
flowchart LR
    O["Organization"] --> U["OU"] --> A["Account"] --> R["리전별 리소스"]
```

계정이 권한과 리소스를 구분하는 기본 경계입니다. 비용도 계정별로 확인할 수 있습니다.

**그림 0-1b. 논리 구조: GCP에서 프로젝트와 결제 계정 구분하기**

```mermaid
flowchart TB
    O["Organization"] --> F["Folder"] --> P["Project"]
    B["Billing account"] -.->|"결제 연결"| P
    P --> R["리소스"]
```

API 활성화와 리소스 관리는 프로젝트 단위입니다. 결제 계정은 프로젝트에 연결합니다.

**그림 0-1c. 논리 구조: Azure에서 구독과 리소스 그룹 구분하기**

```mermaid
flowchart TB
    T["Entra ID tenant"] --> M["Management group"]
    M --> S["Subscription"]
    S --> G["Resource group"]
    G --> R["리소스"]
```

테넌트는 사용자와 앱의 신원을 관리합니다. 결제와 한도는 구독에서, 함께 만들고 지울 리소스는 리소스 그룹에서 관리합니다.

**그림 0-2. 물리 구조: 리전·가용 영역과 control plane·data plane의 위치**

```mermaid
flowchart TB
    PC["작업 PC<br/>CLI · 자격 증명"]
    subgraph CLOUD["클라우드"]
        GLOBAL["전역 서비스 엔드포인트<br/>IAM · 결제 · DNS"]
        subgraph REGION["리전 (예: us-east-1 · us-central1 · koreacentral)"]
            RAPI["리전 API 엔드포인트<br/>control plane, 클라우드 운영"]
            subgraph AZA["가용 영역 A (데이터센터)"]
                VMA["VM · 노드 · DB 기본"]
            end
            subgraph AZB["가용 영역 B (데이터센터)"]
                VMB["VM · 노드 · DB 대기"]
            end
        end
    end
    PC -->|"HTTPS 서명 요청"| GLOBAL
    PC -->|"HTTPS 서명 요청"| RAPI
    RAPI -.->|"생성·변경 제어"| VMA
    RAPI -.->|"생성·변경 제어"| VMB
    VMA -.->|"복제"| VMB
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class RAPI,GLOBAL ctrl
    class VMA,VMB proc
    class PC ext
```

| 질문 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 비용이 청구되는 단위 | Account (Organization이면 관리 계정이 통합 결제) | Billing account (여러 Project 연결) | Subscription (Billing account 아래) |
| 리소스를 한 번에 지우는 단위 | 없음. 리소스별 삭제(또는 Account 해지) | **Project 삭제** | **Resource group 삭제** |
| 신원(사람)이 사는 곳 | IAM 사용자 / IAM Identity Center | Google 계정·Cloud Identity | Entra ID tenant |
| 리전 선택 | 대부분 리전 단위 리소스 (IAM·Route 53은 전역) | VPC·IAM은 전역, 서브넷·VM은 리전/존 | Resource group에도 위치가 있지만 안의 리소스는 다른 리전 가능 |

이 차이가 **LAB 정리 방법**을 결정합니다. GCP는 실습용 Project, Azure는 실습용 Resource group 하나를 지우면 대부분 끝납니다. AWS는 그런 상자가 없어서 **태그로 찾아 하나씩 지우는 스크립트**가 필요합니다([AWS 정리 스크립트](../../aws/labs/cleanup.sh)).

## 3. 동작 흐름 — CLI 명령 하나가 리소스가 되기까지

**그림 0-3a. 동작 흐름: 토큰 발급과 권한 확인**

```mermaid
sequenceDiagram
    autonumber
    participant U as 나 (aws / gcloud / az)
    participant ID as 인증 (STS / OAuth / Entra ID)
    participant API as 리소스 API (control plane)
    participant POL as 권한·정책 평가
    U->>ID: 자격 증명으로 토큰 요청
    ID-->>U: 짧게 사는 토큰
    U->>API: 생성 요청 + 토큰
    API->>POL: 이 신원이 이 작업을 이 리소스에 해도 되나?
    POL-->>API: 허용 / 거부(AccessDenied·403)
```

권한이 있어도 남은 한도가 부족하면 생성할 수 없습니다.

**그림 0-3b. 동작 흐름: 한도 확인부터 리소스 생성 완료까지**

```mermaid
sequenceDiagram
    autonumber
    participant U as 나 (aws / gcloud / az)
    participant API as 리소스 API (control plane)
    participant Q as 할당량(quota)
    participant DP as Data plane (실제 서버·네트워크)
    participant BILL as 과금·감사 로그
    API->>Q: 남은 한도 확인
    API->>DP: 비동기 생성 시작
    API-->>U: 요청 ID / 작업 ID (아직 "생성 중")
    API->>BILL: 감사 로그(누가·언제·무엇) 기록
    DP-->>API: 준비 완료 → 이때부터 시간당 과금
```

운영에서 자주 헷갈리는 점 세 가지:

1. **명령이 성공했다 ≠ 리소스가 준비됐다.** 대부분 비동기라서 `wait`, `--wait`, `operations describe`로 끝까지 확인해야 합니다.
2. **거부는 세 군데서 납니다.** 권한(IAM), 조직 정책(SCP·Organization Policy·Azure Policy), 할당량(quota). 오류 메시지 단어로 구분합니다(07 강의).
3. **과금은 "존재하는 시간"입니다.** 멈춘 VM의 디스크, 붙어 있지 않은 공인 IP, 아무도 안 쓰는 NAT 게이트웨이도 돈이 나갑니다(06 강의).

## 4. 운영 지도 — 이 코스의 8개 축

**강의별로 확인할 질문**

| 강의 | 운영 축 | 핵심 질문 |
| --- | --- | --- |
| 00 | 계정·가드레일 | 어디에 만들고, 비용 폭주를 어떻게 알아채나 |
| [01](01-iam.md) | IAM | 누가 무엇을 할 수 있나 |
| [02](02-network.md) | 네트워크 | 어디서 어디로 통신하나 |
| [03](03-kubernetes.md) | 관리형 Kubernetes | 클러스터를 어떻게 만들고 올리나 |
| [04](04-database.md) | 관리형 DB | 백업·복구·장애 조치를 어떻게 하나 |
| [05](05-observability.md) | 모니터링·로깅 | 무엇을 보고 언제 깨우나 |
| [06](06-cost.md) | 비용 관리 | 돈이 어디로 새나 |
| [07](07-incident-response.md) | 장애 대응 | 깨졌을 때 무엇부터 보나 |

**클라우드별 서비스 이름**

| 운영 축 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 계정·가드레일 | Account·Budgets | Project·Budgets | Subscription·RG·Budgets |
| IAM | IAM role·policy | IAM role binding·SA | Entra ID + Azure RBAC |
| 네트워크 | VPC·SG·NAT GW | VPC(전역)·방화벽·Cloud NAT | VNet·NSG·NAT GW |
| 관리형 Kubernetes | EKS | GKE | AKS |
| 관리형 DB | RDS | Cloud SQL | Azure DB for PostgreSQL |
| 모니터링·로깅 | CloudWatch·CloudTrail | Cloud Monitoring·Logging | Azure Monitor·Log Analytics |
| 비용 관리 | Cost Explorer | Billing reports·BigQuery export | Cost Management |
| 장애 대응 | Health Dashboard | Service Health | Service Health·Resource Health |

## 5. 책임 경계 — 서비스별로 누가 하나

| 일 | 관리형 Kubernetes | 관리형 DB | 고객이 놓치기 쉬운 것 |
| --- | --- | --- | --- |
| 하드웨어·가상화 | 클라우드 | 클라우드 | — |
| Control plane 가용성·패치 | 클라우드 (SLA는 유료 티어에서만인 경우 있음) | 클라우드 | AKS Free 티어는 SLA 없음 |
| 버전 업그레이드 **결정** | **고객** (지원 종료가 오면 강제 업그레이드 또는 연장 지원 요금) | 마이너 패치는 유지보수 창, 메이저는 **고객** | EKS·GKE 연장 지원은 시간당 요금이 6배 |
| 노드 OS·노드 업그레이드 | 고객이 트리거 (자동 옵션 있음) | 클라우드 | 노드 풀 버전이 컨트롤 플레인보다 많이 뒤처지면 업그레이드 불가 |
| 네트워크·방화벽 규칙 | 고객 | 고객 | DB 공인 접근을 0.0.0.0/0로 여는 실수 |
| 백업 정책·복구 **연습** | 고객 (etcd는 클라우드, 앱 데이터는 고객) | 자동 백업은 클라우드, 보존 기간·복구 테스트는 **고객** | 복구해 본 적 없는 백업 |
| 권한 | 고객 | 고객 | 장기 액세스 키 |
| 비용 | 고객 | 고객 | 끄지 않은 실습 리소스 |

비교 대상으로 [OpenStack 00 강의](../../../provisioning/openstack/lessons/00-overview-first-vm.md)를 보면, 사설 클라우드에서는 위 표의 "클라우드" 칸까지 전부 우리 일입니다.

## 6. LAB — 예산 알림 먼저, 그다음 첫 리소스

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　관리형 서비스의 책임 경계 → 공급자가 처리하는 일과 사용자가 검증할 일

1. **Skydive에 요청** “이 실습에서 ‘관리형 서비스의 책임 경계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문의 세 환경에서 같은 역할을 하는 항목을 한 줄씩 짝지어 보세요. 계정에 접속할 필요는 없습니다.
3. **결과 확인** ‘공급자가 처리하는 일과 사용자가 검증할 일’에 해당하는 근거를 각 환경의 설명에서 찾아 표로 정리하세요. 실측이 필요한 칸은 비워 두세요.

**마무리 질문** GCP에서 실습 리소스를 한 번에 정리하는 단위와 Azure에서 같은 역할을 하는 단위는 무엇인가요? AWS는 왜 태그 스크립트가 필요할까요?

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

**LAB 순서 규칙:** 어느 클라우드든 00 LAB의 **예산 알림부터** 만듭니다. 그 뒤 01~07을 진행하고, 매 LAB 끝의 정리 명령을 실행합니다.

| 클라우드 | 00 LAB | 이 LAB의 비용 |
| --- | --- | --- |
| AWS | [AWS 00 — 계정 확인·Budgets·태그](../../aws/lessons/00-account-guardrails.md) | 0원 (Budgets 처음 2개 무료, S3 잠깐 사용) |
| GCP | [GCP 00 — Project·결제 연결·Budgets](../../gcp/lessons/00-project-guardrails.md) | 0원 |
| Azure | [Azure 00 — 구독·Resource group·Budgets](../../azure/lessons/00-subscription-guardrails.md) | 0원 |

## 7. 제약사항

| 제약 | 내용 | 대응 |
| --- | --- | --- |
| 예산은 멈추지 않음 | 세 클라우드 모두 기본 예산은 알림만 보냄. 청구 데이터는 몇 시간 늦게 반영 | 매 LAB 끝에 정리 명령 실행, 시간 단위로 생각 |
| 무료 혜택은 조건부 | AWS 신규 크레딧 최대 $200·6개월, GCP $300·90일, Azure $200·30일 + 12개월 무료 서비스. 대상 리소스·리전이 정해져 있음 | 각 LAB의 비용 표에서 "무료 대상" 칸 확인 |
| 리전마다 가격·기능 다름 | 서울 리전은 미국 동부보다 대체로 비쌈 | 기본값은 미국 리전, 변수 하나로 바꿀 수 있게 작성 |
| 할당량 | 신규 계정은 vCPU·공인 IP 한도가 작음 | 07 강의의 할당량 확인 명령 |

## 8. 확인 문제

1. GCP에서 실습 리소스를 한 번에 정리하는 단위와 Azure에서 같은 역할을 하는 단위는 무엇인가요? AWS는 왜 태그 스크립트가 필요할까요?
2. EKS 클러스터를 만든 뒤 `kubectl`로 노드를 하나도 띄우지 않았다면 비용이 0일까요?
3. 예산 알림 메일을 받았을 때 리소스가 자동으로 멈추나요?
4. 관리형 DB의 자동 백업이 켜져 있으면 고객이 할 일은 없나요?

## 참고 자료

- [AWS 책임 공유 모델](https://aws.amazon.com/compliance/shared-responsibility-model/) · [Google Cloud 책임 공유](https://cloud.google.com/architecture/framework/security/shared-responsibility-shared-fate) · [Azure 책임 공유](https://learn.microsoft.com/azure/security/fundamentals/shared-responsibility)
- [AWS 리소스 계층(Organizations)](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_introduction.html) · [GCP 리소스 계층](https://cloud.google.com/resource-manager/docs/cloud-platform-resource-hierarchy) · [Azure 관리 그룹·구독·리소스 그룹](https://learn.microsoft.com/azure/cloud-adoption-framework/ready/azure-setup-guide/organize-resources)
- 무료 혜택: [AWS Free Tier](https://aws.amazon.com/free/) · [Google Cloud Free Program](https://cloud.google.com/free/docs/free-cloud-features) · [Azure 무료 서비스](https://azure.microsoft.com/pricing/free-services/)
