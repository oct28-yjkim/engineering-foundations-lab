# 11 다계정 구성(랜딩 존) — Control Tower · Organizations · Identity Center · 로그·보안 계정 · AFT

[← 10 AI](10-ai.md) · [대응표 목록](README.md) · LAB: [AWS 08 멀티 계정 IAM](../../aws/lessons/08-multi-account-iam.md) · [AWS 22 Control Tower·랜딩 존](../../aws/lessons/22-control-tower-landing-zone.md)

●● 많이 씀 · ● 씀 · 표시 없음 = 비교용 참고

계정(구독·프로젝트) 하나에 모든 것을 넣으면 권한·비용·장애 범위를 나눌 수 없습니다. 그래서 "계정 여러 개 + 위에서 강제하는 정책 + 로그·보안을 모으는 전용 계정"을 처음부터 깔아 두는데, 이 바닥 구성을 **랜딩 존**이라고 부릅니다.

| AWS | GCP | Azure | 한 줄 선택 기준 |
| --- | --- | --- | --- |
| Control Tower(랜딩 존·Account Factory·Controls) | Cloud Setup(기반 설정), Enterprise foundations blueprint·Cloud Foundation Fabric(Terraform) | Azure Landing Zone(ALZ) 가속기(Bicep·Terraform) | 랜딩 존을 관리형으로 깔 것인가, 코드로 직접 깔 것인가 |
| ● Organizations(OU·계정) | 조직 → 폴더 → 프로젝트 | 테넌트 루트 → 관리 그룹 → 구독 | 정책·결제를 나누는 계층 |
| ● SCP·RCP·선언적 정책 | 조직 정책(제약 조건)·IAM 거부 정책 | Azure Policy(Deny·Audit·Modify·DeployIfNotExists) | 계정 위에서 강제하는 울타리 |
| 위임 관리자 | 조직 수준 역할을 특정 프로젝트 서비스 계정에 | 관리 그룹 범위 역할 할당 | 관리 계정 대신 보안·로그 계정이 운영 |
| ● IAM Identity Center | Cloud Identity·Workforce Identity 제휴 | Entra ID(+PIM) | 사람 로그인과 계정별 권한 |
| CloudTrail 조직 트레일 | 조직 집계 로그 싱크(`--include-children`) | 관리 그룹·구독 활동 로그 진단 설정(정책으로 배포) | 모든 계정 감사 로그를 한 곳에 |
| Config 집계자·Security Hub·GuardDuty(위임) | Security Command Center(조직 수준) | Defender for Cloud(관리 그룹 수준)·Policy 준수 | 보안 상태를 한 화면에 |
| AFT·CfCT | Project Factory(Terraform) | 구독 자판기(Subscription vending, AVM 모듈) | 계정 생성을 파이프라인으로 |

<a id="landing-zone"></a>

## Control Tower · 랜딩 존

| | AWS Control Tower | GCP 기반 설정 | Azure Landing Zone |
| --- | --- | --- | --- |
| 기반 | 관리 계정에서 Organizations 위에 랜딩 존을 깜. 기본 구조: **관리 계정 + 로그 보관(Log Archive) 계정 + 감사(Audit) 계정**, Security·Sandbox OU. 조직 CloudTrail·Config·Identity Center·Backup 연동과 **Controls**(예방=SCP·RCP, 탐지=Config 규칙, 사전 예방=CloudFormation 훅)를 OU 단위로 켬. 랜딩 존 4.0부터 Config·CloudTrail·보안 역할·Backup 연동을 골라 켤 수 있고 필수 OU 구조가 없어짐, 매니페스트도 선택 | 콘솔 **Cloud Setup**이 조직·폴더·그룹·결제·로그 싱크·네트워크를 단계별로 만들고 Terraform으로 내려받게 해 줌. 코드형은 Enterprise foundations blueprint(terraform-example-foundation), Cloud Foundation Fabric | **ALZ 가속기**가 관리 그룹 계층(Platform·Landing Zones·Sandbox·Decommissioned), 정책 이니셔티브, 플랫폼 구독(관리·연결·ID), 허브 네트워크를 Bicep·Terraform(AVM)으로 배포 |
| 제약 | 관리 계정에 이미 Organizations·트레일·Config가 있으면 충돌 정리 필요. 거버넌스 리전·OU 등록·계정 등록은 Control Tower를 통해야 드리프트가 안 생김(콘솔에서 SCP·역할을 직접 고치면 드리프트). 계정마다 **고유 이메일** 필요 | 조직은 Cloud Identity·Workspace 도메인 필요. 청구 계정 연결·할당량(프로젝트 수) 관리 | 관리 그룹 깊이 6단계(루트 제외). 구독 생성은 EA·MCA 청구 권한 필요 |
| 사용 사례 | 새 조직을 표준대로 시작, 계정 수십~수백 개를 같은 울타리로 관리, 감사 대응(조직 트레일·Config 기록) | 새 조직 표준 구성, 폴더별 환경 분리 | 새 테넌트 표준 구성, 플랫폼 팀이 구독을 찍어 내는 구조 |
| 요금 | Control Tower 자체는 **무료**. 켠 서비스 요금만: Config(구성 항목 기록당 $0.003, 규칙 평가당 $0.001부터), CloudTrail(조직 트레일 관리 이벤트 첫 사본 무료), S3·KMS, Security Hub·GuardDuty(켰을 때) | 무료(로그·SCC 등 사용 서비스 요금) | 무료(Defender·Log Analytics·방화벽 등 배포 리소스 요금, 허브 방화벽이 가장 큼) |
| 공식 문서 | [Control Tower 사용 설명서](https://docs.aws.amazon.com/controltower/latest/userguide/what-is-control-tower.html) · [API로 랜딩 존 시작](https://docs.aws.amazon.com/controltower/latest/userguide/lz-api-launch.html) · [LZ 4.0 이전 안내](https://docs.aws.amazon.com/controltower/latest/userguide/landing-zone-v4-migration-guide.html) · [요금](https://aws.amazon.com/controltower/pricing/) | [Cloud Setup](https://docs.cloud.google.com/docs/enterprise/cloud-setup) · [Enterprise foundations blueprint](https://cloud.google.com/architecture/security-foundations) | [Azure Landing Zone](https://learn.microsoft.com/azure/cloud-adoption-framework/ready/landing-zone/) · [ALZ 가속기](https://aka.ms/alz/accelerator) |

<a id="account-factory"></a>

## Account Factory · AFT · CfCT (계정 찍어 내기)

| | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | **Account Factory**: Control Tower가 계정을 만들고 OU에 등록하며 기본 구성(베이스라인)을 적용. 콘솔·Service Catalog·API(`organizations create-account` 후 `controltower enable-baseline`)로 호출. **AFT**(Account Factory for Terraform): 계정 요청을 Git 저장소의 Terraform 파일로 받아 CodePipeline이 계정 생성·전역/계정별 커스터마이즈 실행. **CfCT**(Customizations for Control Tower): CloudFormation 템플릿·SCP를 매니페스트로 OU·계정에 배포 | Project Factory 모듈로 프로젝트·API 활성화·서비스 계정·공유 VPC 연결 | 구독 자판기 AVM 모듈로 구독 생성·관리 그룹 배치·네트워크 피어링·역할 할당 |
| 제약 | 계정 생성은 **되돌리기 어려움**: 계정 폐쇄 후 90일 동안 정지 상태(그동안 같은 이메일 재사용 불가), 30일마다 멤버 계정의 10%(최소 10개)까지만 폐쇄 가능. AFT는 전용 AFT 관리 계정과 CodePipeline·DynamoDB·Step Functions·Lambda 등을 깔고, VPC 옵션을 켜면 NAT 게이트웨이 비용이 생김 | 프로젝트 삭제 후 30일 동안 복원 가능, 그 뒤 영구 삭제 | 구독 취소 후 일정 기간 비활성화 뒤 삭제 |
| 사용 사례 | 팀·서비스마다 계정을 요청서(PR)로 받아 자동 생성. 공통 VPC·로그 구독·IAM 역할을 생성 즉시 배포 | 팀별 프로젝트 자동 생성 | 애플리케이션 랜딩 존 구독 자동 생성 |
| 요금 | 계정 생성 무료. AFT·CfCT는 배포하는 서비스(CodeBuild·CodePipeline·S3·DynamoDB·NAT 등) 요금 | 무료(사용 서비스 요금) | 무료(사용 서비스 요금) |
| 공식 문서 | [Account Factory](https://docs.aws.amazon.com/controltower/latest/userguide/account-factory.html) · [AFT](https://docs.aws.amazon.com/controltower/latest/userguide/aft-overview.html) · [CfCT](https://docs.aws.amazon.com/controltower/latest/userguide/cfct-overview.html) · [계정 폐쇄](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_accounts_close.html) | [Project Factory](https://github.com/terraform-google-modules/terraform-google-project-factory) | [구독 자판기](https://learn.microsoft.com/azure/cloud-adoption-framework/ready/landing-zone/design-area/subscription-vending) |

<a id="guardrails"></a>

## SCP · RCP · 선언적 정책 · Controls (울타리)

| | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | **SCP**: 계정 안 주체(사용자·역할)가 할 수 있는 최대치. **RCP**(2024-11~): 리소스(S3·KMS·SQS·Secrets Manager·STS 등)에 **누가 접근할 수 있는지** 최대치 → "조직 밖 주체는 우리 버킷 접근 불가"를 한 번에. **선언적 정책**: 서비스 설정 자체를 고정(EC2 IMDSv2 강제, 퍼블릭 AMI 공유 차단 등). Control Tower **Controls**는 이것들(+Config 규칙·CloudFormation 훅)을 이름 붙여 OU에 켜는 묶음. **루트 접근 중앙 관리**로 멤버 계정 루트 자격 증명 제거 | **조직 정책**: 리소스 설정 제한(`gcp.resourceLocations`, `iam.disableServiceAccountKeyCreation`, 외부 IP 금지 등), 사용자 지정 제약(CEL). **IAM 거부 정책**: 권한 상한 | **Azure Policy**: 리소스 속성 규칙(Deny·Audit·Modify·DeployIfNotExists), 이니셔티브로 묶어 관리 그룹에 할당. 리소스 잠금·거부 할당 |
| 제약 | SCP·RCP는 **관리 계정에 적용 안 됨**, 서비스 연결 역할에도 적용 안 됨. 정책 크기 5,120자, 대상당 5개. RCP는 지원 서비스만 | 일부 제약은 새로 만드는 리소스에만 적용 | DeployIfNotExists·Modify는 관리 ID와 수정 작업 필요, 평가 지연 |
| 사용 사례 | 허용 리전 외 거부, 감사 서비스 끄기 금지, 조직 밖 S3 접근 차단, 루트 사용 금지 | 리전 제한, 서비스 계정 키 금지 | 허용 위치, 태그 강제, 진단 설정 자동 배포 |
| 요금 | 무료 | 무료 | 무료(일부 게스트 구성 등은 유료) |
| 공식 문서 | [RCP](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_rcps.html) · [선언적 정책](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_declarative.html) · [Controls 참조](https://docs.aws.amazon.com/controltower/latest/controlreference/introduction.html) · [루트 접근 중앙 관리](https://docs.aws.amazon.com/IAM/latest/UserGuide/id_root-enable-root-access.html) | [조직 정책](https://cloud.google.com/resource-manager/docs/organization-policy/overview) · [IAM 거부](https://cloud.google.com/iam/docs/deny-overview) | [Azure Policy](https://learn.microsoft.com/azure/governance/policy/overview) · [관리 그룹](https://learn.microsoft.com/azure/governance/management-groups/overview) |

<a id="log-security-accounts"></a>

## 로그·보안 계정 설계 (조직 트레일 · Config 집계 · Security Hub · GuardDuty 위임)

| | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | **로그 보관 계정**: 조직 CloudTrail·Config 기록 S3 버킷(삭제 금지 SCP, 객체 잠금 선택). **감사(보안) 계정**: GuardDuty·Security Hub·Config 집계자·IAM Access Analyzer·Detective의 **위임 관리자**로 등록해 관리 계정 대신 운영. 관리 계정에는 워크로드를 두지 않음 | 조직 **집계 로그 싱크**를 별도 로깅 프로젝트(버킷·BigQuery)로, **Security Command Center** 조직 수준 활성화 | 관리 구독에 Log Analytics 작업 영역, Azure Policy로 모든 구독 활동 로그·진단 설정을 그곳으로. **Defender for Cloud**를 관리 그룹 단위로 |
| 제약 | 위임 관리자는 서비스마다 등록 방식이 다름(Organizations `register-delegated-administrator` 또는 서비스 자체 API). 서비스는 **리전마다** 켜야 하는 것이 많음(GuardDuty·Security Hub). 조직 트레일은 멤버 계정이 끌 수 없음 | 싱크 대상 권한(쓰기 ID) 부여 필요 | 정책 기반 배포는 평가·수정 지연 |
| 사용 사례 | 침해 조사 시 모든 계정 로그를 한 버킷에서 Athena로(AWS 13), 보안팀만 감사 계정 접근 | 조직 감사 로그를 BigQuery로 | 중앙 SOC가 Sentinel로 |
| 요금 | GuardDuty 30일 무료 체험 후 분석량 과금, Security Hub 보안 검사·결과 수 과금, Config 기록 항목 과금, 조직 트레일 관리 이벤트 첫 사본 무료 | SCC 표준 등급 무료(Premium·Enterprise 유료), 로그 저장 요금 | Defender 플랜별 요금, Log Analytics 수집 GB 요금 |
| 공식 문서 | [조직 트레일](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/creating-trail-organization.html) · [Config 집계자](https://docs.aws.amazon.com/config/latest/developerguide/aggregate-data.html) · [GuardDuty 다중 계정](https://docs.aws.amazon.com/guardduty/latest/ug/guardduty_organizations.html) · [Security Hub 조직](https://docs.aws.amazon.com/securityhub/latest/userguide/securityhub-accounts.html) · [보안 참조 아키텍처](https://docs.aws.amazon.com/prescriptive-guidance/latest/security-reference-architecture/welcome.html) | [집계 싱크](https://cloud.google.com/logging/docs/export/aggregated_sinks) · [SCC](https://cloud.google.com/security-command-center/docs/security-command-center-overview) | [Defender for Cloud](https://learn.microsoft.com/azure/defender-for-cloud/defender-for-cloud-introduction) · [활동 로그 진단 설정](https://learn.microsoft.com/azure/azure-monitor/essentials/activity-log) |

<a id="identity-center-accounts"></a>

## IAM Identity Center로 계정별 권한 주기

| | AWS IAM Identity Center | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | 조직 인스턴스 하나에 사용자·그룹(자체 디렉터리 또는 외부 IdP SCIM 동기화), **권한 세트**(관리형·인라인 정책 묶음)를 **계정 × 그룹**에 할당하면 각 계정에 역할(`AWSReservedSSO_…`)이 생김. 위임 관리자 지정 가능 | 그룹(Cloud Identity·제휴)에 폴더·프로젝트 IAM 역할 부여. 상속 | Entra ID 그룹에 관리 그룹·구독 RBAC 역할 부여, **PIM**으로 필요할 때만 활성화 |
| 제약 | 권한 세트를 바꾸면 할당된 모든 계정에 재배포. 세션 시간 1~12시간. 관리 계정에서 직접 권한 부여는 피함 | 상속 때문에 상위 폴더 부여는 범위가 큼 | 상속, PIM은 Entra ID P2 |
| 사용 사례 | 개발자는 dev 계정 PowerUser, 운영 계정 ReadOnly. 긴급 접근은 별도 권한 세트 + 승인 | 동일 | 동일 |
| 요금 | 무료 | 무료 | Entra ID P1·P2 라이선스(PIM) |
| 공식 문서 | [권한 세트](https://docs.aws.amazon.com/singlesignon/latest/userguide/permissionsetsconcept.html) | [리소스 계층과 IAM](https://cloud.google.com/iam/docs/resource-hierarchy-access-control) | [PIM](https://learn.microsoft.com/entra/id-governance/privileged-identity-management/pim-configure) |

## 계정 구조 예시 (AWS 보안 참조 아키텍처를 단순화)

**그림 11-1. 논리 구조: Organizations OU와 계정 배치**

```mermaid
flowchart TB
    ROOT["루트"] --> MGMT["관리 계정<br/>Organizations·Control Tower·결제<br/>(워크로드 없음)"]
    ROOT --> SEC["Security OU"]
    ROOT --> INF["Infrastructure OU"]
    ROOT --> WL["Workloads OU"]
    ROOT --> SBX["Sandbox OU"]
    SEC --> LOG["Log Archive 계정<br/>조직 CloudTrail·Config 버킷"]
    SEC --> AUD["Audit 계정<br/>GuardDuty·Security Hub·Config 집계 위임 관리자"]
    INF --> NET["Network 계정<br/>TGW·Resolver 엔드포인트·RAM 공유 (AWS 09·16)"]
    INF --> SHR["Shared Services 계정<br/>CI/CD·ECR (AWS 18)"]
    WL --> PRD["Prod OU → 서비스별 계정"]
    WL --> DEV["Dev OU → 서비스별 계정"]
    SBX --> SB1["개인 실습 계정<br/>예산·리전 SCP"]
```

| 설계 질문 | 흔한 답 |
| --- | --- |
| 계정을 무엇 기준으로 나누나 | 환경(prod·dev) × 서비스(또는 팀). 장애·권한·비용을 나누고 싶은 단위 |
| 네트워크는 어디에 | Network 계정의 TGW·Resolver 엔드포인트를 RAM으로 공유(계정마다 만들면 비용·관리 증가) |
| 배포 파이프라인은 어디에 | Shared Services(배포) 계정에서 각 계정 배포 역할을 맡아 실행 |
| 사람 로그인은 | Identity Center 그룹 × 계정 × 권한 세트. IAM 사용자·액세스 키는 만들지 않음 |
| 울타리는 | 루트에 최소 SCP(리전·감사 보호), OU별로 추가(prod는 삭제 보호, sandbox는 비싼 서비스 금지), RCP로 조직 밖 접근 차단 |

## 확인 문제

1. SCP로 리전을 제한했는데 관리 계정에서는 다른 리전에 리소스가 생깁니다. 왜 그럴까요? 어떻게 막아야 하나요?
2. "조직 밖 계정은 우리 S3 버킷을 읽을 수 없다"를 SCP로 할 수 없고 RCP로는 할 수 있는 이유는?
3. Control Tower 밖에서 콘솔로 OU의 SCP를 직접 고치면 어떤 문제가 생기나요?
4. GCP 조직 정책과 Azure Policy 중 AWS SCP에 더 가까운 것은 무엇이고, 다른 점은?
