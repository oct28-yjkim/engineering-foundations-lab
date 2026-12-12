# 06 보안·거버넌스 — IAM · KMS · Secrets Manager · ACM · WAF · Organizations · Identity Center · CloudTrail · Config · Backup · Resource Explorer

누가 어떤 작업을 할 수 있는지, 비밀값을 어디에 보관하는지, 변경 기록을 어디서 확인하는지에 따라 필요한 서비스를 찾습니다.

[← 05 메시징·이벤트](05-messaging-events.md) · [대응표 목록](README.md) · [다음: 07 관측 →](07-observability.md)

●● 많이 씀 · ● 씀 · 표시 없음 = 비교용 참고

| AWS | GCP | Azure | 한 줄 선택 기준 |
| --- | --- | --- | --- |
| ● Organizations·SCP | 조직·폴더·조직 정책·IAM 거부 정책 | 관리 그룹·Azure Policy | 계정 위에서 강제하는 울타리 |
| ●● IAM(사용자·역할·정책) | IAM(주 구성원·역할·서비스 계정) | Entra ID + Azure RBAC·관리 ID | 누가 무엇을 |
| ● IAM Identity Center | Cloud Identity·Workforce Identity | Entra ID | 사람 로그인(SSO) |
| ● Resource Explorer | Cloud Asset Inventory | Azure Resource Graph | 계정·리전 가로질러 리소스 검색 |
| ●● KMS | Cloud KMS | Key Vault(키) | 암호화 키 |
| ●● Secrets Manager | Secret Manager | Key Vault(비밀) | DB 비밀번호·API 키, 자동 교체 |
| ●● SSM Parameter Store | Secret Manager·Runtime Config(폐기) | App Configuration | 설정 값 |
| ●● ACM | Certificate Manager | Key Vault 인증서·App Service 관리 인증서 | TLS 인증서 |
| Cognito | Identity Platform | Entra External ID | 고객(최종 사용자) 로그인 |
| ● WAF | Cloud Armor | Azure WAF | L7 공격 차단 |
| Shield | Cloud Armor(DDoS 보호)·Cloud Armor Enterprise | DDoS Protection | DDoS |
| ● CloudTrail | Cloud Audit Logs | 활동 로그·Entra 감사 로그 | 누가 무엇을 바꿨나 |
| GuardDuty | Security Command Center | Defender for Cloud | 위협 탐지 |
| ● AWS Config | Cloud Asset Inventory·SCC | Azure Policy·Resource Graph | 설정 이력·규정 준수 |
| ● AWS Backup | Backup and DR Service | Azure Backup | 서비스 가로지르는 백업 정책 |

<a id="organizations"></a>

## ● Organizations · SCP

| | AWS Organizations | GCP 리소스 계층·조직 정책 | Azure 관리 그룹·Azure Policy |
| --- | --- | --- | --- |
| 기반 | 관리 계정 아래 OU 트리와 멤버 계정. **SCP**는 권한을 주지 않고 **상한선**을 정함(허용돼도 SCP가 막으면 거부). RCP(리소스 제어 정책), 위임 관리자, 통합 결제 | 조직 → 폴더 → 프로젝트. **조직 정책**(리소스 설정 제한: 리전·외부 IP·서비스 계정 키 생성 금지 등) + IAM 거부 정책 | 테넌트 루트 → 관리 그룹 → 구독. **Azure Policy**(거부·감사·자동 수정), 이니셔티브 묶음 |
| 제약 | SCP는 관리 계정에는 적용되지 않음. 정책 크기 5,120자, 대상당 SCP 5개. 계정을 닫아도 90일 동안 복구 가능 상태 | 조직은 Cloud Identity·Workspace 도메인 필요 | 관리 그룹 깊이 6단계 |
| 사용 사례 | 운영·개발·보안 OU, "허용 리전 외 생성 금지", "CloudTrail 끄기 금지". Terraform으로 OU·SCP를 코드 관리 | 폴더별 정책 상속 | 구독별 정책 상속 |
| 요금 | 무료 | 무료 | 무료(Policy 일부 기능 유료) |
| 공식 문서 | [SCP](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_scps.html) | [조직 정책](https://cloud.google.com/resource-manager/docs/organization-policy/overview) | [Azure Policy](https://learn.microsoft.com/azure/governance/policy/overview) |

Control Tower 랜딩 존·Account Factory·RCP·로그/감사 계정·위임 관리자까지의 다계정 구성 전체는 [11 다계정 구성](11-multi-account.md)과 LAB [AWS 22](../../aws/lessons/22-control-tower-landing-zone.md)에 있습니다.

<a id="iam"></a>

## ●● IAM — 사용자·역할·정책·교차 계정

| | AWS IAM | GCP IAM | Azure Entra ID + RBAC |
| --- | --- | --- | --- |
| 기반 | 정책(JSON: Effect·Action·Resource·Condition)을 사용자·그룹·역할에 연결. **역할 신뢰 정책**이 누가 `AssumeRole` 할 수 있는지 정함 → 다른 계정 역할 위임. 평가: 명시적 거부 > SCP·권한 경계·세션 정책 > 허용 | 리소스(조직·폴더·프로젝트·리소스)에 **역할 바인딩**. 서비스 계정 가장(impersonation)으로 위임, 워크로드 아이덴티티 | 범위(관리 그룹·구독·RG·리소스)에 역할 할당. 관리 ID로 앱 자격 증명 없이 접근 |
| 제약 | IAM 사용자 장기 키는 유출 위험 → SSO·역할 권장. 역할 체이닝 세션 최대 1시간. 관리형 정책 6,144자 | 기본 역할(Owner·Editor)은 너무 넓음. 서비스 계정 키 파일 유출 위험 | 역할 할당 구독당 4,000개 |
| 사용 사례 | 공유 계정의 배포 역할을 각 계정이 AssumeRole, CI는 OIDC로 역할 위임, 파드는 Pod Identity | 동일 | 동일 |
| 요금 | 무료 | 무료 | 무료(Entra 일부 기능 유료) |
| 공식 문서 | [교차 계정 역할](https://docs.aws.amazon.com/IAM/latest/UserGuide/tutorial_cross-account-with-roles.html) · [정책 평가](https://docs.aws.amazon.com/IAM/latest/UserGuide/reference_policies_evaluation-logic.html) | [IAM 개요](https://cloud.google.com/iam/docs/overview) | [Azure RBAC](https://learn.microsoft.com/azure/role-based-access-control/overview) |

LAB: [AWS 08 멀티 계정 IAM](../../aws/lessons/08-multi-account-iam.md)

<a id="identity-center"></a>

## ● IAM Identity Center · Resource Explorer

| | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | **Identity Center**: 사람 로그인(SSO). 외부 IdP(Entra ID·Okta·Google) 연동, **권한 세트**를 계정마다 할당하면 각 계정에 역할이 자동 생성됨, CLI는 `aws configure sso`로 임시 자격 증명. **Resource Explorer**: 리전·계정을 가로질러 리소스를 이름·태그로 검색(집계 인덱스, 조직 단위 뷰) | Cloud Identity·Workforce Identity Federation, Cloud Asset Inventory 검색 | Entra ID(SSO·조건부 액세스), Azure Resource Graph(KQL로 전 구독 리소스 검색) |
| 제약 | 조직의 관리 계정 또는 위임 관리자에서 설정, 권한 세트 변경은 모든 할당 계정에 다시 배포. Resource Explorer는 인덱스가 켜진 리전만 검색 | — | — |
| 사용 사례 | IAM 사용자 장기 키 대신 SSO로 여러 계정 접근, "이 태그가 붙은 리소스가 어느 계정·리전에 있나" | 동일 | 동일 |
| 요금 | 무료 | 무료 | Entra 기능별 라이선스, Resource Graph 무료 |
| 공식 문서 | [Identity Center](https://docs.aws.amazon.com/singlesignon/latest/userguide/what-is.html) · [Resource Explorer](https://docs.aws.amazon.com/resource-explorer/latest/userguide/welcome.html) | [Cloud Asset Inventory](https://cloud.google.com/asset-inventory/docs/overview) | [Resource Graph](https://learn.microsoft.com/azure/governance/resource-graph/overview) |

<a id="kms"></a>

## ●● KMS · Secrets Manager · Parameter Store

| | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | **KMS**: 키는 HSM 밖으로 나오지 않고, 서비스가 데이터 키를 받아 봉투 암호화. 키 정책 + IAM. **Secrets Manager**: 비밀 저장·버전·자동 교체(Lambda), RDS 비밀번호 관리 통합. **Parameter Store**: 계층형 설정 값(Standard 무료, SecureString은 KMS 암호화) | Cloud KMS(키링·키, HSM·외부 키) + Secret Manager(버전·교체 알림) | Key Vault 하나에 키·비밀·인증서. Managed HSM 별도 |
| 제약 | KMS 요청 초당 한도(리전·API별), 키 삭제는 7~30일 대기. Secrets Manager 비밀 64KB. Parameter Store Standard 4KB·처리량 한도 | — | Key Vault 처리량 한도, 소프트 삭제·제거 보호 |
| 사용 사례 | S3·EBS·RDS 암호화 키, DB 비밀번호 자동 교체, 앱 설정. K8s에서는 External Secrets·Sealed Secrets와 조합 | 동일 | 동일 |
| 요금 | KMS 키 **월 $1** + 요청 1만 건당 $0.03, Secrets Manager 비밀 **월 $0.40** + 1만 건당 $0.05, Parameter Store Standard 무료 | 키 버전 월 요금 + 작업 수, 비밀 버전 월 요금 | 작업 1만 건당 |
| 공식 문서 | [KMS](https://docs.aws.amazon.com/kms/latest/developerguide/overview.html) · [Secrets Manager](https://docs.aws.amazon.com/secretsmanager/latest/userguide/intro.html) · [Parameter Store](https://docs.aws.amazon.com/systems-manager/latest/userguide/systems-manager-parameter-store.html) | [Cloud KMS](https://cloud.google.com/kms/docs/key-management-service) · [Secret Manager](https://cloud.google.com/secret-manager/docs/overview) | [Key Vault](https://learn.microsoft.com/azure/key-vault/general/overview) |

비밀 관리 원리(동적 비밀·임대·회수)는 [비밀 관리 코스](../../../secrets-management/README.md)에서 Vault·OpenBao로 실습합니다.

<a id="acm"></a>

## ●● ACM · Cognito

| | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | **ACM**: 공인 인증서 무료 발급·자동 갱신(DNS 검증), ALB·CloudFront·API Gateway에만 붙음(내보내기 가능한 공인 인증서는 유료). 사설 CA 별도. **Cognito**: 사용자 풀(가입·로그인·MFA·OIDC 토큰) + 자격 증명 풀(임시 AWS 자격 증명) | Certificate Manager(LB용 관리 인증서), Identity Platform(고객 인증) | Key Vault·App Service 관리 인증서, Entra External ID(고객 인증) |
| 제약 | ACM 인증서는 리전 단위(CloudFront는 us-east-1). DNS 검증 레코드를 지우면 갱신 실패. Cognito 사용자 풀 속성 일부는 생성 후 변경 불가 | — | — |
| 사용 사례 | 모든 공개 엔드포인트 TLS, 앱 로그인 | 동일 | 동일 |
| 요금 | ACM 공인(내보내기 안 함) 무료, Cognito Lite·Essentials 티어 MAU 1만까지 무료 | 관리 인증서 무료, MAU 기준 | MAU 기준 |
| 공식 문서 | [ACM](https://docs.aws.amazon.com/acm/latest/userguide/acm-overview.html) · [Cognito](https://docs.aws.amazon.com/cognito/latest/developerguide/what-is-amazon-cognito.html) | [Certificate Manager](https://cloud.google.com/certificate-manager/docs/overview) | [External ID](https://learn.microsoft.com/entra/external-id/external-identities-overview) |

<a id="waf"></a>

## ● WAF · Shield

| | AWS WAF · Shield | GCP Cloud Armor | Azure WAF · DDoS Protection |
| --- | --- | --- | --- |
| 기반 | Web ACL(규칙 묶음: 관리형 규칙·속도 제한·IP 집합·지역)을 **CloudFront·ALB·API Gateway·AppSync·Cognito**에 연결. 로그는 S3·CloudWatch Logs·Firehose. Shield Standard는 L3/L4 DDoS 자동 보호(무료), Shield Advanced는 대응팀·비용 보호 | 보안 정책을 외부 ALB 백엔드 서비스에 연결, 사전 구성 WAF 규칙(OWASP), 적응형 보호 | Front Door·Application Gateway에 WAF 정책, DDoS Protection(네트워크·IP 단위) |
| 제약 | Web ACL 용량 단위(WCU) 한도 5,000, 리전 리소스와 CloudFront용은 별도 범위. 오탐을 먼저 `Count` 모드로 관찰 | 외부 LB에만 | SKU별 기능 차이 |
| 사용 사례 | 공개 서비스 앞 SQLi·XSS·봇 차단, 로그인 속도 제한, 로그를 S3에 쌓아 분석 | 동일 | 동일 |
| 요금 | Web ACL **월 $5** + 규칙 월 $1 + 요청 백만 건당 $0.60, Shield Advanced 월 $3,000(1년 약정) | 정책·규칙 월 요금 + 요청, Enterprise 구독 | 정책 시간 요금 + 규칙, DDoS Network Protection 월 고정 |
| 공식 문서 | [WAF](https://docs.aws.amazon.com/waf/latest/developerguide/waf-chapter.html) · [Shield](https://docs.aws.amazon.com/waf/latest/developerguide/shield-chapter.html) | [Cloud Armor](https://cloud.google.com/armor/docs/cloud-armor-overview) | [Azure WAF](https://learn.microsoft.com/azure/web-application-firewall/overview) |

<a id="cloudtrail"></a>

## ● CloudTrail — 감사 기록

| | AWS CloudTrail | GCP Cloud Audit Logs | Azure 활동 로그 |
| --- | --- | --- | --- |
| 기반 | API 호출을 이벤트로 기록(누가·언제·어디서·무엇을·결과). **이벤트 기록**(관리 이벤트 90일, 무료 조회), **추적(trail)** 으로 S3·CloudWatch Logs에 장기 보관, 조직 추적으로 모든 계정 수집. 데이터 이벤트(S3 객체·Lambda 호출)는 별도 선택. CloudTrail Lake는 SQL 조회 | 관리 활동 로그(항상 켜짐, 무료, 400일), 데이터 액세스 로그(대부분 선택, 유료), 시스템 이벤트. 로그 라우터로 버킷·BigQuery에 장기 보관 | 구독 단위 컨트롤 플레인 기록(90일), 진단 설정으로 Log Analytics·스토리지 보관. Entra 로그인·감사 로그는 별도 |
| 제약 | 전달 지연 평균 5분 안팎. 이벤트 기록은 리전별·관리 이벤트만. 첫 번째 관리 이벤트 사본만 무료(같은 이벤트를 두 번째 추적에 남기면 유료) | 데이터 액세스 로그는 양이 많아 비용 주의 | 데이터 플레인(Blob 읽기 등)은 리소스 진단 로그로 |
| 사용 사례 | "누가 이 SG 규칙을 지웠나", AccessDenied 원인, 루트 로그인 탐지, 보안 사고 조사(S3 + Athena) | 동일 | 동일 |
| 요금 | 관리 이벤트 첫 사본 무료, 추가 사본 10만 건당 $2.00, 데이터 이벤트 10만 건당 $0.10, S3 저장 + Athena 스캔 **TB당 $5** | 관리 활동 무료, 데이터 액세스는 Logging 수집 요금 | 활동 로그 무료, 내보내기 대상 요금 |
| 공식 문서 | [CloudTrail](https://docs.aws.amazon.com/awscloudtrail/latest/userguide/cloudtrail-user-guide.html) · [Athena로 조회](https://docs.aws.amazon.com/athena/latest/ug/cloudtrail-logs.html) | [Cloud Audit Logs](https://cloud.google.com/logging/docs/audit) | [활동 로그](https://learn.microsoft.com/azure/azure-monitor/essentials/activity-log) |

LAB: [AWS 13 CloudTrail 조사](../../aws/lessons/13-cloudtrail-investigation.md)

<a id="guardduty"></a>

## GuardDuty — 위협 탐지

| | AWS GuardDuty | GCP Security Command Center | Azure Defender for Cloud |
| --- | --- | --- | --- |
| 기반 | CloudTrail·VPC Flow Logs·DNS 로그를 **사용자가 켜지 않아도** 내부적으로 분석해 탐지 결과(Finding) 생성. 보호 플랜: S3·EKS 감사 로그·런타임·RDS 로그인·Lambda·악성코드 검사. 조직 단위 위임 관리자 | Standard(설정 취약점), Premium·Enterprise(Event Threat Detection·Container Threat Detection) | CSPM(보안 점수) + 워크로드별 Defender 플랜(서버·컨테이너·스토리지·DB) |
| 제약 | 탐지 후 **차단은 직접**(EventBridge → 자동화). 리전마다 켜야 함 | 프리미엄 기능은 유료 티어 | 플랜별 과금 |
| 사용 사례 | 유출 자격 증명 사용, 암호화폐 채굴, 비정상 API 호출 탐지 → EventBridge → 알림 | 동일 | 동일 |
| 요금 | 30일 무료 평가판, 이후 분석한 이벤트·GB 기준 | 티어 구독 | 리소스·시간 기준 |
| 공식 문서 | [GuardDuty](https://docs.aws.amazon.com/guardduty/latest/ug/what-is-guardduty.html) | [Security Command Center](https://cloud.google.com/security-command-center/docs/security-command-center-overview) | [Defender for Cloud](https://learn.microsoft.com/azure/defender-for-cloud/defender-for-cloud-introduction) |

LAB: [AWS 13](../../aws/lessons/13-cloudtrail-investigation.md#lab-13-5-guardduty-샘플-탐지-결과)에서 샘플 탐지 결과를 만들어 봅니다.

<a id="backup"></a>

## ● AWS Backup · AWS Config

| | AWS | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | **Backup**: 백업 계획(주기·보존·복사 대상 리전·계정)을 태그로 리소스(RDS·DynamoDB·EFS·EBS·S3)에 적용, 볼트 잠금(삭제 불가). **Config**: 리소스 설정 변경을 구성 항목으로 기록, 규칙(관리형·사용자)으로 규정 준수 평가, 집계자로 조직 전체 | Backup and DR Service, Cloud Asset Inventory(설정 이력 35일), SCC 취약점 | Azure Backup(Recovery Services 볼트), Azure Policy 규정 준수, Resource Graph(쿼리) |
| 제약 | Backup 복원 테스트는 직접 해야 함(복원 테스트 기능 사용). Config는 기록 항목 수만큼 과금 → 기록 범위 조절 | — | — |
| 사용 사례 | "모든 운영 DB 매일 백업, 35일 보존, DR 리전 복사", "암호화 안 된 EBS 탐지" | 동일 | 동일 |
| 요금 | Backup 저장 GB-월(서비스별), Config 구성 항목 기록당 $0.003 + 규칙 평가당 | 저장·평가 기준 | 보호 인스턴스 + 저장 |
| 공식 문서 | [AWS Backup](https://docs.aws.amazon.com/aws-backup/latest/devguide/whatisbackup.html) · [AWS Config](https://docs.aws.amazon.com/config/latest/developerguide/WhatIsConfig.html) | [Backup and DR](https://cloud.google.com/backup-disaster-recovery/docs/concepts/backup-dr) | [Azure Backup](https://learn.microsoft.com/azure/backup/backup-overview) |

## 확인 문제

1. 관리자 권한(AdministratorAccess)이 있는 IAM 역할이 S3 버킷 삭제에 실패했습니다. IAM 말고 확인할 곳 두 곳은?
2. GCP 관리 활동 로그와 AWS CloudTrail 이벤트 기록의 보존 기간 차이는?
3. ACM 인증서를 CloudFront에 붙이려는데 목록에 안 보입니다. 원인은?
