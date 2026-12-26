# AWS 22. Control Tower 랜딩 존 — 조직·로그/감사 계정·Controls·Account Factory·RCP·Identity Center·위임 관리자

[← AWS 21](21-cloudfront-waf.md) · [AWS 코스](../README.md) · [대응표: 다계정 구성](../../shared/service-map/11-multi-account.md) · 먼저 볼 강의: [AWS 08 멀티 계정 IAM](08-multi-account-iam.md)

새 AWS 계정을 만들 때마다 로그 보관과 보안 설정을 반복하지 않도록 Control Tower에서 공통 구성을 준비합니다. **새 실습 전용 계정**에서 조직을 만들고 로그 보관과 감사 역할을 별도 계정에 나눕니다. 그다음 Sandbox OU에 계정 하나를 등록해 어떤 규칙이 적용되는지 확인합니다.

> **이 강의는 되돌리기 어려운 작업이 있습니다.**
> - 업무 계정이나 이미 조직에 속한 계정에서 하지 마세요. **새로 만든 개인 실습 계정**을 관리 계정으로 씁니다.
> - 멤버 계정을 만들면 지울 수 없고 **폐쇄**만 됩니다. 폐쇄 후 90일 동안 정지 상태로 남고, 그동안 같은 이메일을 다시 못 씁니다. 30일마다 멤버 계정의 10%(최소 10개)까지만 폐쇄할 수 있습니다.
> - 계정마다 **고유 이메일**이 필요합니다. `me+efl-log@example.com`처럼 `+` 주소를 쓰면 메일함 하나로 받을 수 있습니다(메일 서비스가 지원할 때).
> - 되돌리기 어려운 블록은 `export LAB_CONFIRM=yes`를 한 셸에서만 실행되게 막아 두었습니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| 관리 계정 | 조직을 만든 계정. 결제·조직 관리 전용. SCP·RCP가 **적용되지 않으니** 워크로드를 두지 않음 |
| 랜딩 존 | 여러 계정에 공통 보안 규칙을 적용하고 로그 보관과 감사를 분리하기 위한 기본 환경입니다. |
| 로그 보관(Log Archive) 계정 | 조직 CloudTrail·Config 기록이 모이는 S3 버킷을 가진 계정 |
| 감사(Audit) 계정 | 보안 팀이 조직 내 계정의 활동을 조회하고 조사하는 계정입니다. 보안 서비스를 위임받아 관리합니다. |
| 베이스라인 | Control Tower가 OU·계정에 깔아 주는 기본 구성(역할·Config·트레일 연결). OU에 켜면 "등록", 계정이 받으면 "등록(enroll)" |
| Controls | 위험한 작업을 제한하거나(SCP·RCP), 설정 위반을 탐지하거나(Config), 배포 전에 검사하는(CloudFormation 훅) 규칙입니다. |
| Account Factory | Control Tower 방식으로 계정을 만들고 OU에 넣고 베이스라인을 받게 하는 절차 |
| RCP | 리소스 쪽 상한. "조직 밖 주체는 우리 리소스에 접근 불가"를 OU 단위로 |
| 위임 관리자 | 관리 계정 대신 특정 계정(감사 계정)이 조직 전체의 보안 서비스를 운영하게 지정 |

## 2. 구조

**그림 22-1. 논리 구조: 조직·OU·계정과 통제**

```mermaid
flowchart TB
    subgraph ORG["조직 (실습 전용)"]
        MGMT["관리 계정 = 내 실습 계정<br/>Control Tower·Organizations·Identity Center"]
        subgraph SEC["Security OU"]
            LOG["Log Archive 계정<br/>조직 트레일·Config 버킷"]
            AUD["Audit 계정<br/>GuardDuty 위임 관리자·Config 집계"]
        end
        subgraph SBX["Sandbox OU (등록됨)"]
            S1["Sandbox 계정 1<br/>Account Factory로 생성"]
        end
    end
    MGMT -- "Controls: SCP·RCP·Config 규칙" --> SBX
    S1 -. "CloudTrail·Config 기록" .-> LOG
    S1 -. "GuardDuty 결과" .-> AUD
    IC["Identity Center 그룹<br/>sandbox-dev"] -- "권한 세트 PowerUser" --> S1
```

**그림 22-2. 물리 구조: 홈 리전에 모이는 기록과 계정별 수집기**

```mermaid
flowchart TB
    subgraph HOMEREG["홈 리전 = 거버넌스 리전 ($AWS_REGION)"]
        subgraph MG["관리 계정"]
            CT["Control Tower · Identity Center"]
        end
        subgraph LA["Log Archive 계정"]
            LB[("S3: 조직 트레일 · Config 기록")]
        end
        subgraph AU["Audit 계정"]
            AGG["Config 집계 · GuardDuty 위임 관리자"]
        end
        subgraph SB["Sandbox 계정"]
            REC["Config 레코더 · CloudTrail<br/>(거버넌스 리전마다)"]
        end
    end
    CT -.->|"StackSet으로 기준선 배포"| REC
    REC -->|"기록 전달"| LB
    REC -.->|"집계"| AGG
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CT ctrl
    class REC,AGG proc
    class LB store
```

## 3. 동작 흐름

**그림 22-3a. 동작 흐름: 랜딩 존에 공통 기반 만들기**

```mermaid
sequenceDiagram
    autonumber
    participant U as 나 (관리 계정)
    participant O as Organizations
    participant CT as Control Tower
    participant L as Log Archive·Audit 계정
    U->>O: create-organization · create-account(Log, Audit)
    U->>U: Control Tower 서비스 역할 4개 생성
    U->>CT: create-landing-zone (매니페스트: 거버넌스 리전·로그·Config·보안 역할·Identity Center)
    CT->>L: 버킷·조직 트레일·Config 집계·감사 역할 배포 (30~60분)
```

공통 설정을 만든 뒤 새 계정에 적용할 규칙을 정합니다.

**그림 22-3b. 동작 흐름: 조직 단위에 계정과 통제 추가**

```mermaid
sequenceDiagram
    autonumber
    participant U as 나 (관리 계정)
    participant O as Organizations
    participant CT as Control Tower
    participant S as Sandbox 계정
    U->>O: Sandbox OU 생성
    U->>CT: enable-baseline(AWSControlTowerBaseline, 대상 = Sandbox OU)
    U->>O: create-account(Sandbox 1) → Sandbox OU로 이동
    U->>CT: reset-enabled-baseline → 새 계정 등록(enroll)
    CT->>S: AWSControlTowerExecution 역할·Config·트레일 연결
    U->>CT: enable-control(Sandbox OU)
```

## 4. 실습 비용과 되돌리기

| 항목 | 요금 | 되돌리기 | 공식 문서 |
| --- | --- | --- | --- |
| Organizations·OU·SCP·RCP | 무료 | OU·정책은 바로 삭제 가능 | [Organizations](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_introduction.html) |
| 멤버 계정 생성 | 무료 | **폐쇄만 가능**, 90일 정지 후 영구 종료 | [계정 폐쇄](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_accounts_close.html) |
| Control Tower | **무료** (켠 서비스 요금만) | `delete-landing-zone`으로 해제(계정·버킷은 남음) | [요금](https://aws.amazon.com/controltower/pricing/) |
| AWS Config (등록된 계정 × 거버넌스 리전) | 구성 항목 기록당 **$0.003**, 규칙 평가당 **$0.001**부터 → 계정 3개·리전 1개, 변경 적으면 월 $1 안팎 | 베이스라인·랜딩 존 해제 시 중지 | [Config 요금](https://aws.amazon.com/config/pricing/) |
| 조직 CloudTrail | 관리 이벤트 첫 사본 무료, S3 저장 요금 | 랜딩 존 해제 시 트레일 삭제(버킷은 남음) | [CloudTrail 요금](https://aws.amazon.com/cloudtrail/pricing/) |
| GuardDuty (22-7) | 계정마다 **30일 무료 체험**, 이후 분석량 과금 | 감지기 삭제 | [GuardDuty 요금](https://aws.amazon.com/guardduty/pricing/) |
| Identity Center | 무료 | 권한 세트·그룹 삭제 | [Identity Center](https://docs.aws.amazon.com/singlesignon/latest/userguide/what-is.html) |

거버넌스 리전을 **한 곳**으로 두면 실습 기간 비용은 월 몇 달러 이하입니다. 비용 대부분은 Config 기록량에서 나오니, 실습 중 리소스를 많이 만들고 지우면 늘어납니다. 끝나면 8절 순서대로 정리하세요.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　조직 단위와 통제 설정 → 계정별 정책 적용 범위

1. **Skydive에 요청** “이 실습에서 ‘조직 단위와 통제 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 22-0. 사전 점검 (충돌 확인, 무료)’입니다.
3. **결과 확인** **계정별 정책 적용 범위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 로그 보관 계정과 감사 계정을 나누는 이유는? 하나로 합치면 어떤 위험이 생기나요?

실행기 계획 · 기본 제외 15 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
# 계정 이메일: 본인이 받을 수 있는 주소로 바꾸세요 (예: CT_EMAIL_USER=me CT_EMAIL_DOMAIN=example.com)
export CT_EMAIL_USER="${CT_EMAIL_USER:-me}" CT_EMAIL_DOMAIN="${CT_EMAIL_DOMAIN:-example.com}"
export CT_HOME="$AWS_REGION"            # 홈 리전 = 거버넌스 리전 1곳
export LZ_VERSION="${LZ_VERSION:-4.0}"
```

### LAB 22-0. 사전 점검 (충돌 확인, 무료)

<!-- lab: paid tier=cloud -->
```bash
aws sts get-caller-identity --query '[Account,Arn]' --output text
aws organizations describe-organization --query 'Organization.[Id,MasterAccountId,FeatureSet]' --output text 2>&1 | head -1
aws cloudtrail describe-trails --query 'trailList[].[Name,IsOrganizationTrail,HomeRegion]' --output text
aws configservice describe-configuration-recorders --query 'ConfigurationRecorders[].name' --output text
aws controltower list-landing-zones --query 'landingZones[].arn' --output text
```

`describe-organization`이 `AWSOrganizationsNotInUseException`이면 새 조직을 만들 수 있습니다. 이미 다른 조직의 멤버라면 이 계정에서는 진행하지 마세요. 기존 트레일·Config 기록기가 있으면 Control Tower가 같은 이름 리소스와 충돌할 수 있으니 실습 계정에서는 비워 둡니다.

### LAB 22-1. 조직 + Log Archive·Audit 계정 (되돌리기 어려움)

<!-- lab: paid tier=cloud -->
```bash
if [ "${LAB_CONFIRM:-}" = "yes" ]; then
  aws organizations create-organization --feature-set ALL --query Organization.Id --output text
  for name in log audit; do
    REQ=$(aws organizations create-account --email "$CT_EMAIL_USER+efl-$name@$CT_EMAIL_DOMAIN" \
      --account-name "efl-$name" --tags "Key=LabId,Value=$LAB_ID" --query CreateAccountStatus.Id --output text)
    lab_save "CT_REQ_${name^^}" "$REQ"
  done
else
  echo "계정을 만들려면 export LAB_CONFIRM=yes 후 다시 실행하세요 (계정은 폐쇄만 가능)."
fi
acct_state() { aws organizations describe-create-account-status --create-account-request-id "$1" \
  --query CreateAccountStatus.State --output text; }
wait_for "Log 계정" SUCCEEDED acct_state "$CT_REQ_LOG"
wait_for "Audit 계정" SUCCEEDED acct_state "$CT_REQ_AUDIT"
lab_save CT_LOG_ID "$(aws organizations describe-create-account-status --create-account-request-id "$CT_REQ_LOG" --query CreateAccountStatus.AccountId --output text)"
lab_save CT_AUDIT_ID "$(aws organizations describe-create-account-status --create-account-request-id "$CT_REQ_AUDIT" --query CreateAccountStatus.AccountId --output text)"
lab_save ORG_ROOT "$(aws organizations list-roots --query 'Roots[0].Id' --output text)"
echo "log=$CT_LOG_ID audit=$CT_AUDIT_ID root=$ORG_ROOT"
```

새 멤버 계정에는 관리 계정이 맡을 수 있는 `OrganizationAccountAccessRole`이 자동으로 생기고, 루트 비밀번호는 설정되지 않은 상태입니다.

### LAB 22-2. OU와 Control Tower 서비스 역할

<!-- lab: paid tier=cloud -->
```bash
lab_save OU_SECURITY "$(aws organizations create-organizational-unit --parent-id "$ORG_ROOT" --name Security \
  --tags "Key=LabId,Value=$LAB_ID" --query OrganizationalUnit.Id --output text)"
lab_save OU_SANDBOX "$(aws organizations create-organizational-unit --parent-id "$ORG_ROOT" --name Sandbox \
  --tags "Key=LabId,Value=$LAB_ID" --query OrganizationalUnit.Id --output text)"
for a in "$CT_LOG_ID" "$CT_AUDIT_ID"; do
  aws organizations move-account --account-id "$a" --source-parent-id "$ORG_ROOT" --destination-parent-id "$OU_SECURITY"
done

mk_ct_role() {  # mk_ct_role 역할이름 신뢰서비스
  printf '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Principal":{"Service":"%s"},"Action":"sts:AssumeRole"}]}' "$2" \
    > "$LAB_DIR/$1-trust.json"
  aws iam create-role --role-name "$1" --path /service-role/ --assume-role-policy-document "file://$LAB_DIR/$1-trust.json" \
    --query Role.Arn --output text
}
mk_ct_role AWSControlTowerAdmin controltower.amazonaws.com
aws iam put-role-policy --role-name AWSControlTowerAdmin --policy-name AWSControlTowerAdminPolicy --policy-document \
  '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":"ec2:DescribeAvailabilityZones","Resource":"*"}]}'
aws iam attach-role-policy --role-name AWSControlTowerAdmin --policy-arn arn:aws:iam::aws:policy/service-role/AWSControlTowerServiceRolePolicy

mk_ct_role AWSControlTowerCloudTrailRole cloudtrail.amazonaws.com
aws iam put-role-policy --role-name AWSControlTowerCloudTrailRole --policy-name AWSControlTowerCloudTrailRolePolicy --policy-document \
  '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":["logs:CreateLogStream","logs:PutLogEvents"],"Resource":"arn:aws:logs:*:*:log-group:aws-controltower/CloudTrailLogs:*"}]}'

mk_ct_role AWSControlTowerStackSetRole cloudformation.amazonaws.com
aws iam put-role-policy --role-name AWSControlTowerStackSetRole --policy-name AWSControlTowerStackSetRolePolicy --policy-document \
  '{"Version":"2012-10-17","Statement":[{"Effect":"Allow","Action":"sts:AssumeRole","Resource":"arn:aws:iam::*:role/AWSControlTowerExecution"}]}'

mk_ct_role AWSControlTowerConfigAggregatorRoleForOrganizations config.amazonaws.com
aws iam attach-role-policy --role-name AWSControlTowerConfigAggregatorRoleForOrganizations \
  --policy-arn arn:aws:iam::aws:policy/service-role/AWSConfigRoleForOrganizations
```

역할 이름·정책은 AWS 문서 [API로만 랜딩 존 설정하기](https://docs.aws.amazon.com/controltower/latest/userguide/walkthrough-api-setup.html)의 예제와 같습니다. 콘솔로 시작하면 이 역할들을 Control Tower가 대신 만듭니다.

### LAB 22-3. 랜딩 존 만들기 (30~60분)

<!-- lab: paid tier=cloud -->
```bash
python3 - > "$LAB_DIR/lz-manifest.json" <<'EOF'
import json, os
e = os.environ
print(json.dumps({
  "governedRegions": [e["CT_HOME"]],
  "accessManagement": {"enabled": True},                    # IAM Identity Center 연동
  "securityRoles": {"enabled": True, "accountId": e["CT_AUDIT_ID"]},
  "centralizedLogging": {"enabled": True, "accountId": e["CT_LOG_ID"],
      "configurations": {"loggingBucket": {"retentionDays": 30}, "accessLoggingBucket": {"retentionDays": 30}}},
  "config": {"enabled": True, "accountId": e["CT_AUDIT_ID"],
      "configurations": {"loggingBucket": {"retentionDays": 30}, "accessLoggingBucket": {"retentionDays": 30}}},
  "backup": {"enabled": False}}, indent=1))
EOF
cat "$LAB_DIR/lz-manifest.json"
if [ "${LAB_CONFIRM:-}" = "yes" ]; then
  aws controltower create-landing-zone --landing-zone-version "$LZ_VERSION" --manifest "file://$LAB_DIR/lz-manifest.json" \
    --tags "LabId=$LAB_ID" --query '[arn,operationIdentifier]' --output text | tee "$LAB_DIR/lz.out"
  lab_save LZ_ARN "$(cut -f1 "$LAB_DIR/lz.out")"; lab_save LZ_OP "$(cut -f2 "$LAB_DIR/lz.out")"
fi
lz_state() { aws controltower get-landing-zone-operation --operation-identifier "$LZ_OP" --query operationDetails.status --output text; }
wait_for "랜딩 존" SUCCEEDED lz_state || \
  aws controltower get-landing-zone-operation --operation-identifier "$LZ_OP" --query operationDetails.statusMessage --output text
aws controltower get-landing-zone --landing-zone-identifier "$LZ_ARN" \
  --query 'landingZone.[status,version,latestAvailableVersion,driftStatus.status]' --output text
```

`wait_for`는 15분까지 기다리니, 시간 초과가 나면 같은 줄을 다시 실행하세요. 매니페스트 형식은 랜딩 존 버전마다 다릅니다. 이 매니페스트는 **4.0** 형식이며(Config를 켜면 보안 역할·Identity Center를 함께 켤 수 있음), 3.x를 쓰려면 [API 랜딩 존 시작](https://docs.aws.amazon.com/controltower/latest/userguide/lz-api-launch.html)의 해당 버전 예제를 따르세요.

### LAB 22-4. Sandbox OU 등록 (베이스라인)

<!-- lab: paid tier=cloud -->
```bash
lab_save CT_BASELINE "$(aws controltower list-baselines --query "baselines[?name=='AWSControlTowerBaseline'].arn | [0]" --output text)"
IC_BASELINE=$(aws controltower list-baselines --query "baselines[?name=='IdentityCenterBaseline'].arn | [0]" --output text)
IC_ENABLED=$(aws controltower list-enabled-baselines \
  --query "enabledBaselines[?baselineIdentifier=='$IC_BASELINE'].arn | [0]" --output text)
# 베이스라인 버전: 이미 등록된 베이스라인이 있으면 그 버전, 없으면 문서의 호환 표에서 랜딩 존 버전에 맞는 값을 BL_VER로 지정
BL_VER="${BL_VER:-$(aws controltower list-enabled-baselines \
  --query "enabledBaselines[?baselineIdentifier=='$CT_BASELINE'].baselineVersion | [0]" --output text)}"
lab_save OU_SANDBOX_ARN "$(aws organizations describe-organizational-unit --organizational-unit-id "$OU_SANDBOX" \
  --query OrganizationalUnit.Arn --output text)"
echo "baseline=$CT_BASELINE version=$BL_VER identityCenter=$IC_ENABLED"

BL_OP=$(aws controltower enable-baseline --baseline-identifier "$CT_BASELINE" --baseline-version "$BL_VER" \
  --target-identifier "$OU_SANDBOX_ARN" --parameters "[{\"key\":\"IdentityCenterEnabledBaselineArn\",\"value\":\"$IC_ENABLED\"}]" \
  --tags "LabId=$LAB_ID" --query operationIdentifier --output text)
bl_state() { aws controltower get-baseline-operation --operation-identifier "$1" --query baselineOperation.status --output text; }
wait_for "OU 등록" SUCCEEDED bl_state "$BL_OP"
lab_save SANDBOX_BL_ARN "$(aws controltower list-enabled-baselines \
  --query "enabledBaselines[?targetIdentifier=='$OU_SANDBOX_ARN'].arn | [0]" --output text)"
```

Identity Center를 끈 랜딩 존이면 `--parameters`를 빼고 실행합니다. 절차와 인자는 [OU 등록 예제](https://docs.aws.amazon.com/controltower/latest/userguide/walkthrough-baseline-steps.html)·[베이스라인 API 예제](https://docs.aws.amazon.com/controltower/latest/userguide/baseline-api-examples.html)를 따랐습니다.

### LAB 22-5. Account Factory 방식으로 Sandbox 계정 만들기 (되돌리기 어려움)

<!-- lab: paid tier=cloud -->
```bash
if [ "${LAB_CONFIRM:-}" = "yes" ]; then
  lab_save CT_REQ_SBX "$(aws organizations create-account --email "$CT_EMAIL_USER+efl-sbx1@$CT_EMAIL_DOMAIN" \
    --account-name efl-sandbox-1 --tags "Key=LabId,Value=$LAB_ID" --query CreateAccountStatus.Id --output text)"
fi
wait_for "Sandbox 계정" SUCCEEDED acct_state "$CT_REQ_SBX"
lab_save CT_SBX_ID "$(aws organizations describe-create-account-status --create-account-request-id "$CT_REQ_SBX" \
  --query CreateAccountStatus.AccountId --output text)"
aws organizations move-account --account-id "$CT_SBX_ID" --source-parent-id "$ORG_ROOT" --destination-parent-id "$OU_SANDBOX"

# 등록된 OU로 옮긴 계정은 베이스라인을 다시 적용(reset)해야 등록(enroll)됨
BL_OP=$(aws controltower reset-enabled-baseline --enabled-baseline-identifier "$SANDBOX_BL_ARN" --query operationIdentifier --output text)
wait_for "계정 등록" SUCCEEDED bl_state "$BL_OP"
aws controltower list-enabled-baselines --query "enabledBaselines[?parentIdentifier=='$SANDBOX_BL_ARN'].[targetIdentifier,statusSummary.status]" --output table
```

콘솔의 Account Factory나 Service Catalog 제품으로 만들어도 결과는 같습니다. 계정 요청을 Git PR로 받고 싶다면 9절의 AFT를 씁니다.

### LAB 22-6. Controls·RCP·루트 접근 중앙 관리

<!-- lab: paid tier=cloud -->
```bash
# 1) Control Tower 예방 컨트롤 하나를 Sandbox OU에 (루트 사용자 작업 금지)
CTRL="arn:aws:controltower:$CT_HOME::control/AWS-GR_RESTRICT_ROOT_USER"
aws controlcatalog list-controls --query "Controls[?contains(Name, 'root')].[Arn,Name,Behavior]" --output table | head -20
CT_OP=$(aws controltower enable-control --control-identifier "$CTRL" --target-identifier "$OU_SANDBOX_ARN" \
  --query operationIdentifier --output text)
ctl_state() { aws controltower get-control-operation --operation-identifier "$1" --query controlOperation.status --output text; }
wait_for "컨트롤" SUCCEEDED ctl_state "$CT_OP"
aws controltower list-enabled-controls --target-identifier "$OU_SANDBOX_ARN" --query 'enabledControls[].controlIdentifier' --output text

# 2) RCP: 조직 밖 주체는 Sandbox OU 계정의 S3·KMS·SQS·Secrets Manager·STS에 접근 불가
aws organizations enable-policy-type --root-id "$ORG_ROOT" --policy-type RESOURCE_CONTROL_POLICY
ORG_ID=$(aws organizations describe-organization --query Organization.Id --output text)
cat > "$LAB_DIR/rcp.json" <<EOF
{ "Version": "2012-10-17", "Statement": [{
  "Sid": "EnforceOrgIdentities", "Effect": "Deny", "Principal": "*",
  "Action": ["s3:*", "sqs:*", "kms:*", "secretsmanager:*", "sts:AssumeRole"], "Resource": "*",
  "Condition": {
    "StringNotEqualsIfExists": { "aws:PrincipalOrgID": "$ORG_ID" },
    "BoolIfExists": { "aws:PrincipalIsAWSService": "false" } } }] }
EOF
lab_save RCP_ID "$(aws organizations create-policy --name efl-org-only --type RESOURCE_CONTROL_POLICY \
  --description "deny principals outside org" --content "file://$LAB_DIR/rcp.json" --query Policy.PolicySummary.Id --output text)"
aws organizations attach-policy --policy-id "$RCP_ID" --target-id "$OU_SANDBOX"

# 3) 멤버 계정 루트 자격 증명 중앙 관리 (새 계정은 루트 자격 증명 없이 생성)
aws organizations enable-aws-service-access --service-principal iam.amazonaws.com
aws iam enable-organizations-root-credentials-management --query EnabledFeatures --output text
aws iam enable-organizations-root-sessions --query EnabledFeatures --output text
```

RCP는 서비스 주체(`aws:PrincipalIsAWSService`)를 예외로 둬야 CloudTrail·Config 같은 AWS 서비스의 버킷 쓰기가 막히지 않습니다. 외부 파트너가 접근해야 하는 리소스가 있다면 태그 조건으로 예외를 추가합니다([RCP 문서](https://docs.aws.amazon.com/organizations/latest/userguide/orgs_manage_policies_rcps.html)).

### LAB 22-7. GuardDuty 위임 관리자 = Audit 계정

<!-- lab: paid tier=cloud -->
```bash
aws guardduty enable-organization-admin-account --admin-account-id "$CT_AUDIT_ID"
aws organizations list-delegated-administrators --query 'DelegatedAdministrators[].[Id,Name]' --output text

# Audit 계정에서 실행: Control Tower가 만든 실행 역할을 관리 계정에서 맡음
as_audit() {
  local c
  c=$(aws sts assume-role --role-arn "arn:aws:iam::$CT_AUDIT_ID:role/AWSControlTowerExecution" --role-session-name efl-lab \
    --query 'Credentials.[AccessKeyId,SecretAccessKey,SessionToken]' --output text)
  AWS_ACCESS_KEY_ID=$(echo "$c" | cut -f1) AWS_SECRET_ACCESS_KEY=$(echo "$c" | cut -f2) AWS_SESSION_TOKEN=$(echo "$c" | cut -f3) "$@"
}
DET=$(as_audit aws guardduty list-detectors --query 'DetectorIds[0]' --output text)
as_audit aws guardduty update-organization-configuration --detector-id "$DET" --auto-enable-organization-members ALL
as_audit aws guardduty list-members --detector-id "$DET" --query 'Members[].[AccountId,RelationshipStatus]' --output table
```

Security Hub·IAM Access Analyzer·Detective도 같은 방식(관리 계정에서 위임 → 감사 계정에서 조직 설정)입니다. Config 집계는 랜딩 존이 감사 계정에 이미 만들어 둡니다(4.0은 서비스 연결 집계자).

### LAB 22-8. Identity Center 권한 세트를 그룹 × 계정에 할당

<!-- lab: paid tier=cloud -->
```bash
read -r IC_ARN IC_STORE < <(aws sso-admin list-instances --query 'Instances[0].[InstanceArn,IdentityStoreId]' --output text)
lab_save IC_ARN "$IC_ARN"; lab_save IC_STORE "$IC_STORE"
lab_save PS_ARN "$(aws sso-admin create-permission-set --instance-arn "$IC_ARN" --name EflSandboxPowerUser \
  --session-duration PT4H --description "sandbox power user" --query PermissionSet.PermissionSetArn --output text)"
aws sso-admin attach-managed-policy-to-permission-set --instance-arn "$IC_ARN" --permission-set-arn "$PS_ARN" \
  --managed-policy-arn arn:aws:iam::aws:policy/PowerUserAccess
lab_save IC_GROUP "$(aws identitystore create-group --identity-store-id "$IC_STORE" --display-name efl-sandbox-dev \
  --query GroupId --output text)"
aws sso-admin create-account-assignment --instance-arn "$IC_ARN" --permission-set-arn "$PS_ARN" \
  --target-type AWS_ACCOUNT --target-id "$CT_SBX_ID" --principal-type GROUP --principal-id "$IC_GROUP" \
  --query 'AccountAssignmentCreationStatus.Status' --output text
sleep 20
aws sso-admin list-account-assignments --instance-arn "$IC_ARN" --account-id "$CT_SBX_ID" --permission-set-arn "$PS_ARN" \
  --query 'AccountAssignments[].[PrincipalType,PrincipalId]' --output text
```

그룹에 사용자를 넣으면(`identitystore create-user`·`create-group-membership`, 또는 외부 IdP SCIM 동기화) 그 사용자는 AWS 액세스 포털에서 Sandbox 계정에 PowerUser로 들어갑니다. Sandbox 계정 안에는 `AWSReservedSSO_EflSandboxPowerUser_…` 역할이 생깁니다.

## 6. GCP·Azure에서 같은 일

| 할 일 | GCP | Azure |
| --- | --- | --- |
| 계층 만들기 | 폴더 생성, 프로젝트를 폴더 아래에 | 관리 그룹 생성, 구독을 관리 그룹에 |
| 울타리 | 조직 정책(`gcp.resourceLocations` 등) | Azure Policy 할당(허용 위치 등) |
| 감사 로그 모으기 | 조직 집계 싱크 → 로깅 프로젝트 | 정책(DeployIfNotExists)으로 구독 활동 로그 진단 설정 |
| 보안 서비스 | Security Command Center 조직 활성화 | Defender for Cloud 플랜(관리 그룹 단위 정책) |
| 랜딩 존 통째로 | Cloud Setup → Terraform 내려받기 | ALZ 가속기(Bicep·Terraform) |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: 폴더 → 프로젝트, 조직 정책(리전 제한), 조직 감사 로그 집계 싱크
gcloud resource-manager folders create --display-name sandbox --organization ORG_ID
gcloud projects create "efl-sbx-$(od -An -N3 -tx1 /dev/urandom | tr -d " \n")" --folder FOLDER_ID
cat > /tmp/locations.yaml <<'EOF'
name: folders/FOLDER_ID/policies/gcp.resourceLocations
spec:
  rules:
  - values:
      allowedValues: ["in:asia-northeast3-locations"]
EOF
gcloud org-policies set-policy /tmp/locations.yaml
gcloud logging sinks create org-audit storage.googleapis.com/ORG_AUDIT_BUCKET --organization ORG_ID --include-children \
  --log-filter 'logName:"cloudaudit.googleapis.com"'
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: 관리 그룹 → 구독 이동, 허용 위치 정책을 관리 그룹에 할당
az account management-group create --name efl-sandbox --display-name "EFL Sandbox"
az account management-group subscription add --name efl-sandbox --subscription SUBSCRIPTION_ID
az policy assignment create --name allowed-locations --display-name "Allowed locations" \
  --scope /providers/Microsoft.Management/managementGroups/efl-sandbox \
  --policy e56962a6-4747-49cd-b67b-bf8b01975c4c --params '{"listOfAllowedLocations":{"value":["koreacentral"]}}'
```

GCP 프로젝트는 삭제 후 30일 안에 복원할 수 있어 AWS 계정보다 실습 부담이 적습니다. Azure 구독 생성은 청구 계정(EA·MCA) 권한이 필요해 개인 실습에서는 기존 구독을 관리 그룹에 옮기는 것까지가 현실적입니다.

## 7. 정리 (순서 중요)

<!-- lab: paid tier=cloud -->
```bash
# 1) 권한 할당·권한 세트·그룹
aws sso-admin delete-account-assignment --instance-arn "$IC_ARN" --permission-set-arn "$PS_ARN" \
  --target-type AWS_ACCOUNT --target-id "$CT_SBX_ID" --principal-type GROUP --principal-id "$IC_GROUP"
sleep 20
aws sso-admin delete-permission-set --instance-arn "$IC_ARN" --permission-set-arn "$PS_ARN"
aws identitystore delete-group --identity-store-id "$IC_STORE" --group-id "$IC_GROUP"
# 2) GuardDuty: Audit 계정 감지기와 위임 해제 (30일 체험 안에 끄면 요금 없음)
as_audit aws guardduty delete-detector --detector-id "$DET"
aws guardduty disable-organization-admin-account --admin-account-id "$CT_AUDIT_ID"
# 3) RCP·컨트롤
aws organizations detach-policy --policy-id "$RCP_ID" --target-id "$OU_SANDBOX"
aws organizations delete-policy --policy-id "$RCP_ID"
aws controltower disable-control --control-identifier "$CTRL" --target-identifier "$OU_SANDBOX_ARN"
# 4) 랜딩 존 해제 (OU 등록·조직 트레일·Config 연동 제거, 1시간 안팎. 버킷과 계정은 남음)
aws controltower delete-landing-zone --landing-zone-identifier "$LZ_ARN" --query operationIdentifier --output text
```

랜딩 존 해제가 끝나면 계정을 폐쇄합니다. **폐쇄는 되돌리기 어려우니** 남길 데이터(로그 버킷 등)가 없는지 확인한 뒤 실행하세요.

<!-- lab: paid tier=cloud -->
```bash
if [ "${LAB_CONFIRM:-}" = "yes" ]; then
  for a in "$CT_SBX_ID" "$CT_AUDIT_ID" "$CT_LOG_ID"; do aws organizations close-account --account-id "$a"; done
fi
aws organizations list-accounts --query 'Accounts[].[Id,Name,Status]' --output table     # PENDING_CLOSURE → SUSPENDED
```

폐쇄한 계정은 90일 동안 조직에 `SUSPENDED`로 남습니다. 그 뒤 조직을 지우려면(`delete-organization`) 멤버가 모두 빠져야 하고, Control Tower 서비스 역할 4개는 `aws iam delete-role-policy`·`detach-role-policy`·`delete-role`로 지웁니다. 관리 계정(실습 계정) 자체는 루트 사용자로 로그인해 계정 설정에서 폐쇄합니다.

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 관리 계정에는 SCP·RCP가 안 걸림 | 관리 계정에서 워크로드·사람 작업을 하지 않는 것이 유일한 방어 |
| Control Tower 밖에서 고치기 | 콘솔·CLI로 Control Tower가 만든 SCP·역할·OU를 직접 바꾸면 **드리프트** → 랜딩 존 `reset-landing-zone`·베이스라인 reset 필요 |
| 계정 이메일 | 계정마다 고유, 폐쇄 후 90일 재사용 불가. 공유 메일함(+주소)으로 관리 |
| 폐쇄 한도 | 30일마다 멤버 계정의 10%(최소 10개) |
| 거버넌스 리전 | 리전을 늘리면 Config 비용이 계정 × 리전으로 늘어남. 거버넌스 밖 리전은 리전 거부 컨트롤로 막음 |
| 기존 조직 도입 | 이미 트레일·Config·SCP가 있으면 이름 충돌·중복 과금 → 사전 정리 계획 |
| 위임 관리자 | 서비스마다 위임 API가 다름. 리전 단위 서비스는 리전마다 설정 |
| 랜딩 존 버전 | 매니페스트 형식이 버전마다 다르고, 업데이트 후 OU를 다시 등록(reset)해야 함 |

## 9. AFT · CfCT (계정 생성·커스터마이즈 자동화)

| | AFT (Account Factory for Terraform) | CfCT (Customizations for Control Tower) |
| --- | --- | --- |
| 무엇 | 계정 요청을 Git 저장소의 Terraform(`aft-account-request` 모듈)로 받아 계정 생성 → 전역 커스터마이즈 → 계정별 커스터마이즈를 파이프라인으로 | CloudFormation 템플릿·SCP를 `manifest.yaml`로 OU·계정에 배포. 계정이 생성·등록되면 자동 실행 |
| 깔리는 것 | 전용 **AFT 관리 계정**, 저장소 4개(요청·전역·계정별·프로비저닝), CodePipeline·CodeBuild·Step Functions·Lambda·DynamoDB·SQS·S3 | CodePipeline·CodeBuild·Step Functions·S3(관리 계정) |
| 비용 | 계정 생성마다 파이프라인 실행 요금 + 상시 리소스. VPC 옵션(`aft_enable_vpc`)을 켜면 NAT 게이트웨이 시간 요금이 커서, 실습은 끄는 것을 권장 | 실행할 때만 파이프라인 요금, 상시 비용 작음 |
| 언제 | Terraform으로 인프라를 관리하는 팀, 계정 요청을 PR 리뷰로 받고 싶을 때 | CloudFormation 중심, 계정 기본 리소스만 맞추면 될 때 |
| 공식 문서 | [AFT 개요](https://docs.aws.amazon.com/controltower/latest/userguide/aft-overview.html) | [CfCT 개요](https://docs.aws.amazon.com/controltower/latest/userguide/cfct-overview.html) |

<!-- lab: paid tier=cloud -->
```bash
# AFT 계정 요청 예시 (aft-account-request 저장소에 넣는 Terraform. 실행하지 않음, 설명용)
cat > "$LAB_DIR/aft-request.tf" <<'EOF'
module "sandbox_2" {
  source = "./modules/aft-account-request"
  control_tower_parameters = {
    AccountEmail              = "me+efl-sbx2@example.com"
    AccountName               = "efl-sandbox-2"
    ManagedOrganizationalUnit = "Sandbox"
    SSOUserEmail              = "me@example.com"
    SSOUserFirstName          = "Lab"
    SSOUserLastName           = "User"
  }
  account_tags              = { LabId = "efl" }
  account_customizations_name = "sandbox"
}
EOF
cat "$LAB_DIR/aft-request.tf"
```

이 코스의 [AWS 17 StackSet](17-cloudformation-stacksets.md)은 CfCT가 내부에서 쓰는 방식(StackSet으로 OU에 배포)을 손으로 해 본 것이고, 리포의 [Terraform](../../../provisioning/terraform/README.md)·[Terragrunt](../../../provisioning/terragrunt/README.md) 코스는 AFT의 커스터마이즈 저장소를 작성하는 데 그대로 쓰입니다.

## 10. 문제 해결

| 증상 | 확인 |
| --- | --- |
| `create-landing-zone` 실패 | `get-landing-zone-operation`의 `statusMessage`, 서비스 역할 4개 이름·경로(`/service-role/`), 매니페스트 버전 형식, 기존 트레일·Config 충돌 |
| OU 등록 실패 | 베이스라인 버전, Identity Center 베이스라인 ARN 파라미터, OU 안 계정에 `AWSControlTowerExecution` 역할 |
| 계정 등록(enroll) 실패 | 계정 안 기존 Config 기록기·전달 채널, SCP가 Control Tower 역할을 막는지 |
| 컨트롤 활성화 실패 | 컨트롤 ID 형식(리전·카탈로그 ARN), 대상 OU가 등록됐는지, OU 안 계정 수 한도 |
| RCP 적용 후 서비스 오류 | 서비스 주체 예외(`aws:PrincipalIsAWSService`), 조직 밖 파트너 접근 예외 태그 |
| `assume-role` 거부 | 대상 계정이 등록됐는지(`AWSControlTowerExecution` 존재), 관리 계정 자격 증명인지 |

## 11. 확인 문제

1. 로그 보관 계정과 감사 계정을 나누는 이유는? 하나로 합치면 어떤 위험이 생기나요?
2. Sandbox OU에 "조직 밖 접근 금지" RCP를 걸었는데 외부 SaaS가 S3에 써야 합니다. 정책을 어떻게 바꾸나요?
3. 계정을 하나 만드는 데 AFT·CfCT·콘솔 Account Factory 중 무엇을 고르겠습니까? 팀 규모·도구 관점에서 설명해 보세요.
4. 관리 계정의 루트 사용자와 멤버 계정 루트 사용자는 각각 어떻게 보호해야 하나요?
