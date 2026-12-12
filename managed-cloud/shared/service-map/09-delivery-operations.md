# 09 CI/CD·운영 도구 — CodeBuild·CodePipeline·CodeDeploy · CloudFormation·StackSet · Systems Manager · 비용

코드가 바뀐 뒤 어떤 서비스가 빌드와 테스트를 맡고 어느 단계에서 새 버전을 배포하는지 순서대로 살펴봅니다.

[← 08 분석](08-analytics.md) · [대응표 목록](README.md) · [다음: 10 AI →](10-ai.md)

●● 많이 씀 · ● 씀 · 표시 없음 = 비교용 참고. AWS Backup·AWS Config는 [06 보안·거버넌스](06-security-governance.md#backup)에 있습니다.

| AWS | GCP | Azure | 한 줄 선택 기준 |
| --- | --- | --- | --- |
| ●● CodeBuild | Cloud Build | Azure Pipelines(에이전트)·GitHub Actions | 컨테이너에서 빌드·테스트 |
| ●● CodePipeline | Cloud Build 트리거·Cloud Deploy | Azure Pipelines | 소스 → 빌드 → 배포 단계 연결 |
| ●● CodeDeploy | Cloud Deploy(카나리) | Azure Pipelines 배포 전략 | ECS·EC2·Lambda 블루/그린·카나리 |
| ●● CloudFormation·StackSet | Infrastructure Manager·Config Connector | ARM·Bicep·배포 스택 | AWS 리소스를 템플릿으로, 여러 계정·리전에 한 번에 |
| ●● Systems Manager(Parameter·Document·Session·Run Command) | Secret Manager·OS Config·IAP | App Configuration·Run Command·Bastion | 설정 값, 운영 런북, 서버 접속 |
| ● Terraform | 같은 Terraform | 같은 Terraform | 여러 클라우드를 한 도구로 |
| 비용: Cost Explorer·Budgets | 결제 보고서·예산 | Cost Management | 비용 |

**그림 9-1. 논리 구조: CodePipeline 배포 파이프라인 단계**

```mermaid
flowchart LR
    GIT["Git 저장소"] --> CP["CodePipeline<br/>(소스 단계)"]
    CP --> CB["CodeBuild<br/>테스트·이미지 빌드 → ECR"]
    CB --> APP["승인(수동)"]
    APP --> CD["CodeDeploy<br/>ECS 블루/그린"]
    CD --> ALB["ALB 리스너<br/>테스트 → 운영 트래픽 전환"]
    CFN["CloudFormation StackSet<br/>(관리 계정)"] -.공통 리소스 배포.-> ACC1["계정 A·리전 1"] & ACC2["계정 B·리전 2"]
```

<a id="cicd"></a>

## ●● CodeBuild · CodePipeline · CodeDeploy

| | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | **CodeBuild**: `buildspec.yml`의 단계(install·pre_build·build·post_build)를 관리형 컨테이너에서 실행, 산출물·캐시는 S3, VPC 안 빌드 가능. **CodePipeline**(V2): 소스(CodeConnections로 GitHub·GitLab, S3, ECR) → 빌드 → 승인 → 배포 단계, 트리거 필터·변수. **CodeDeploy**: ECS 블루/그린(ALB 리스너 두 개로 테스트 후 전환, 카나리·선형 비율), EC2 인플레이스·블루/그린, Lambda 별칭 가중치. 실패·경보 시 자동 롤백 | Cloud Build(단계별 컨테이너, 트리거), Cloud Deploy(GKE·Cloud Run 승격·카나리) | Azure Pipelines(YAML, 호스팅·자체 에이전트), 배포 전략(rolling·canary) |
| 제약 | CodeBuild는 호스팅 환경 크기별 분당 과금, 동시 빌드 한도. CodePipeline 실행 모드(대기·병렬·대체) 이해 필요. ECS 블루/그린은 서비스 배포 컨트롤러를 `CODE_DEPLOY`로 만들어야 하고 나중에 바꾸기 어려움(ECS 자체 블루/그린 배포도 선택 가능) | — | — |
| 사용 사례 | 계정 경계 안에서 도는 빌드(사설 서브넷 접근), ECS 서비스 무중단 배포, 승인 단계가 필요한 운영 배포 | 동일 | 동일 |
| 요금 | CodeBuild Linux small 분당 약 $0.005(월 100분 무료), CodePipeline V2 작업 실행 분당 **$0.002**(월 100분 무료), CodeDeploy는 ECS·Lambda·EC2에 무료 | 빌드 분당 | 병렬 작업 수 |
| 공식 문서 | [CodeBuild](https://docs.aws.amazon.com/codebuild/latest/userguide/welcome.html) · [CodePipeline](https://docs.aws.amazon.com/codepipeline/latest/userguide/welcome.html) · [CodeDeploy ECS](https://docs.aws.amazon.com/codedeploy/latest/userguide/deployment-steps-ecs.html) | [Cloud Build](https://cloud.google.com/build/docs/overview) · [Cloud Deploy](https://cloud.google.com/deploy/docs/overview) | [Azure Pipelines](https://learn.microsoft.com/azure/devops/pipelines/get-started/what-is-azure-pipelines) |

LAB: [AWS 18 CodeBuild·CodePipeline](../../aws/lessons/18-codepipeline.md)

<a id="cloudformation"></a>

## ●● CloudFormation · StackSet

| | AWS CloudFormation · StackSet | GCP Infrastructure Manager · Config Connector | Azure ARM·Bicep · 배포 스택 |
| --- | --- | --- | --- |
| 기반 | 템플릿(YAML·JSON) → **스택**(리소스 묶음, 생성·변경·삭제를 한 단위로). **변경 세트**로 바꿀 내용을 미리 봄, 드리프트 감지, 실패 시 자동 롤백. **StackSet**: 템플릿 하나를 **여러 계정 × 여러 리전**에 스택 인스턴스로 배포. 권한 모델: 자체 관리(관리자 역할·실행 역할을 직접 만듦) / 서비스 관리(Organizations OU 대상, 새 계정에 자동 배포). 배포 옵션: 동시 실행 계정 수·실패 허용 수·리전 순서 | Infrastructure Manager(Terraform 실행 관리), Config Connector(K8s 리소스로 GCP 관리) | ARM 템플릿·Bicep, **배포 스택**(관리 그룹·구독 범위에 묶음 배포·삭제 보호) |
| 제약 | 스택당 리소스 500개, 템플릿 크기 한도. 리소스 교체가 필요한 속성 변경은 삭제 후 재생성(변경 세트에서 `Replacement` 확인). StackSet 서비스 관리 모드는 관리 계정·위임 관리자에서만. 삭제 정책(`DeletionPolicy: Retain`)을 안 걸면 스택 삭제 시 데이터도 삭제 | — | — |
| 사용 사례 | 모든 계정에 공통 IAM 역할·Config 규칙·로그 버킷·GuardDuty 설정 배포(StackSet), 서비스 템플릿(Service Catalog), 다른 팀이 Terraform을 쓰더라도 조직 공통 기반은 StackSet로 | 동일 | 동일 |
| 요금 | AWS 리소스는 **무료**(서드파티·사용자 지정 리소스 핸들러 작업당 $0.0009) | Infrastructure Manager 실행 시간 | 무료 |
| 공식 문서 | [CloudFormation](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/Welcome.html) · [StackSet](https://docs.aws.amazon.com/AWSCloudFormation/latest/UserGuide/what-is-cfnstacksets.html) · [요금](https://aws.amazon.com/cloudformation/pricing/) | [Infrastructure Manager](https://cloud.google.com/infrastructure-manager/docs/overview) | [배포 스택](https://learn.microsoft.com/azure/azure-resource-manager/bicep/deployment-stacks) |

LAB: [AWS 17 CloudFormation StackSet](../../aws/lessons/17-cloudformation-stacksets.md) · Terraform으로 같은 일: [Terraform](../../../provisioning/terraform/README.md)·[Terragrunt](../../../provisioning/terragrunt/README.md)

<a id="ssm"></a>

## ●● Systems Manager — Parameter Store · Document · Session Manager · Run Command

| | AWS Systems Manager | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | **Parameter Store**: `/앱/환경/키` 계층 설정 값(String·StringList·SecureString=KMS 암호화), 버전·레이블, ECS 작업 정의·Lambda에서 참조. **Document**(SSM 문서): 명령·자동화 단계를 YAML로 정의(`AWS-RunShellScript` 같은 관리형 + 사용자 정의), **Run Command**로 여러 인스턴스에 실행, **Automation** 런북(승인·분기), 계정 간 공유. **Session Manager**: SSM Agent가 밖으로 연결 → 인바운드 포트·배스천 없이 셸·포트 포워딩, 세션 로그 S3·CloudWatch | Secret Manager·Runtime Config(폐기) → 설정은 Secret Manager·Parameter Manager, OS Config(패치·명령), IAP TCP 전달 | App Configuration(설정·기능 플래그), Run Command·Automation 런북, Bastion |
| 제약 | Parameter Store Standard는 값 4KB·처리량 한도(Advanced는 8KB·유료), SecureString은 KMS 권한 필요. 사설 서브넷 인스턴스는 NAT 또는 VPC 엔드포인트(ssm·ssmmessages·ec2messages) + `AmazonSSMManagedInstanceCore` | — | Bastion 시간 요금 |
| 사용 사례 | 환경별 설정 값, 운영 런북(로그 수집·디스크 정리) 문서화·실행, 감사 로그 남는 서버 접속 | 동일 | 동일 |
| 요금 | Parameter Store Standard **무료**(Advanced 파라미터 월 $0.05), Run Command·Session Manager(EC2) 무료 | — | — |
| 공식 문서 | [Parameter Store](https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-parameter-store.html) · [SSM 문서](https://docs.aws.amazon.com/systems-manager/latest/userguide/documents.html) · [Session Manager](https://docs.aws.amazon.com/systems-manager/latest/userguide/session-manager.html) | [Parameter Manager](https://cloud.google.com/secret-manager/parameter-manager/docs/overview) · [IAP TCP 전달](https://cloud.google.com/iap/docs/using-tcp-forwarding) | [App Configuration](https://learn.microsoft.com/azure/azure-app-configuration/overview) |

LAB: [AWS 14 ECS](../../aws/lessons/14-ecs-fargate.md)에서 Parameter Store·Secrets Manager 값을 작업 정의에 주입합니다.

<a id="iac"></a>

## ● Terraform

조직 정책·IAM·VPC·TGW처럼 리뷰가 필요한 기반은 Terraform PR로 관리하고, 모든 계정에 똑같이 깔아야 하는 공통 리소스는 StackSet으로 배포하는 식으로 섞어 씁니다. 상태 파일(S3 + 잠금) 관리와 계정이 많을 때의 구조화(Terragrunt)는 [Terraform](../../../provisioning/terraform/README.md)·[Terragrunt](../../../provisioning/terragrunt/README.md) 코스에 있습니다.

<a id="cost"></a>

## 비용 — Cost Explorer · Budgets · 이상 탐지

| | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | Cost Explorer(서비스·사용 유형·태그별), Budgets(금액·사용량 알림, 작업 자동화), Cost Anomaly Detection(ML 이상 탐지), CUR 2.0/Data Exports(상세 내역 → S3 → Athena), 비용 할당 태그 활성화 | 결제 보고서, 예산·알림, **BigQuery로 결제 내보내기** | Cost Management(분석·예산·이상 탐지), 내보내기 |
| 제약 | 데이터 갱신 최대 24시간 지연, 태그는 활성화 이후부터 집계. 예산은 **알림일 뿐 자동 차단 아님** | 예산 초과해도 자동 중지 없음(Pub/Sub + 함수로 직접) | 동일 |
| 사용 사례 | 계정·팀별 비용, NAT·데이터 전송 누수 찾기 | 동일 | 동일 |
| 요금 | Cost Explorer API 요청당 $0.01, Budgets 2개 무료 | 무료(BigQuery 요금 별도) | 무료 |
| 공식 문서 | [Cost Explorer](https://docs.aws.amazon.com/cost-management/latest/userguide/ce-what-is.html) · [Budgets](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html) | [결제 내보내기](https://cloud.google.com/billing/docs/how-to/export-data-bigquery) | [Cost Management](https://learn.microsoft.com/azure/cost-management-billing/costs/overview-cost-management) |

LAB: [AWS 06 비용](../../aws/lessons/06-cost.md) · [GCP 06](../../gcp/lessons/06-cost.md) · [Azure 06](../../azure/lessons/06-cost.md)

## 확인 문제

1. 사설 서브넷 EC2에 Session Manager로 접속이 안 됩니다. 확인할 두 가지는?
2. 예산 알림을 받았는데 비용이 계속 늘어납니다. AWS Budgets로 자동 차단하려면?
3. StackSet을 자체 관리 권한 모델로 쓸 때 관리 계정과 대상 계정에 각각 필요한 역할은?
