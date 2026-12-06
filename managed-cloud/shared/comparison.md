# AWS·GCP·Azure 비교표 — 같은 개념, 다른 이름과 경계

[매니지드 클라우드 운영](../README.md) › [공통 강의](README.md) › 3사 비교표

강의마다 흩어진 비교를 한 곳에 모았습니다. **이름만 다른 것**과 **동작·경계가 실제로 다른 것**(굵게 표시)을 구분해 읽습니다. 2026-12-06 기준 공식 문서로 확인했습니다.

## 계정·조직

| 항목 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 최상위 | Organization | Organization | Entra ID tenant + 루트 Management group |
| 중간 계층 | OU | Folder | Management group |
| 결제 단위 | Account (통합 결제는 관리 계정) | Billing account (프로젝트 연결) | Subscription (Billing account 아래) |
| 리소스 경계 | Account | Project | Subscription → **Resource group** |
| 한 번에 정리 | **없음 (태그 스크립트)** | **Project 삭제** | **Resource group 삭제** |
| 조직 가드레일 | SCP / RCP | Organization Policy | Azure Policy |
| 기능 켜기 | 대부분 기본 사용 가능 | **API 활성화 필요** | **리소스 공급자 등록 필요** |
| 이름표 | Tag (비용 할당 태그는 활성화 필요) | Label (소문자) | Tag (RG → 리소스 자동 상속 없음) |
| 강의 | [AWS 00](../aws/lessons/00-account-guardrails.md) | [GCP 00](../gcp/lessons/00-project-guardrails.md) | [Azure 00](../azure/lessons/00-subscription-guardrails.md) |

## IAM

| 항목 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 사람 신원 | IAM Identity Center(SSO), IAM 사용자 | Google 계정·Cloud Identity | Entra ID 사용자 |
| 프로그램 신원 | IAM Role | Service account | Managed identity / Service principal |
| 권한 묶음 | Policy (JSON 문서) | Role (권한 목록) | Role definition |
| 붙이는 방향 | **신원에 정책** (+ 리소스 정책) | **리소스에 바인딩** | **범위에 할당** |
| 상속 | 없음 (SCP가 상한) | Org → Folder → Project → 리소스 | MG → Subscription → RG → 리소스 |
| 권한 체계 수 | 1 | 1 | **2 (Entra 역할 ≠ Azure RBAC)** |
| 임시 신원 | `sts assume-role` | `--impersonate-service-account` | 관리 ID(Azure 안에서만), SP 로그인 |
| K8s 워크로드 신원 | EKS Pod Identity / IRSA | Workload Identity Federation (K8s SA를 직접 principal로) | Workload ID (관리 ID + 페더레이션 자격 증명) |
| 거부 진단 | `simulate-principal-policy`, 오류 문구의 "because ..." | Policy Troubleshooter | 오류 문구의 action·scope, `role assignment list` |
| 거부 오류 | `AccessDenied`, `UnauthorizedOperation` | `PERMISSION_DENIED` (code 7) | `AuthorizationFailed` |
| 강의 | [AWS 01](../aws/lessons/01-iam.md) | [GCP 01](../gcp/lessons/01-iam.md) | [Azure 01](../azure/lessons/01-iam.md) |

## 네트워크

| 항목 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 가상 네트워크 범위 | 리전 | **전역** | 리전 |
| 서브넷 범위 | **AZ** | 리전 | 리전 |
| 인터넷 출구 | IGW를 만들어 라우팅 | 기본 경로 자동 | 새 VNet은 사설 서브넷이 기본(최신 API) |
| 사설 출구 | NAT Gateway (AZ별, 시간당 $0.045) | Cloud NAT (**VM 수 기준**, VM당 $0.0014) | NAT Gateway (시간당 과금) |
| 방화벽 | Security Group(리소스) + NACL(서브넷) | VPC 방화벽 규칙(네트워크 전체, 태그·SA 대상) | NSG(서브넷·NIC) |
| 규칙 순서 | SG는 허용만 (순서 없음) | 우선순위 숫자 | 우선순위 숫자(100~4096) |
| 서브넷 예약 IP | 5 | 4 | 5 |
| K8s Pod IP | VPC 서브넷 IP 직접 (VPC CNI) | 서브넷 보조 대역 | Overlay 대역 (CNI Overlay) |
| 흐름 기록 | VPC Flow Logs | 서브넷 Flow Logs | VNet flow logs (Network Watcher) |
| 강의 | [AWS 02](../aws/lessons/02-network.md) | [GCP 02](../gcp/lessons/02-network.md) | [Azure 02](../azure/lessons/02-network.md) |

## 관리형 Kubernetes

| 항목 | EKS | GKE | AKS |
| --- | --- | --- | --- |
| control plane 요금 | $0.10/시간 | $0.10/시간, **존 클러스터 1개분 월 크레딧** | **Free 티어 $0**(SLA 없음), Standard·Premium 유료 |
| 연장 지원 | $0.60/시간 | $0.60/시간 (Extended 채널) | Premium + LTS |
| 노드 묶음 | Managed node group (ASG) | Node pool (MIG) | Node pool (VMSS) |
| 노드 리소스 위치 | 내 계정 | 내 프로젝트 | **별도 `MC_*` 리소스 그룹** |
| 노드까지 위임 | Auto Mode | Autopilot | Automatic |
| 클러스터 접근 | Access entry | IAM + RBAC | Entra ID + Azure RBAC / K8s RBAC |
| 생성 도구(LAB) | `eksctl` (CloudFormation) | `gcloud container` | `az aks` |
| 클러스터 멈추기 | 없음 | 없음 | **`az aks stop`** |
| 노드 VM 삭제 시 | ASG가 **새 이름**의 노드 생성 | MIG가 **같은 이름**으로 재생성 | 자동 복구가 재부팅·재이미지 |
| 강의 | [AWS 03](../aws/lessons/03-eks.md) | [GCP 03](../gcp/lessons/03-gke.md) | [Azure 03](../azure/lessons/03-aks.md) |

## 관리형 DB

| 항목 | RDS for PostgreSQL | Cloud SQL for PostgreSQL | Azure DB for PostgreSQL Flexible |
| --- | --- | --- | --- |
| LAB 크기·단가 | db.t4g.micro $0.016/시간 | db-f1-micro $0.0105/시간 | B1ms, **무료 계정 12개월 750시간** |
| 공인 접근 제어 | 보안 그룹 | Authorized networks | 방화벽 규칙 |
| PITR 명령 | `restore-db-instance-to-point-in-time` | `sql instances clone --point-in-time` | `flexible-server restore --restore-time` |
| PITR 결과 | 새 인스턴스 | 새 인스턴스 | 새 서버 |
| HA | Multi-AZ | Regional | 영역 중복 (**Burstable 불가**) |
| 멈추기 | `stop-db-instance` (7일 후 자동 시작) | `activation-policy NEVER` (자동 시작 없음) | `stop` (7일 후 자동 시작) |
| 설정 변경 | Parameter group | Database flags (**덮어쓰기**) | Server parameters |
| 라벨·태그 CLI | `--tags` | **GA `gcloud sql`에 라벨 옵션 없음** (API로) | `--tags` |
| 강의 | [AWS 04](../aws/lessons/04-rds.md) | [GCP 04](../gcp/lessons/04-cloud-sql.md) | [Azure 04](../azure/lessons/04-postgresql.md) |

## 모니터링·로깅

| 항목 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 지표 | CloudWatch Metrics | Cloud Monitoring | Azure Monitor Metrics |
| 로그 | CloudWatch Logs (**기본 보존 무기한**) | Cloud Logging (`_Default` 30일) | Log Analytics (**진단 설정 필요**) |
| 쿼리 | Logs Insights | Logging query language | KQL |
| 알림 경로 | SNS (이메일 구독 확인 필요) | Notification channel | Action group |
| 감사 | CloudTrail (90일 무료) | Admin Activity (400일 무료) | Activity log (90일) |
| 무료 로그 | 5GB/월 | 50GiB/프로젝트/월 | 5GB/결제 계정/월 |
| 강의 | [AWS 05](../aws/lessons/05-cloudwatch.md) | [GCP 05](../gcp/lessons/05-observability.md) | [Azure 05](../azure/lessons/05-monitor.md) |

## 비용

| 항목 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 비용 조회 API | Cost Explorer (**요청당 $0.01**) | BigQuery 청구 내보내기 (SQL) | Cost Management query (무료) |
| 단가 조회 | 공개 오퍼 파일 / Price List API | Cloud Billing Catalog API | Retail Prices API (인증 불필요) |
| 권장 | Compute Optimizer, Trusted Advisor | Recommender | Advisor |
| 신규 혜택 | 최대 $200 크레딧, 6개월 | $300, 90일 | $200, 30일 + 12개월 무료 서비스 |
| 함정 | NAT·EIP·연장 지원 | 리전 클러스터는 크레딧 제외 | **"중지됨" VM은 과금, 할당 해제 필요** |
| 강의 | [AWS 06](../aws/lessons/06-cost.md) | [GCP 06](../gcp/lessons/06-cost.md) | [Azure 06](../azure/lessons/06-cost.md) |

## 장애 대응

| 항목 | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 공개 상태 | AWS Health Dashboard | Google Cloud Service Health | Azure status |
| 내 계정 맞춤 | AWS Health (API는 Business 지원 이상) | Personalized Service Health API | Service Health·**Resource Health** API |
| 할당량 조회 | `service-quotas get-service-quota` | `compute regions describe` | `vm list-usage` |
| 할당량 오류 | `VcpuLimitExceeded` | `Quota 'CPUS' exceeded` | `exceeding approved ... Cores quota` |
| 재고 부족 오류 | `InsufficientInstanceCapacity` | `ZONE_RESOURCE_POOL_EXHAUSTED` | `AllocationFailed`, `SkuNotAvailable` |
| 강의 | [AWS 07](../aws/lessons/07-incident-drills.md) | [GCP 07](../gcp/lessons/07-incident-drills.md) | [Azure 07](../azure/lessons/07-incident-drills.md) |
