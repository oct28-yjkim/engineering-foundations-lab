# 실습 비용 총정리 — 무엇이 얼마이고, 어떻게 지우나

[매니지드 클라우드 운영](../README.md) › [공통 강의](README.md) › 실습 비용

**확인일: 2026-12-06.** AWS는 공개 요금 오퍼 파일(`pricing.us-east-1.amazonaws.com`)과 요금 페이지, GCP는 공식 요금 페이지에서 숫자를 확인했습니다. Azure 요금 페이지는 가격을 스크립트로 불러와 이 환경에서 숫자를 읽지 못했기 때문에 "약"으로 표기했습니다. Azure 단가는 [Azure 06 LAB 6-5](../azure/lessons/06-cost.md)의 Retail Prices API 명령으로 직접 확인할 수 있습니다. 요금은 바뀌므로 실습 전에 각 링크를 다시 확인합니다.

## 신규 계정 혜택

| 클라우드 | 혜택 | 기간 | 출처 |
| --- | --- | --- | --- |
| AWS | 가입 $100 + 활동 보상 최대 $100 크레딧 (무료 플랜) | 6개월 또는 크레딧 소진 시 | [AWS Free Tier](https://aws.amazon.com/free/) · [발표](https://aws.amazon.com/about-aws/whats-new/2025/07/aws-free-tier-credits-month-free-plan) |
| GCP | $300 크레딧, Free Tier(e2-micro 미국 3개 리전, 로그 50GiB 등), GKE 월 $74.40 크레딧 | 90일 / 상시 | [Google Cloud 무료 프로그램](https://cloud.google.com/free/docs/free-cloud-features) |
| Azure | $200 크레딧, 12개월 무료(PostgreSQL B1ms 750시간 등), 상시 무료(AKS Free 티어) | 30일 / 12개월 / 상시 | [Azure 무료 서비스](https://azure.microsoft.com/pricing/free-services/) |

## AWS

리전 us-east-1 기준.

| 강의 | 과금 리소스 | 단가 | 1시간 예상 | 공식 요금 |
| --- | --- | --- | --- | --- |
| 00 | Budgets (2개까지 무료) | — | 0원 | [Budgets](https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/) |
| 01 | IAM·STS | 무료 | 0원 | — |
| 02 | NAT Gateway + EIP | $0.045/시간 + $0.045/GB, IPv4 $0.005/시간 | 약 $0.05 | [VPC](https://aws.amazon.com/vpc/pricing/) |
| 03 | EKS control plane + t3.medium×2 + EBS + NAT | $0.10 + $0.0416×2 + 약 $0.004 + $0.05 | 약 $0.24 | [EKS](https://aws.amazon.com/eks/pricing/) · [EC2](https://aws.amazon.com/ec2/pricing/on-demand/) |
| 04 | RDS db.t4g.micro + gp3 20GB (+복원본) | $0.016/시간 (Multi-AZ $0.032) | 약 $0.03 (+$0.02) | [RDS PostgreSQL](https://aws.amazon.com/rds/postgresql/pricing/) |
| 05 | 경보·로그 | 경보 월 $0.10, 로그 $0.50/GB (무료 경보 10개·로그 5GB) | 수 센트 | [CloudWatch](https://aws.amazon.com/cloudwatch/pricing/) |
| 06 | Cost Explorer API | 요청당 $0.01 | 약 $0.05 | [Cost Explorer](https://aws.amazon.com/aws-cost-management/aws-cost-explorer/pricing/) |
| 07 | 03·04 유지 | — | 약 $0.27 | — |
| 08 | IAM·STS·Organizations·SCP·Access Analyzer 정책 검사 | 무료 | 0원 | [IAM](https://aws.amazon.com/iam/pricing/) |
| 09 | TGW attachment×3 + Reachability Analyzer | attachment당 $0.05/시간 + $0.02/GB, 분석 1회 $0.10 | 약 $0.35 | [TGW](https://aws.amazon.com/transit-gateway/pricing/) · [VPC](https://aws.amazon.com/vpc/pricing/) |
| 10 | internal ALB + NLB (+09 TGW) | 각 $0.0225/시간 + LCU $0.008·NLCU $0.006 | 약 $0.20 | [ELB](https://aws.amazon.com/elasticloadbalancing/pricing/) |
| 11 | 사설 호스팅 영역 + ALB green | 영역 월 $0.50(12시간 안 삭제 시 무과금), 쿼리 백만 건당 $0.40 | 약 $0.22 | [Route 53](https://aws.amazon.com/route53/pricing/) |
| 12 | Flow Logs → CloudWatch Logs + 분석 3~4회 | 수집 $0.50/GB, 분석 1회 $0.10 | 약 $0.60 | [CloudWatch](https://aws.amazon.com/cloudwatch/pricing/) |
| 13 | CloudTrail 추적 + S3 + Athena + GuardDuty | 관리 이벤트 첫 사본 무료, Athena TB당 $5, GuardDuty 30일 무료 | 1센트 미만 | [CloudTrail](https://aws.amazon.com/cloudtrail/pricing/) · [Athena](https://aws.amazon.com/athena/pricing/) |
| 14 | Fargate 0.25vCPU·0.5GB×2 + ALB + 공인 IPv4×4 + KMS·Secrets | vCPU $0.04048·GB $0.004445/시간, ALB $0.0225, IPv4 $0.005, KMS 월 $1, 비밀 월 $0.40 | 약 $0.07 | [Fargate](https://aws.amazon.com/fargate/pricing/) |
| 15 | Glue 크롤러·ETL(G.1X×2) + Athena | DPU-시간 $0.44(크롤러 최소 10분, 잡 최소 1분), Athena TB당 $5 | 약 $0.15~0.30 | [Glue](https://aws.amazon.com/glue/pricing/) |
| 16 | Resolver 엔드포인트 ENI×4 + DNS Firewall + 쿼리 로그 | ENI $0.125/시간, 방화벽 쿼리 백만 건당 $0.60 | 약 $0.50 | [Route 53](https://aws.amazon.com/route53/pricing/) |
| 17 | StackSet(SNS·SSM·로그 그룹) | AWS 리소스 유형 무료 | 0원 | [CloudFormation](https://aws.amazon.com/cloudformation/pricing/) |
| 18 | CodePipeline V2 + CodeBuild small + ECR | 액션 분당 $0.002·빌드 분당 $0.005(각 월 100분 무료) | $0.05 미만 | [CodePipeline](https://aws.amazon.com/codepipeline/pricing/) · [CodeBuild](https://aws.amazon.com/codebuild/pricing/) |
| 19 | API Gateway HTTP·Lambda·SNS·SQS·EventBridge·Scheduler | HTTP API 백만 건당 $1, 나머지 무료 한도 | 0원 | [API Gateway](https://aws.amazon.com/api-gateway/pricing/) |
| 20 | Bedrock Haiku 호출 + SageMaker 학습 ml.m5.large + 서버리스 2GB | 토큰 단가, 학습 $0.115/시간, 서버리스 초당 $0.00004 | $0.05 미만 | [Bedrock](https://aws.amazon.com/bedrock/pricing/) · [SageMaker](https://aws.amazon.com/sagemaker/ai/pricing/) |
| 21 | CloudFront + WAF Web ACL + 규칙 3개 | CloudFront 무료 한도, WAF 월 $5 + 규칙 월 $1 + 요청 백만 건당 $0.60 | 약 $0.02 | [WAF](https://aws.amazon.com/waf/pricing/) |
| 22 | Control Tower(무료) + Config·조직 트레일·GuardDuty | Config 기록 항목당 $0.003, GuardDuty 30일 무료 | 월 몇 달러(계정·리전 수 비례). **멤버 계정은 폐쇄만 가능** | [Control Tower](https://aws.amazon.com/controltower/pricing/) · [Config](https://aws.amazon.com/config/pricing/) |

**코스 전체(하루, 03·04를 3~4시간 유지): 약 $2~3.** 업무 시나리오 08~13을 한 번에(약 4시간) 하면 **약 $1.5~2**가 추가됩니다. 09의 TGW는 켜 두면 하루 $3.6이므로 끝나면 [cleanup-scenarios.sh](../aws/labs/cleanup-scenarios.sh)를 실행합니다. 14~21은 약 **$1.5**이며 [cleanup-services.sh](../aws/labs/cleanup-services.sh)를 **먼저** 실행합니다(16의 엔드포인트가 시간당 $0.5로 가장 큼). 가장 큰 위험은 EKS·NAT를 지우지 않고 방치하는 것(월 약 $110 이상)입니다.

## GCP

리전 us-central1 기준.

| 강의 | 과금 리소스 | 단가 | 1시간 예상 | 공식 요금 |
| --- | --- | --- | --- | --- |
| 00·01 | 프로젝트·예산·IAM | 무료 | 0원 | — |
| 02 | Public NAT | VM당 $0.0014/시간(32대 이하) + 사용 외부 IP당 $0.005/시간 + $0.045/GiB | 사용 IP와 VM 수에 따라 달라짐 | [Cloud NAT](https://cloud.google.com/nat/pricing) |
| 03 | GKE 관리비 + e2-medium 2대 + pd-balanced 각 30GiB + NAT | 관리비 차감 후 $0.03350571×2 + $0.000136986×60 + $0.0014×2 + $0.005 | 약 $0.083 | [GKE](https://cloud.google.com/kubernetes-engine/pricing) · [VM](https://cloud.google.com/products/compute/pricing/general-purpose) · [디스크](https://cloud.google.com/compute/disks-image-pricing) |
| 04 | Cloud SQL db-f1-micro + SSD 10GB (+클론) | $0.0105/시간 (HA $0.021), SSD 약 $0.17/GiB-월 | 약 $0.013 (+$0.013) | [Cloud SQL](https://cloud.google.com/sql/pricing) |
| 05 | 로그·지표·알림 | 로그 50GiB/월 무료 | 0원~수 센트 | [Observability](https://cloud.google.com/stackdriver/pricing) |
| 06 | 조회 API | 무료 | 0원 | — |
| 07 | 03·04 유지 | — | 약 $0.096 | — |

### GCP 비용을 시간으로 계산하기

2026-12-13 확인. [운영 심화 08~21강](../gcp-reliability/README.md)의 로컬 실습은 0원입니다. 아래는 선택 실습을 위해 기본 강의의 자원을 유지할 때의 예산 예시입니다.

- GKE 관리비는 결제 계정당 매월 $74.40까지 지원됩니다. 존 Standard와 Autopilot의 관리비에 적용하며 노드·디스크와 리전 Standard 관리비에는 적용되지 않습니다. 크레딧이 없으면 시간당 $0.10을 더합니다.
- **실습 1회**에 GKE 2시간, DB 원본 2시간, 복구용 클론 30분, NAT 처리량 1GiB를 가정합니다. 합계는 $0.08303 × 2 + $0.01283 × 2.5 + $0.045 ≈ **$0.243**입니다. 달러당 1,500원 가정 시 세전 약 365원, 같은 실습 네 번은 약 1,459원입니다. 크레딧 소진 시 1회 약 665원입니다. 신규 체험 크레딧 차감 전 금액입니다.
- 두 노드와 DB 원본을 **24시간 더 유지하면 약 $2.30**이 추가됩니다. 네트워크 전송, 백업, 임시 추가 노드, 로그와 환율 차이는 별도입니다. 서울 리전 가격은 각 요금표에서 다시 선택하세요.
- [VPC 흐름 및 방화벽 로그](https://cloud.google.com/vpc/pricing)는 첫 구간 생성 비용이 $0.25/GiB입니다. [Cloud Logging의 네트워크 로그](https://cloud.google.com/products/observability/pricing)에 저장하면 $0.25/GiB가 추가됩니다. 일반 로그의 월 50GiB 무료 한도와 구별합니다.
- 실습 종료 시 클론과 원본, 클러스터, 디스크, NAT와 외부 IP를 확인하고 [06강](../gcp/lessons/06-cost.md)에서 잔여 자원을 점검합니다. 예산 알림만으로 지출이 자동 차단되지 않습니다.

## Azure

리전 eastus 기준. "약" 값은 Retail Prices API로 확인하세요.

| 강의 | 과금 리소스 | 단가 | 1시간 예상 | 공식 요금 |
| --- | --- | --- | --- | --- |
| 00·01 | RG·예산·RBAC·관리 ID | 무료 | 0원 | — |
| 02 | NAT Gateway + Standard 공인 IP | 약 $0.045/시간 + $0.045/GB, IP 약 $0.005/시간 | 약 $0.05 | [NAT Gateway](https://azure.microsoft.com/pricing/details/azure-nat-gateway/) · [공인 IP](https://azure.microsoft.com/pricing/details/ip-addresses/) |
| 03 | AKS Free 티어($0) + Standard_B2s×2 + 관리 디스크 + NAT | 약 $0.042×2 + 약 $0.014 + $0.05 | 약 $0.15 | [AKS](https://azure.microsoft.com/pricing/details/kubernetes-service/) · [Linux VM](https://azure.microsoft.com/pricing/details/virtual-machines/linux/) |
| 04 | PostgreSQL Flexible B1ms + 32GB (+복원본) | 무료 계정 12개월 750시간, 아니면 시간당 약 2센트 | 0원 (무료 계정) | [PostgreSQL Flexible](https://azure.microsoft.com/pricing/details/postgresql/flexible-server/) |
| 05 | Log Analytics 수집·Metric alert | 수집 GB당 약 $2.3 (월 5GB 무료) | 0원~수 센트 | [Azure Monitor](https://azure.microsoft.com/pricing/details/monitor/) |
| 06 | 조회 API | 무료 | 0원 | — |
| 07 | 03·04 유지 | — | 약 $0.15 | — |

**코스 전체(하루): 약 $1~2.** `az aks stop`으로 노드 요금을 멈출 수 있지만 NAT Gateway는 계속 과금됩니다.

## 정리 체크리스트

| 클라우드 | 코스 끝 정리 | RG·프로젝트 밖에 남는 것 |
| --- | --- | --- |
| AWS | `bash managed-cloud/aws/labs/cleanup.sh` → 마지막 출력의 남은 리소스 목록이 비었는지 | 예산(무료), 비용 할당 태그 설정 |
| GCP | `gcloud projects delete "$PROJECT"` | 예산(결제 계정 소속), 결제 계정 자체 |
| Azure | `az group delete --name "$RG" --yes` + Network Watcher flow log 삭제 | 예산(구독 소속), `NetworkWatcherRG` |

다음 날 한 번 더 확인합니다. 청구 데이터는 늦게 오므로 **비용 화면이 아니라 리소스 목록**으로 확인합니다([AWS 06 LAB 6-4](../aws/lessons/06-cost.md) · [GCP 06 LAB 6-2](../gcp/lessons/06-cost.md) · [Azure 06 LAB 6-3](../azure/lessons/06-cost.md)).
