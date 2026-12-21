# 매니지드 클라우드 운영 — AWS · GCP · Azure

[전체 지도](../STUDY_GUIDE.md) › 매니지드 클라우드 운영

테스트용 서버를 한 시간만 쓰려고 만들었습니다. 작업을 끝내고 창을 닫으면 요금도 그때 멈출까요? 서버가 계속 켜져 있거나, 서버를 지운 뒤에도 디스크가 남아 있다면 비용이 이어질 수 있습니다.

먼저 [공통 00강](shared/lessons/00-overview.md)에서 자원을 어디에 만들고 사용량을 어떻게 확인하는지 읽으세요. 실제 실습은 쓰고 있는 클라우드 한 곳만 고릅니다. **예산 알림은 지출을 알려 주는 기능입니다.** 실습을 마치면 해당 강의의 정리 절차를 거쳐 남아 있는 자원까지 확인하세요.

| 경로 | 학습 범위 |
| --- | --- |
| [업무 기반 학습 경로](learning-path.md) | 운영에서 쓰는 AWS 서비스 9개 분류(컴퓨트·네트워크·데이터·분석·메시징·보안·거버넌스·CI/CD·관측·AI) + 다계정 구성, "많이 씀" 우선 LAB 순서 |
| [리소스 대응표](shared/service-map/README.md) | 실제 사용 AWS 서비스(●● 많이 씀·● 씀)와 GCP·Azure 대응, 기반·제약·사용 사례·요금, 다계정 구성(Control Tower·Organizations·Identity Center) |
| [공통 강의](shared/README.md) | 00 계정·가드레일 → 01 IAM → 02 네트워크 → 03 관리형 Kubernetes → 04 관리형 DB → 05 모니터링·로깅 → 06 비용 → 07 장애 대응, [3사 비교표](shared/comparison.md) |
| [AWS](aws/README.md) | IAM·VPC·EKS·RDS·CloudWatch·Cost Explorer LAB 00~07 + 업무 시나리오 LAB 08~13(멀티 계정 IAM·Transit Gateway·NLB→ALB·가중치 DNS·Flow Logs·CloudTrail) + 많이 쓰는 서비스 LAB 14~22(ECS·Glue·Athena·Resolver·StackSet·CodePipeline·이벤트·Bedrock·SageMaker·CloudFront·WAF·Control Tower) |
| [AWS 운영 심화](aws-reliability/README.md) | 23~32강 · 캐시와 주문 적체부터 재고 충돌, 결제 거절, 이벤트 계약, 배포 전 설정 검사까지 로컬에서 재현합니다. |
| [Amazon Bedrock](bedrock/README.md) | [75개 기능 목록](bedrock/reference.md) · [입문 8강](bedrock/README.md#practice) · [기능별 실습 57편](bedrock/labs/validation.md#cases) · [AgentCore 실전 9강](bedrock/README.md#agentcore) · [Browser 집중 연재 8강](../ai-agents/agentcore-browser/README.md) |
| [Amazon Connect](connect/README.md) | [가상 서점 고객센터](connect/labs/bookshop.html)에서 전화와 채팅을 받습니다. 이어서 주문 조회와 대기 시간 계산을 파이썬으로 연습합니다. 입문 4강은 AWS 계정 없이 따라갈 수 있습니다. |
| [AWS Nitro Enclaves](nitro-enclaves/README.md) | 12강 · 가상 주문 B-102로 실행 증명, EKS 노드와 파드 격리, Bedrock 도구 응답을 연습합니다. |
| [GCP](gcp/README.md) | IAM·VPC·GKE·Cloud SQL·Cloud Monitoring/Logging·Recommender, `gcloud` LAB 8개 |
| [GCP 운영 심화](gcp-reliability/README.md) | 08~21강 · 무중단 배포, 연결 한도, 스키마 변경, 트래픽 원복과 복구 판단을 로컬에서 연습합니다. |
| [Azure](azure/README.md) | Entra ID/RBAC·VNet·AKS·PostgreSQL Flexible·Azure Monitor·Cost Management, `az` LAB 8개 |
| [실습 비용 총정리](shared/cost.md) | 강의별 단가·무료 혜택·코스 전체 예상 비용·정리 체크리스트 |

## 학습 순서

운영 업무에 바로 쓰려면 [업무 기반 학습 경로](learning-path.md)를 따릅니다. 세 클라우드를 개념 축으로 고르게 배우려면 아래 순서입니다.

1. [공통 강의 00](shared/lessons/00-overview.md)을 읽고 클라우드 하나를 고릅니다. 신규 계정 혜택으로 보면 **GCP(크레딧 $300, GKE 관리 수수료 크레딧)**가 가장 저렴하고, Azure는 PostgreSQL·AKS control plane이 무료이며, AWS는 EKS·NAT 시간 요금이 커서 03을 한 번에 끝내는 계획이 필요합니다.
2. 고른 클라우드의 **환경 준비 → 00 LAB(예산 알림 먼저)**를 합니다.
3. 공통 강의 01~07을 하나 읽고 → 그 클라우드 LAB을 실행하는 식으로 번갈아 진행합니다. 02의 네트워크를 03·04가 이어서 쓰고, 07에서 03·04 리소스로 장애 훈련을 한 뒤 전체를 정리합니다.
4. 두 번째 클라우드는 같은 번호 LAB을 연달아 하며 [3사 비교표](shared/comparison.md)를 채워 봅니다.

모든 LAB은 bash(Ubuntu·Amazon Linux 공용)와 각 클라우드의 공식 CLI로 작성했습니다. Windows에서는 WSL2 Ubuntu나 각 클라우드의 Cloud Shell을 씁니다.

## 다른 카테고리와의 연결

| 카테고리 | 연결되는 주제 |
| --- | --- |
| [프로비저닝](../provisioning/README.md) | 같은 리소스를 Terraform으로 선언하기, 사설 클라우드(OpenStack)와 책임 범위 비교 |
| [AI 추론](../ai-inference/README.md) | 클라우드 GPU 노드·추론 서빙 ([클라우드 GPU 서빙](../ai-inference/cloud-gpu-serving/README.md)), 관리형 MLOps는 [MLOps](../ai-mlops/README.md) |
| [비밀 관리](../secrets-management/README.md) | DB 비밀번호·워크로드 자격 증명을 Vault·OpenBao로 |
| [관측](../observability/README.md) | 앱 오류(Sentry)·커널(eBPF) 관측과 클라우드 지표의 경계 |
| [서비스 네트워킹](../service-network/README.md) | 클러스터 안의 Gateway API·서비스 메시 |
| [데이터베이스](../databases/README.md) | PostgreSQL 내부 동작(WAL·복제·VACUUM)을 로컬에서 깊게 |

## LAB 실행과 검증

세 클라우드 강의의 명령 블록에는 비용 표시(`<!-- lab: paid tier=cloud -->`)가 붙어 있어 `python3 scripts/lab_run.py managed-cloud/aws 00 --include-paid --no-down`처럼 명시할 때만 실제 계정에서 실행됩니다. 클라우드마다 `labs/env.sh`의 `lab_up`(로그인 확인)·`lab_check`(계정 호출 확인)·`lab_down`(태그·프로젝트·리소스 그룹 단위 정리)이 있습니다. 계정 없이 확인할 수 있는 것은 [CLI 문법 검사 스크립트](shared/labs/check_cli.py)로, 강의의 `aws`(CLI 1.46)·`gcloud`(570.0.0)·`az`(2.94.0) 호출을 가짜 자격 증명으로 실행해 명령·옵션 이름을 확인합니다(이 검사로 실제 오류 10건을 찾아 고쳤습니다). 코스별 검증 상태는 각 README 위 배지에 있습니다. 요금은 2026-12-06 기준이며 [비용 총정리](shared/cost.md)에 근거 링크가 있습니다.
