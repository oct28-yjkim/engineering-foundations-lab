# 업무 기반 학습 경로 — 많이 쓰는 서비스부터

[전체 지도](../STUDY_GUIDE.md) › [매니지드 클라우드 운영](README.md) › 업무 기반 학습 경로

> 운영에서 실제로 쓰는 AWS 서비스를 9개 분류로 나누고, **많이 쓰는 것(●●)부터** LAB을 배치했습니다. 각 단계는 "AWS에서 손으로 해 보기 → 대응표로 GCP·Azure의 기반·제약·사용 사례 비교"로 끝납니다. 서비스별 대응·요금은 [리소스 대응표](shared/service-map/README.md)에 있습니다.
>
> 표시: **●● 많이 씀** · **● 씀**

## 한눈에 보기

로컬에서 먼저 실험하려면 [AWS 운영 심화](aws-reliability/README.md)를 이용하세요. 데이터 단계에서는 [캐시와 DB 부하](aws-reliability/lessons/23-cache.md), 메시징 단계에서는 [밀린 주문 해소 시간](aws-reliability/lessons/24-backlog.md), AI 단계에서는 [검색 근거와 답변 평가](../ai-agents/rag-evaluation/README.md)를 직접 확인할 수 있습니다.

**그림 0-1. 논리 구조: 영역 0~9 학습 순서**

```mermaid
flowchart LR
    G["0 다계정·권한"] --> C["1 컴퓨트"] --> N["2 네트워크"] --> D["3 데이터"]
    D --> A["4 분석"] --> M["5 메시징·이벤트"] --> S["6 보안·거버넌스"]
    S --> CI["7 CI/CD·운영 도구"] --> O["8 관측·감사·장애"] --> AI["9 AI"]
```

## 단계별 서비스·LAB

| 단계 | 서비스 (●● 많이 씀 · ● 씀) | 개념 | AWS LAB (우선순위 순) | 대응표(GCP·Azure) | 실습 비용 |
| --- | --- | --- | --- | --- | --- |
| 0 다계정·권한 | ●● IAM, ●● CloudFormation StackSet, ● Organizations·SCP, ● IAM Identity Center, Control Tower | [공통 00](shared/lessons/00-overview.md)·[01](shared/lessons/01-iam.md) | [00](aws/lessons/00-account-guardrails.md) → [01](aws/lessons/01-iam.md) → [08 멀티 계정 IAM](aws/lessons/08-multi-account-iam.md) → [22 Control Tower·랜딩 존](aws/lessons/22-control-tower-landing-zone.md) | [다계정 구성](shared/service-map/11-multi-account.md) · [보안·거버넌스](shared/service-map/06-security-governance.md#iam) | 0원(22는 하루 약 $0.1~0.3, 계정 생성은 되돌리기 어려움) |
| 1 컴퓨트 | ●● ECS, ●● EC2·EBS·ASG, ●● ECR, ●● Lambda, ●● API Gateway, ● EKS, ● Step Functions, ● Amplify | [공통 03](shared/lessons/03-kubernetes.md) | [14 ECS Fargate](aws/lessons/14-ecs-fargate.md) → [03 EKS](aws/lessons/03-eks.md) | [컴퓨트](shared/service-map/03-compute-serverless.md) | 약 $0.07/시간(14), EKS 약 $0.6 |
| 2 네트워크 | ●● VPC·SG, ●● ELB(ALB·NLB), ●● Transit Gateway, ●● Route 53 Resolver, ●● CloudFront, ● Route 53, ● Site-to-Site VPN | [공통 02](shared/lessons/02-network.md) | [02](aws/lessons/02-network.md) → [09 TGW](aws/lessons/09-transit-gateway.md) → [10 NLB→ALB](aws/lessons/10-nlb-alb.md) → [16 Resolver·DNS Firewall](aws/lessons/16-route53-resolver.md) → [11 가중치 DNS](aws/lessons/11-weighted-dns-cutover.md) → [21 CloudFront·WAF](aws/lessons/21-cloudfront-waf.md) | [네트워크](shared/service-map/01-network.md) · [트래픽·DNS·엣지](shared/service-map/02-traffic-dns.md) | 약 $1.5 (16 엔드포인트 $0.5/시간 주의) |
| 3 데이터 | ●● S3, ●● RDS·Aurora, ●● ElastiCache, ● DynamoDB, ● DocumentDB, ● EFS, ● OpenSearch | [공통 04](shared/lessons/04-database.md) | [04 RDS](aws/lessons/04-rds.md) | [데이터](shared/service-map/04-data.md) · 리포 [OpenSearch](../search/opensearch/README.md) | 약 $0.1 |
| 4 분석 | ●● Glue(카탈로그·잡·크롤러), ●● Athena, ● Redshift | — | [15 Glue·Athena](aws/lessons/15-glue-athena.md) → [13 CloudTrail+Athena](aws/lessons/13-cloudtrail-investigation.md) | [분석](shared/service-map/08-analytics.md) · 리포 [ClickHouse](../databases/clickhouse/README.md)·[DuckDB](../databases/duckdb/README.md) | 약 $0.3 |
| 5 메시징·이벤트 | ●● EventBridge(+Scheduler), ●● SNS, ●● SQS, ● Firehose, ● Kinesis, ● MSK | — | [19 API GW→SNS→SQS→Lambda](aws/lessons/19-events-messaging.md) | [메시징·이벤트](shared/service-map/05-messaging-events.md) · 리포 [Kafka](../streaming/kafka/README.md) | 0원(무료 한도) |
| 6 보안·거버넌스 | ●● KMS, ●● Secrets Manager, ●● ACM, ● WAF, ● Config, ● Backup, ● CloudTrail, ● Resource Explorer | [공통 01](shared/lessons/01-iam.md) | [14-2 KMS·Secrets](aws/lessons/14-ecs-fargate.md#lab-14-2) → [21-4 WAF](aws/lessons/21-cloudfront-waf.md#lab-21-4-waf-web-acl-us-east-1-cloudfront-범위) → [22 조직 보안 서비스](aws/lessons/22-control-tower-landing-zone.md) | [보안·거버넌스](shared/service-map/06-security-governance.md) · 리포 [비밀 관리](../secrets-management/README.md) | 약 $0.05 |
| 7 CI/CD·운영 도구 | ●● CodeBuild·CodePipeline·CodeDeploy, ●● CloudFormation(StackSet), ●● SSM(Parameter·Document) | [공통 06](shared/lessons/06-cost.md) | [18 CodePipeline→ECS](aws/lessons/18-codepipeline.md) → [17 StackSet](aws/lessons/17-cloudformation-stacksets.md) → [06 비용](aws/lessons/06-cost.md) | [CI/CD·운영 도구](shared/service-map/09-delivery-operations.md) · 리포 [Terraform](../provisioning/terraform/README.md) | 약 $0.05 |
| 8 관측·감사·장애 | ●● CloudWatch Logs·알람, ● CloudTrail, VPC Flow Logs, Reachability | [공통 05](shared/lessons/05-observability.md)·[07](shared/lessons/07-incident-response.md) | [05](aws/lessons/05-cloudwatch.md) → [12 Flow Logs·Reachability](aws/lessons/12-flowlogs-reachability.md) → [13 CloudTrail](aws/lessons/13-cloudtrail-investigation.md) → [07 장애 훈련](aws/lessons/07-incident-drills.md) | [관측](shared/service-map/07-observability.md) | 약 $0.9 |
| 9 AI | ● Bedrock, ● SageMaker (+EKS 위 LiteLLM·Qdrant·TEI) | — | [20 Bedrock·SageMaker](aws/lessons/20-bedrock-sagemaker.md) | [AI](shared/service-map/10-ai.md) · 리포 [LiteLLM](../ai-inference/litellm/README.md)·[MLOps](../ai-mlops/README.md) | $0.05 미만 |

비용은 각 LAB을 끝나자마자 정리했을 때의 값입니다. 근거와 단가는 [실습 비용 총정리](shared/cost.md#aws)에 있습니다. 정리 순서는 `cleanup-services.sh`(14~21) → `cleanup-scenarios.sh`(08~13) → `cleanup.sh`(00~07)이고, 22는 강의 안의 정리 절차를 따릅니다(계정 폐쇄는 스크립트로 하지 않음).

## "많이 씀"만 빠르게: 추천 순서 (약 2~3일)

| 순서 | LAB | 왜 먼저 |
| --- | --- | --- |
| 1 | [14 ECS Fargate](aws/lessons/14-ecs-fargate.md) | ECS·ECR·ALB·Secrets Manager·SSM·KMS·CloudWatch Logs를 한 번에 엮음 |
| 2 | [18 CodePipeline](aws/lessons/18-codepipeline.md) | 14의 서비스를 그대로 배포 대상으로 씀 |
| 3 | [19 이벤트·메시징](aws/lessons/19-events-messaging.md) | API Gateway·Lambda·SNS·SQS·EventBridge·Scheduler, 무료 |
| 4 | [15 Glue·Athena](aws/lessons/15-glue-athena.md) | Glue·Athena·S3 데이터 레이크 기본 |
| 5 | [09 TGW](aws/lessons/09-transit-gateway.md) → [10 NLB→ALB](aws/lessons/10-nlb-alb.md) → [16 Resolver](aws/lessons/16-route53-resolver.md) | 멀티 VPC 네트워크와 사설 DNS |
| 6 | [17 StackSet](aws/lessons/17-cloudformation-stacksets.md) | 여러 리전·계정 기본 구성, 무료 |
| 7 | [21 CloudFront·WAF](aws/lessons/21-cloudfront-waf.md) | 엣지·OAC·WAF |
| 8 | [12](aws/lessons/12-flowlogs-reachability.md)·[13](aws/lessons/13-cloudtrail-investigation.md) | 장애·감사 조사 |
| 9 | [22 Control Tower](aws/lessons/22-control-tower-landing-zone.md) | 실습용 조직이 따로 있을 때. 계정 구조 전체를 한 번에 봄 |

## 단계별로 무엇을 할 수 있게 되나

| 단계 | 끝나면 할 수 있는 일 |
| --- | --- |
| 0 | 다른 계정 역할을 외부 ID로 위임하고, SCP·RCP로 리전·감사 끄기·외부 접근을 막는다. Control Tower 랜딩 존의 OU·로그 계정·감사 계정 구조를 설명하고, Account Factory로 계정을 만들고, 컨트롤을 OU에 켠다 |
| 1 | ECS 서비스를 ALB 뒤에 띄우고 비밀값을 주입하고, 회로 차단기·오토스케일을 설정한다. 실행 역할과 태스크 역할을 구분한다 |
| 2 | VPC 여러 개를 TGW로 묶고, NLB→ALB로 고정 IP를 주고, DNS Firewall로 도메인을 막고, 사내 DNS 전달 규칙을 RAM으로 공유한다. 비공개 S3를 CloudFront OAC로만 공개한다 |
| 3 | RDS를 시점 복구하고, S3 수명 주기를 정하고, DynamoDB·OpenSearch·DocumentDB의 제약을 설계 단계에서 따진다 |
| 4 | S3 날짜 폴더 로그를 카탈로그에 등록하고, Athena로 쿼리하고, Parquet로 바꿔 스캔 비용을 줄인다 |
| 5 | SNS 필터·SQS DLQ·redrive·EventBridge 규칙·Scheduler로 비동기 흐름을 만들고 실패 메시지를 재처리한다 |
| 6 | KMS 키로 비밀을 암호화하고, WAF 관리 규칙·속도 제한을 걸고, 조직 단위로 GuardDuty·Security Hub·Config 집계를 위임 관리자 계정에 모은다 |
| 7 | 소스 → 이미지 → ECS 배포 파이프라인을 만들고, StackSet으로 여러 리전에 기본 구성을 깔고 드리프트를 찾는다 |
| 8 | 경보를 받고, Flow Logs·Reachability로 막힌 위치를 찾고, CloudTrail·Athena로 누가 바꿨는지 찾는다 |
| 9 | Bedrock을 추론 프로필로 호출하고 호출 로그를 남기고, SageMaker로 작은 모델을 학습해 서버리스 엔드포인트에 올린다 |

## 다른 클라우드로 옮길 때 먼저 볼 차이

| AWS에서 쓰는 방식 | GCP | Azure | 근거 |
| --- | --- | --- | --- |
| Organizations OU + 계정 + SCP | 조직 → 폴더 → 프로젝트 + 조직 정책 | 관리 그룹 → 구독 + Azure Policy | [다계정 구성](shared/service-map/11-multi-account.md) |
| Control Tower 랜딩 존 | Cloud Foundation Fabric·Setup Checklist(Terraform) | Azure Landing Zone(ALZ) 가속기 | [랜딩 존](shared/service-map/11-multi-account.md#landing-zone) |
| ECS Fargate + ALB | Cloud Run (LB 내장, 0까지 축소) | Container Apps (ingress 내장) | [ECS](shared/service-map/03-compute-serverless.md#ecs) |
| 계정마다 VPC + TGW | 공유 VPC 하나(전역) 또는 NCC | 허브 VNet + 피어링 또는 Virtual WAN | [TGW](shared/service-map/01-network.md#transit-gateway) |
| Resolver 엔드포인트 + 규칙 공유 | 전달 존(시간 요금 없음) | DNS Private Resolver + 규칙 집합 | [Resolver](shared/service-map/01-network.md#route53-resolver) |
| NLB → ALB(고정 IP) | 내부 ALB 하나로 충분 | Application Gateway 하나로 충분 | [NLB→ALB](shared/service-map/02-traffic-dns.md#nlb-alb) |
| Glue 카탈로그 + Athena | BigQuery(외부 테이블·BigLake) | Synapse 서버리스 SQL, Fabric | [분석](shared/service-map/08-analytics.md#glue-catalog) |
| SNS + SQS + EventBridge | Pub/Sub + Eventarc | Service Bus + Event Grid | [메시징](shared/service-map/05-messaging-events.md#eventbridge) |
| CloudFormation StackSet | Infrastructure Manager(Terraform) | Deployment Stacks, Policy | [CloudFormation](shared/service-map/09-delivery-operations.md#cloudformation) |
| CodePipeline + CodeBuild | Cloud Build + Cloud Deploy | Azure Pipelines | [CI/CD](shared/service-map/09-delivery-operations.md#cicd) |
| OpenSearch Service | 관리형 없음 | 관리형 없음 | [OpenSearch](shared/service-map/04-data.md#opensearch) |
| MSK | Managed Kafka | Event Hubs(Kafka 프로토콜) | [MSK](shared/service-map/05-messaging-events.md#msk) |
| Bedrock / SageMaker | Vertex AI | Azure AI Foundry / Azure ML | [AI](shared/service-map/10-ai.md#managed-llm) |

## LAB이 아직 없는 서비스

대응표에서 기반·제약·사용 사례·요금은 다루고, 손으로 해 보는 LAB은 다음 후보입니다.

| 서비스 | 지금 볼 곳 | LAB을 만든다면 |
| --- | --- | --- |
| ●● ElastiCache | [대응표](shared/service-map/04-data.md#elasticache) | Serverless Valkey, 장애 조치, 연결 수 제한 |
| ●● EC2·ASG 단독 | [대응표](shared/service-map/03-compute-serverless.md#ec2) | 시작 템플릿, 인스턴스 새로 고침, 수명 주기 훅 |
| ● DynamoDB | [대응표](shared/service-map/04-data.md#dynamodb) | 온디맨드 테이블, 핫 파티션 재현, PITR 복원, TTL |
| ● OpenSearch | [대응표](shared/service-map/04-data.md#opensearch) · [OpenSearch 코스](../search/opensearch/README.md) | VPC 도메인, ISM 롤오버, 스냅샷 복원 |
| ● MSK·Kinesis·Firehose | [대응표](shared/service-map/05-messaging-events.md#kinesis) · [Kafka 코스](../streaming/kafka/README.md) | MSK Serverless IAM 인증, 로그 구독 → Firehose → S3 |
| ● Step Functions | [대응표](shared/service-map/03-compute-serverless.md#step-functions) | 19의 흐름을 상태 머신으로(재시도·보상) |
| ● Backup | [대응표](shared/service-map/06-security-governance.md#backup) | 백업 계획·조직 백업 정책·복원 테스트 |
