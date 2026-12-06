# 서비스 운영 리소스 대응표 — AWS 기준, GCP·Azure 대응

[전체 지도](../../../STUDY_GUIDE.md) › [매니지드 클라우드 운영](../../README.md) › [공통 강의](../README.md) › 리소스 대응표

> 실제 운영에서 쓰는 AWS 서비스를 **9개 카테고리**로 묶고(다계정 구성은 [10번 별도 표](11-multi-account.md)), 서비스마다 **GCP·Azure의 대응 서비스**와 **기반(어떻게 동작하나) · 제약 · 사용 사례 · 요금 · 공식 문서**를 한 표에 정리했습니다. 학습 순서와 LAB 우선순위는 [업무 기반 학습 경로](../../learning-path.md)에 있습니다.

**표시:** ●● 많이 씀 · ● 씀 · 표시 없음 = 비교를 위해 넣은 참고 서비스. 운영 계정 전체의 리소스를 서비스별로 세어 나눈 비중입니다(회사·계정 정보는 싣지 않음).

## 서비스 하나를 받치는 리소스 지도

**그림 0-1. 논리 구조: 서비스 하나를 받치는 AWS 리소스 계층**

```mermaid
flowchart TB
    U["사용자·파트너"] --> EDGE["엣지: CloudFront(OAC)·WAF·Route 53"]
    EDGE --> LB["진입: ALB·NLB·API Gateway"]
    LB --> CMP["컴퓨트: ECS·EC2(ASG)·Lambda·EKS"]
    CMP --> DATA["데이터: RDS·Aurora·ElastiCache·S3·DynamoDB·DocumentDB·EFS·OpenSearch"]
    CMP --> MSG["메시징: EventBridge·SNS·SQS·Kinesis·Firehose·MSK"]
    DATA --> ANA["분석: Glue·Athena·Redshift"]
    CMP --> AI["AI: Bedrock·SageMaker"]
    subgraph Base["바닥"]
        NET["네트워크: VPC·SG·TGW·Route 53 Resolver·VPN"]
        SEC["보안·거버넌스: IAM·KMS·Secrets Manager·ACM·Organizations"]
    end
    subgraph Side["운영"]
        OBS["관측: CloudWatch Logs·알람·Flow Logs·CloudTrail"]
        CICD["CI/CD: CodeBuild·CodePipeline·CodeDeploy·CloudFormation StackSet·SSM"]
    end
```

## 1. 컴퓨트 — [상세](03-compute-serverless.md)

| AWS | GCP | Azure | 상세 |
| --- | --- | --- | --- |
| ●● ECS(Fargate·EC2) | Cloud Run | Container Apps | [ECS](03-compute-serverless.md#ecs) |
| ●● EC2·EBS·스냅샷·ASG·EIP | Compute Engine·PD·MIG | VM·Managed Disk·VMSS | [EC2](03-compute-serverless.md#ec2) |
| ●● Lambda | Cloud Run functions | Azure Functions | [Lambda](03-compute-serverless.md#lambda) |
| ●● API Gateway(REST v1·HTTP v2) | API Gateway·Apigee | API Management | [API Gateway](03-compute-serverless.md#api-gateway) |
| ●● ECR | Artifact Registry | Container Registry | [ECR](03-compute-serverless.md#registry) |
| ● EKS(+액세스 항목) | GKE | AKS | [EKS](03-compute-serverless.md#eks) |
| ● Step Functions | Workflows | Logic Apps·Durable Functions | [Step Functions](03-compute-serverless.md#step-functions) |
| ● Amplify Hosting | Firebase Hosting | Static Web Apps | [Amplify](03-compute-serverless.md#amplify) |

## 2. 네트워크 — [VPC·DNS 상세](01-network.md) · [트래픽·엣지 상세](02-traffic-dns.md)

| AWS | GCP | Azure | 상세 |
| --- | --- | --- | --- |
| ●● VPC·라우팅 표 | VPC(**전역**)·경로 | VNet·UDR | [VPC](01-network.md#vpc) |
| ●● Security Group | 방화벽 규칙·정책 | NSG + ASG | [SG](01-network.md#security-group) |
| ●● Transit Gateway | Network Connectivity Center | Virtual WAN·허브-스포크 피어링 | [TGW](01-network.md#transit-gateway) |
| ●● Route 53 Resolver(DNS Firewall·규칙 공유) | Cloud DNS 서버 정책·전달 영역·응답 정책 | DNS Private Resolver·DNS 보안 정책 | [Resolver](01-network.md#route53-resolver) |
| ●● ELB: internal ALB | 내부 애플리케이션 LB | Application Gateway | [ALB](02-traffic-dns.md#alb) |
| ●● ELB: internal NLB(NodePort·ALB 대상) | 내부 패스스루 NLB | Load Balancer | [NLB](02-traffic-dns.md#nlb) · [NLB→ALB](02-traffic-dns.md#nlb-alb) |
| ●● CloudFront(OAC) | Cloud CDN | Front Door | [CloudFront](02-traffic-dns.md#cdn) |
| ● Route 53(공개·사설 가중치) | Cloud DNS(WRR) | Azure DNS + Traffic Manager | [가중치 DNS](02-traffic-dns.md#weighted-dns) · [공개 영역](02-traffic-dns.md#public-dns) |
| ● Site-to-Site VPN | HA Cloud VPN | VPN Gateway | [VPN](01-network.md#vpn) |
| ● Managed Prefix List | 주소 그룹 | IP 그룹·서비스 태그 | [Prefix List](01-network.md#prefix-list) |
| ● VPC Flow Logs·Reachability Analyzer | Flow Logs·Connectivity Tests | VNet 흐름 로그·Network Watcher | [Flow Logs](01-network.md#flow-logs) · [경로 분석](01-network.md#reachability) |

## 3. 데이터 — [상세](04-data.md)

| AWS | GCP | Azure | 상세 |
| --- | --- | --- | --- |
| ●● S3 | Cloud Storage | Blob Storage | [S3](04-data.md#s3) |
| ●● RDS·Aurora | Cloud SQL·AlloyDB | PostgreSQL/MySQL Flexible | [RDS](04-data.md#rds) |
| ●● ElastiCache | Memorystore | Azure Cache for Redis·Managed Redis | [ElastiCache](04-data.md#elasticache) |
| ● DynamoDB | Firestore·Bigtable·Spanner | Cosmos DB | [DynamoDB](04-data.md#dynamodb) |
| ● DocumentDB | Firestore(MongoDB 호환) | Cosmos DB for MongoDB | [DocumentDB](04-data.md#documentdb) |
| ● EFS | Filestore | Azure Files | [EFS](04-data.md#efs) |
| ● OpenSearch Service | 관리형 없음 | 관리형 없음 | [OpenSearch](04-data.md#opensearch) |

## 4. 분석 — [상세](08-analytics.md)

| AWS | GCP | Azure | 상세 |
| --- | --- | --- | --- |
| ●● Glue Data Catalog·크롤러 | BigLake 메타스토어·Dataplex | Purview·OneLake | [카탈로그](08-analytics.md#glue-catalog) |
| ●● Glue ETL 잡 | Dataflow·Dataproc Serverless | Data Factory·Fabric Spark | [잡](08-analytics.md#glue-jobs) |
| ●● Athena | BigQuery(외부 테이블) | Synapse 서버리스 SQL | [Athena](08-analytics.md#athena) |
| ● Redshift | BigQuery | Synapse 전용 SQL·Fabric Warehouse | [Redshift](08-analytics.md#redshift) |

## 5. 메시징·이벤트 — [상세](05-messaging-events.md)

| AWS | GCP | Azure | 상세 |
| --- | --- | --- | --- |
| ●● EventBridge(+Scheduler) | Eventarc·Cloud Scheduler | Event Grid | [EventBridge](05-messaging-events.md#eventbridge) |
| ●● SNS | Pub/Sub 푸시 | Service Bus 토픽·Event Grid | [SNS](05-messaging-events.md#sns) |
| ●● SQS | Pub/Sub·Cloud Tasks | Service Bus 큐 | [SQS](05-messaging-events.md#sqs) |
| ● Data Firehose | Pub/Sub BigQuery·Storage 구독 | Event Hubs Capture | [Firehose](05-messaging-events.md#firehose) |
| ● Kinesis Data Streams | Pub/Sub(순서 키) | Event Hubs | [Kinesis](05-messaging-events.md#kinesis) |
| ● MSK | Managed Service for Apache Kafka | Event Hubs(Kafka 호환) | [MSK](05-messaging-events.md#msk) |

## 6. 보안·거버넌스 — [상세](06-security-governance.md)

| AWS | GCP | Azure | 상세 |
| --- | --- | --- | --- |
| ●● IAM 역할·정책 | IAM·서비스 계정 | Entra ID·Azure RBAC·관리 ID | [IAM](06-security-governance.md#iam) |
| ●● KMS | Cloud KMS | Key Vault(키) | [KMS](06-security-governance.md#kms) |
| ●● Secrets Manager | Secret Manager | Key Vault(비밀) | [Secrets](06-security-governance.md#kms) |
| ●● ACM | Certificate Manager | Key Vault 인증서 | [ACM](06-security-governance.md#acm) |
| ● WAF | Cloud Armor | Azure WAF | [WAF](06-security-governance.md#waf) |
| ● Organizations·SCP | 조직·폴더·조직 정책 | 관리 그룹·Azure Policy | [Organizations](06-security-governance.md#organizations) |
| ● IAM Identity Center | Cloud Identity·Workforce Identity | Entra ID | [Identity Center](06-security-governance.md#identity-center) |
| ● Resource Explorer | Cloud Asset Inventory | Resource Graph | [Resource Explorer](06-security-governance.md#identity-center) |
| ● CloudTrail | Cloud Audit Logs | 활동 로그 | [CloudTrail](06-security-governance.md#cloudtrail) |
| ● AWS Config·AWS Backup | Asset Inventory·Backup and DR | Azure Policy·Azure Backup | [Config·Backup](06-security-governance.md#backup) |
| GuardDuty | Security Command Center | Defender for Cloud | [GuardDuty](06-security-governance.md#guardduty) |

## 7. CI/CD·운영 도구 — [상세](09-delivery-operations.md)

| AWS | GCP | Azure | 상세 |
| --- | --- | --- | --- |
| ●● CodeBuild·CodePipeline·CodeDeploy | Cloud Build·Cloud Deploy | Azure Pipelines | [CI/CD](09-delivery-operations.md#cicd) |
| ●● CloudFormation·StackSet | Infrastructure Manager | ARM·Bicep·배포 스택 | [CloudFormation](09-delivery-operations.md#cloudformation) |
| ●● Systems Manager(Parameter·Document) | Parameter Manager·OS Config | App Configuration·Run Command | [SSM](09-delivery-operations.md#ssm) |
| ● Terraform | Terraform | Terraform | [Terraform](09-delivery-operations.md#iac) |
| 비용: Cost Explorer·Budgets | 결제 보고서·예산 | Cost Management | [비용](09-delivery-operations.md#cost) |

## 8. 관측 — [상세](07-observability.md)

| AWS | GCP | Azure | 상세 |
| --- | --- | --- | --- |
| ●● CloudWatch Logs | Cloud Logging | Log Analytics | [로그](07-observability.md#logs) |
| ●● CloudWatch 알람·커스텀 지표 | Cloud Monitoring | Azure Monitor | [지표·알람](07-observability.md#custom-metrics) |
| ●● 로그 내보내기(구독 필터·ALB·CloudFront·WAF 로그 → S3) | 로그 라우터 싱크 | 진단 설정 | [내보내기](07-observability.md#log-export) |
| X-Ray·Managed Prometheus | Cloud Trace·Managed Prometheus | Application Insights | [추적](07-observability.md#tracing) |

## 9. AI — [상세](10-ai.md)

| AWS | GCP | Azure | 상세 |
| --- | --- | --- | --- |
| ● Bedrock | Vertex AI(Model Garden) | Microsoft Foundry(Azure OpenAI·Claude) | [Bedrock](10-ai.md#managed-llm) |
| ● SageMaker | Vertex AI(학습·엔드포인트·파이프라인) | Azure Machine Learning | [SageMaker](10-ai.md#sagemaker) |
| ● EKS 위 LiteLLM·Qdrant·TEI | GKE 위 같은 구성 | AKS 위 같은 구성 | [자체 운영](10-ai.md#self-hosted) |

## 10. 다계정 구성(랜딩 존) — [상세](11-multi-account.md)

| AWS | GCP | Azure | 상세 |
| --- | --- | --- | --- |
| Control Tower(랜딩 존·Controls) | Cloud Setup·Enterprise foundations blueprint | Azure Landing Zone 가속기 | [랜딩 존](11-multi-account.md#landing-zone) |
| Account Factory·AFT·CfCT | Project Factory | 구독 자판기 | [계정 찍어 내기](11-multi-account.md#account-factory) |
| ● SCP·RCP·선언적 정책 | 조직 정책·IAM 거부 | Azure Policy | [울타리](11-multi-account.md#guardrails) |
| 조직 트레일·Config 집계·Security Hub·GuardDuty 위임 | 집계 싱크·Security Command Center | 활동 로그 진단 설정·Defender for Cloud | [로그·보안 계정](11-multi-account.md#log-security-accounts) |
| ● IAM Identity Center 권한 세트 | 폴더·프로젝트 IAM | Entra ID·PIM | [계정별 권한](11-multi-account.md#identity-center-accounts) |

## 세 클라우드의 큰 차이

1. **네트워크 범위.** AWS·Azure의 VPC/VNet은 리전에 묶이고 GCP VPC는 전역입니다. AWS에서 Transit Gateway가 하는 "VPC 여러 개 연결"을 GCP에서는 **공유 VPC 하나**로 설계해서 피하는 경우가 많습니다.
2. **로드 밸런서의 IP.** AWS ALB는 IP가 바뀌어서 고정 IP가 필요하면 NLB를 앞에 둡니다. GCP 내부 ALB와 Azure Application Gateway는 사설 IP가 고정이라 이 연결이 필요 없습니다.
3. **사설 DNS 가중치.** Route 53과 Cloud DNS는 사설 영역에서도 가중치를 지원하지만, Azure 사설 DNS는 정적 응답만 합니다.
4. **분석.** AWS는 Glue 카탈로그를 Athena·Redshift·EMR이 공유하는 "레이크 + 엔진 여러 개" 구조이고, GCP는 BigQuery 하나가 저장·카탈로그·SQL을 함께 맡습니다. Azure는 Fabric(OneLake)으로 모으는 중입니다.
5. **관리형 검색.** AWS만 관리형 OpenSearch가 있습니다.
6. **감사 기록 기본값.** GCP 관리 활동 로그는 400일 무료 보존, AWS CloudTrail 이벤트 기록과 Azure 활동 로그는 90일이라 장기 보관을 따로 설정해야 합니다.

## 근거

요금은 2026-12-06 기준 us-east-1 값입니다. AWS 요금은 공식 요금 파일(`pricing.us-east-1.amazonaws.com` 오퍼 CSV)에서 확인했습니다. GCP·Azure는 공식 요금 문서에서 확인했고, 리전·티어마다 다른 값은 "약"으로 적었습니다. 각 상세 페이지 표의 마지막 행에 공식 문서 링크가 있습니다.
