# AWS — 매니지드 서비스 운영 LAB

<!-- reading:start -->

<a id="read"></a>

## 연습 계정을 따로 두면 무엇을 확인하기 쉬울까?

**What does a separate practice account make easier to check?**

**해설 / Reading**　입문 / Intro

훈련용 서버와 운영 서버에 같은 이름을 붙였습니다. 뒤늦게 변경 내역을 볼 때 이름만으로는 구별할 수 없습니다.

A test server and a production server share a name. The name alone cannot identify which one changed.

계정·리전·자원 식별자와 변경 시각을 묶어 기록하면 다른 환경의 사건을 배제할 수 있습니다. 분리한 계정에서도 비용 확인은 필요합니다.

Match the account, region, resource ID and time. A separate account makes attribution easier but still needs cost checks.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

감사 이벤트의 주체·대상·시각을 묶고 원인이 다른 요청을 배제한다.

Identify the actor, resource and time in an audit event.

[과제 자료 / Exercise material](lessons/13-cloudtrail-investigation.md) · [원리 더 읽기 / Further reading](lessons/00-account-guardrails.md) · [관련 글 / Related · GCP](../gcp/README.md#read)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [매니지드 클라우드 운영](../README.md) › AWS

> 개념은 [공통 강의](../shared/README.md)에서, 손은 여기서 움직입니다. 각 강의 위쪽의 "공통 강의" 링크로 개념 강의와 오갈 수 있습니다.

AWS CLI(`aws`)와 `eksctl`, `kubectl`만으로 **계정 가드레일 → IAM → VPC → EKS → RDS → CloudWatch → 비용 → 장애 훈련**을 순서대로 실습하고, 이어서 업무 시나리오(08~13)와 많이 쓰는 서비스(14~22) LAB을 합니다. 02에서 만든 VPC를 03(EKS)·04(RDS)가 이어서 쓰고, 07에서 03·04 리소스로 장애를 일으킨 뒤 정리 스크립트로 전부 지웁니다.

## 시작하기

| 순서 | 문서 | 내용 |
| --- | --- | --- |
| ① | [환경 준비](environment.md) | CLI·eksctl·kubectl 설치, SSO 로그인 |
| ② | [00 계정·예산·태그](lessons/00-account-guardrails.md) | **예산 알림을 먼저** 만듦 |
| 참고 | [labs/env.sh](labs/env.sh) | 모든 강의가 `source`하는 공통 변수·함수(`tagspec`, `lab_save`, `lab_resources`) |
| 참고 | [labs/cleanup.sh](labs/cleanup.sh) | 00~07 리소스 정리 |
| 참고 | [labs/net.sh](labs/net.sh) | 08~22가 추가로 `source`하는 함수(`wait_for`, `reach`, `probe`, `mk_alb`, `athena`, `logtail`, `lambda_role`) |
| 참고 | [labs/cleanup-scenarios.sh](labs/cleanup-scenarios.sh) | 08~13 리소스 정리(TGW·LB·Lambda·Route 53·추적) |
| 참고 | [labs/cleanup-services.sh](labs/cleanup-services.sh) | 14~21 리소스 정리. 16·14가 09·02의 VPC를 쓰므로 **가장 먼저** 실행 |

## 강의

| 강의 | 서비스 | 실습 내용 | 1시간 비용(us-east-1) |
| --- | --- | --- | --- |
| [00](lessons/00-account-guardrails.md) | STS·Budgets·태그 | 신원 확인, 월 $10 예산 알림, 태그 붙은 첫 리소스 | 0원 |
| [01](lessons/01-iam.md) | IAM·STS·CloudTrail | 읽기 전용 역할 위임, 거부 원인 찾기, 장기 키 점검 | 0원 |
| [02](lessons/02-network.md) | VPC·NAT·SG·Flow Logs | 2 AZ 공인/사설 서브넷, NAT, DB용 SG | 약 $0.05 (NAT) |
| [03](lessons/03-eks.md) | EKS·eksctl | 관리형 노드 그룹, 노드 수 조정, Pod Identity, control plane 업그레이드 | 약 $0.24 |
| [04](lessons/04-rds.md) | RDS PostgreSQL | 생성, 테이블 DROP 후 PITR 복원, 스냅샷, 재시작 | 약 $0.03 (+복원본) |
| [05](lessons/05-cloudwatch.md) | CloudWatch·SNS·CloudTrail | CPU 경보→이메일, Logs Insights, 감사 기록 | 수 센트 |
| [06](lessons/06-cost.md) | Cost Explorer·요금 파일 | 서비스·사용 유형별 비용, 태그 활성화, 고아 리소스 | 약 $0.05 (API) |
| [07](lessons/07-incident-drills.md) | 종합 | 노드 강제 종료, DB 재시작, 권한 회수, 할당량, 범인 찾기 | 03·04 유지 비용 |

### 업무 시나리오 LAB (운영에서 쓰는 리소스 기준)

09에서 만든 VPC 3개·TGW를 10~12가 이어서 쓰고, 13에서 12의 변경을 추적합니다. 순서와 이유는 [업무 기반 학습 경로](../learning-path.md)에 있습니다.

| 강의 | 서비스 | 실습 내용 | 1시간 비용(us-east-1) |
| --- | --- | --- | --- |
| [08](lessons/08-multi-account-iam.md) | Organizations·SCP·IAM·EKS 액세스 항목 | OU·SCP, 외부 ID 교차 계정 역할, 권한 경계, 정책 검사, 네임스페이스 권한 | 0원 |
| [09](lessons/09-transit-gateway.md) | Transit Gateway·Prefix List·Reachability | VPC 3개 허브 연결, TGW 라우팅 표로 구역 분리, 경로 분석 | 약 $0.35 |
| [10](lessons/10-nlb-alb.md) | internal ALB·NLB·Lambda | NLB가 ALB를 대상으로, 고정 IP 확인, NodePort 대상 비교 | 약 $0.20 |
| [11](lessons/11-weighted-dns-cutover.md) | Route 53 사설 영역 | 가중치 100/0 → 90/10 → 50/50 → 0/100, 롤백 | 약 $0.22 |
| [12](lessons/12-flowlogs-reachability.md) | VPC·TGW Flow Logs·Reachability | 대역 목록 삭제 장애 → REJECT 위치 → 막은 설정 → 버전 복구 | 약 $0.60 |
| [13](lessons/13-cloudtrail-investigation.md) | CloudTrail·S3·Athena·GuardDuty | 이벤트 기록 조사, 추적 → S3 수명 주기, SQL 조사, 샘플 탐지 | 1센트 미만 |

### 많이 쓰는 서비스 LAB (14~22)

실제 운영에서 "많이 씀"으로 분류된 서비스부터 채웠습니다. 14의 ECS 서비스를 18이 배포 대상으로, 09의 VPC를 16이 이어서 씁니다. 22는 실습 전용 계정에서만 합니다.

| 강의 | 서비스 | 실습 내용 | 1시간 비용(us-east-1) |
| --- | --- | --- | --- |
| [14](lessons/14-ecs-fargate.md) | ECS Fargate·ECR 풀스루 캐시·Secrets Manager·SSM·KMS·ALB·App Auto Scaling | 비밀값 주입·교체 재배포, 회로 차단기 롤백, CPU 목표 추적 | 약 $0.07 |
| [15](lessons/15-glue-athena.md) | Glue 카탈로그·크롤러·ETL, Athena, S3 | dt= 파티션 로그 → 표, JSON→Parquet 스캔 비교, MSCK | 약 $0.15~0.30(실행당) |
| [16](lessons/16-route53-resolver.md) | Route 53 Resolver·DNS Firewall·쿼리 로그·RAM | 도메인 차단, 아웃바운드·인바운드 엔드포인트로 사내 DNS 전달, 규칙 공유 | 약 $0.50(엔드포인트 4개) |
| [17](lessons/17-cloudformation-stacksets.md) | CloudFormation StackSet·변경 세트 | 2개 리전 배포, 리전별 덮어쓰기, 드리프트, service-managed | 0원 |
| [18](lessons/18-codepipeline.md) | CodeBuild·CodePipeline V2·ECR·ECS 배포 | 소스 zip → 이미지 → 롤링 배포, 빌드 실패 격리, 블루/그린 비교 | 약 $0.05 미만 |
| [19](lessons/19-events-messaging.md) | API Gateway HTTP·Lambda·SNS·SQS·EventBridge·Scheduler | 필터 구독, DLQ·redrive, 이벤트 규칙, 일정 | 0원(무료 한도) |
| [20](lessons/20-bedrock-sagemaker.md) | Bedrock(Converse·호출 로깅)·SageMaker(학습 잡·서버리스 추론) | 추론 프로필 선택, LiteLLM 연결, scikit-learn 학습·배포 | $0.05 미만 |
| [21](lessons/21-cloudfront-waf.md) | CloudFront OAC·S3·WAF | 비공개 버킷 CDN 공개, 캐시·무효화, 관리 규칙·속도 제한 | 약 $0.02 |
| [22](lessons/22-control-tower-landing-zone.md) | Control Tower·Organizations·RCP·Identity Center·GuardDuty 위임 | API로 랜딩 존, OU 등록, Account Factory, 컨트롤, 권한 세트 | 무료 + Config 등 월 몇 달러, **계정은 폐쇄만 가능** |

00~07을 하루에 몰아서 하면 약 **$2~3**, 08~13은 약 **$1.5~2**, 14~21은 약 **$1.5**(16 엔드포인트를 30분 안에 지울 때)입니다. 무료 플랜 신규 계정은 크레딧($100~200)으로 충당됩니다. 강의별 상세 요금과 근거 링크는 [실습 비용 총정리](../shared/cost.md#aws)에 있습니다.

## 다른 코스와의 연결

전화가 어떤 상담원에게 가는지 궁금하다면 [Amazon Connect 입문](../connect/README.md)에서 [가상 서점의 반품 1번](../connect/labs/bookshop.html)을 눌러 보세요. 계정 없이 대기열과 상담원 배정을 연습할 수 있습니다.

20강의 모델 호출을 익혔다면 [Amazon Bedrock 전체 지도](../bedrock/README.md)에서 다음 주제를 고르세요. 웹 화면에만 있는 주문은 [AgentCore Browser 8강](../../ai-agents/agentcore-browser/README.md)에서 직접 조회해 봅니다.

EC2 관리자에게도 원문을 숨겨야 한다면 [AWS Nitro Enclaves 12강](../nitro-enclaves/README.md)에서 실행 환경을 분리합니다. EKS를 이미 구성했다면 [07강 노드 배치](../nitro-enclaves/lessons/07-eks-node.md)부터 시작해도 됩니다.

계정이나 클러스터가 없어도 [AWS 운영 심화 23~32강](../aws-reliability/README.md)을 시작할 수 있습니다. 주문 한 건의 저장과 전달을 연결하려면 [26강 아웃박스](../aws-reliability/lessons/26-outbox.md)를 먼저 열어 보세요.

| 주제 | 이어지는 곳 |
| --- | --- |
| 같은 리소스를 코드로 | [Terraform](../../provisioning/terraform/README.md) (AWS provider로 02~04를 다시 만들어 보기) |
| GPU 인스턴스 선택·요금·Capacity Blocks | [GPU 용량 계획](../../ai-mlops/gpu-capacity-planning/README.md) |
| GPU 노드·추론 서빙 | [AI 추론](../../ai-inference/README.md)의 [클라우드 GPU 서빙](../../ai-inference/cloud-gpu-serving/README.md) |
| DB 내부 동작 | [PostgreSQL](../../databases/postgresql/README.md) |
| 비밀 관리 | [Vault·OpenBao](../../secrets-management/README.md) |

## LAB 실행과 정리

강의의 명령 블록에는 모두 비용 표시(`<!-- lab: paid tier=cloud -->`)가 붙어 있어, 공통 러너는 `--include-paid`를 줄 때만 실제 계정에서 실행합니다. 강의끼리 리소스를 이어 쓰므로(예: 02의 네트워크를 03~07이 사용) 강의 단위로 돌릴 때는 `--no-down`으로 정리를 미루고, 코스를 마칠 때 `lab_down`을 한 번 실행합니다.

```bash
python3 scripts/lab_run.py managed-cloud/aws --list                     # 블록별 실행 계획만(요금 없음)
python3 scripts/lab_run.py managed-cloud/aws 00 --include-paid --no-down # 00강을 실제 계정에서 실행(요금 발생)
source managed-cloud/aws/labs/env.sh && lab_down                        # 코스 끝: cleanup-services.sh → cleanup-scenarios.sh → cleanup.sh 순서로 LabId 태그 리소스 삭제
```

`lab_up`은 `aws`(SSO) 로그인과 리전을 확인하고, `lab_check`는 계정 호출 한 묶음이 되는지 봅니다. 계정 없이 명령 문법만 보려면 `python3 managed-cloud/shared/labs/check_cli.py managed-cloud/aws/lessons`를 실행합니다(가짜 자격 증명으로 CLI가 인자를 해석하는지만 검사). 검증 상태는 페이지 위 배지와 [lab.yaml](labs/lab.yaml)에 있습니다. 요금은 2026-12-06 기준 AWS 공개 요금 파일과 요금 페이지에서 확인했습니다.
