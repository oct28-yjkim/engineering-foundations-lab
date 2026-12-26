# AWS 17. CloudFormation StackSet — 여러 리전·계정에 같은 기본 구성 배포, 드리프트·변경 세트

[← AWS 16](16-route53-resolver.md) · [AWS 코스](../README.md) · [대응표: CI/CD·운영 도구](../../shared/service-map/09-delivery-operations.md#cloudformation) · [다음: AWS 18 CodePipeline →](18-codepipeline.md)

여러 리전에 같은 설정을 배포한 뒤 한 곳에서만 값을 바꾸면 어떻게 찾을까요? StackSet으로 us-east-1과 ap-northeast-2에 알림과 로그 설정을 배포합니다. 리전별로 지정한 값과 배포 후 누군가 직접 바꾼 값을 구분해 봅니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| 스택 | 템플릿 하나로 만든 리소스 묶음. 같이 만들고 같이 지움 |
| StackSet | 하나의 템플릿으로 여러 계정과 리전에 스택을 배포하고 관리합니다. |
| 스택 인스턴스 | StackSet이 특정 계정·리전에 만든 스택 하나 |
| self-managed | 관리 역할·실행 역할을 내가 만든 방식. 조직 밖 계정에도 가능 |
| service-managed | Organizations와 연동. OU를 대상으로 하고 **새 계정이 OU에 들어오면 자동 배포** |
| 작업 기본 설정 | 동시에 몇 리전·계정, 몇 개 실패하면 멈출지 |
| 드리프트 | 콘솔이나 CLI에서 직접 바꾸는 등의 이유로 실제 자원과 템플릿의 설정이 달라진 상태입니다. |
| 변경 세트 | 배포하면 어떤 자원이 추가·변경·교체·삭제될지 미리 보여 줍니다. |

## 2. 구조

**그림 17-1. 물리 구조: 관리 계정과 대상 계정·리전 배치**

```mermaid
flowchart TB
    subgraph ADM["관리 계정 (이 실습에서는 내 계정)"]
        SS["StackSet efl-baseline<br/>템플릿 + 파라미터"]
        AR["관리 역할<br/>$PREFIX-cfn-ss-admin"]
    end
    subgraph T["대상 계정 (이 실습에서는 같은 계정)"]
        ER["실행 역할<br/>$PREFIX-cfn-ss-exec"]
        subgraph R1["us-east-1"]
            S1["스택 인스턴스<br/>SNS · SSM · 로그 그룹"]
        end
        subgraph R2["ap-northeast-2"]
            S2["스택 인스턴스<br/>(파라미터 덮어쓰기)"]
        end
    end
    SS --> AR -- "AssumeRole" --> ER --> S1
    ER --> S2
```

**그림 17-2. 논리 구조: StackSet·스택 인스턴스·스택**

```mermaid
flowchart LR
    SS["StackSet<br/>템플릿 + 기본 파라미터"] -->|"계정 × 리전마다"| SI["스택 인스턴스"]
    SI -->|"실제로 만듦"| STK["스택"]
    STK -->|"가짐"| RES["리소스<br/>SNS · SSM · 로그 그룹"]
    OVR["파라미터 덮어쓰기"] -->|"특정 인스턴스에"| SI
    OP["작업 설정<br/>동시 실행 수 · 실패 허용 수"] -.->|"배포 속도 제어"| SS
    DRIFT["드리프트 감지"] -.->|"템플릿과 비교"| STK
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class OP,DRIFT ctrl
```

## 3. 동작 흐름

**그림 17-3. 동작 흐름: StackSet 배포 한 번**

```mermaid
sequenceDiagram
    autonumber
    participant U as 나
    participant CF as CloudFormation (관리 리전)
    participant AR as 관리 역할
    participant ER as 대상 계정 실행 역할
    participant R as 대상 리전 CloudFormation
    U->>CF: create-stack-instances (계정 1 × 리전 2, 병렬 2, 실패 허용 0)
    CF->>AR: 역할 맡기
    AR->>ER: 대상 계정의 실행 역할 맡기
    par us-east-1
        ER->>R: 스택 생성
    and ap-northeast-2
        ER->>R: 스택 생성
    end
    R-->>CF: 인스턴스별 상태 CURRENT / OUTDATED / INOPERABLE
    CF-->>U: 작업 SUCCEEDED (하나라도 실패 허용치를 넘으면 STOPPED)
```

## 4. 실습 비용

| 리소스 | 요금 | 공식 요금 |
| --- | --- | --- |
| CloudFormation (AWS 리소스 유형) | **무료** (서드파티 리소스 유형만 핸들러 작업당 $0.0009) | [CloudFormation 요금](https://aws.amazon.com/cloudformation/pricing/) |
| SNS 토픽 2개 | 토픽 자체 무료, 게시 100만 건까지 무료 | [SNS 요금](https://aws.amazon.com/sns/pricing/) |
| SSM 표준 파라미터 | 무료 | [SSM 요금](https://aws.amazon.com/systems-manager/pricing/) |
| 빈 로그 그룹 | 저장 데이터가 없으면 0원 | [CloudWatch 요금](https://aws.amazon.com/cloudwatch/pricing/) |

**거의 0원**입니다. 실제 운영에서 StackSet으로 Config 규칙·GuardDuty·로그 구독 같은 유료 리소스를 깔면 계정 × 리전 수만큼 곱해지니 배포 전에 계산하세요.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　배포할 계정과 리전 → 대상별 스택 성공 여부

1. **Skydive에 요청** “이 실습에서 ‘배포할 계정과 리전’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 17-1. 관리 역할·실행 역할 (self-managed)’입니다.
3. **결과 확인** **대상별 스택 성공 여부**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 08의 SCP(허용 리전 제한)가 걸린 OU에 StackSet을 배포하면 어떤 리전 인스턴스가 실패하나요? 어떻게 설계해야 하나요?

실행기 계획 · 기본 제외 11 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
source managed-cloud/aws/labs/net.sh
export SS_NAME="$PREFIX-baseline" SS_REGIONS="us-east-1 ap-northeast-2"
```

### LAB 17-1. 관리 역할·실행 역할 (self-managed)

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/ss-admin-trust.json" <<'EOF'
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Principal": { "Service": "cloudformation.amazonaws.com" }, "Action": "sts:AssumeRole" }] }
EOF
lab_save SS_ADMIN_ARN "$(aws iam create-role --role-name "$PREFIX-cfn-ss-admin" \
  --assume-role-policy-document "file://$LAB_DIR/ss-admin-trust.json" --tags "Key=LabId,Value=$LAB_ID" \
  --query Role.Arn --output text)"
cat > "$LAB_DIR/ss-admin-policy.json" <<EOF
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Action": "sts:AssumeRole", "Resource": "arn:aws:iam::*:role/$PREFIX-cfn-ss-exec" }] }
EOF
aws iam put-role-policy --role-name "$PREFIX-cfn-ss-admin" --policy-name assume-exec \
  --policy-document "file://$LAB_DIR/ss-admin-policy.json"

# 실행 역할: 대상 계정마다 하나. 관리 역할만 맡을 수 있게 신뢰 정책을 좁힘
cat > "$LAB_DIR/ss-exec-trust.json" <<EOF
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow", "Principal": { "AWS": "$SS_ADMIN_ARN" }, "Action": "sts:AssumeRole" }] }
EOF
sleep 10
aws iam create-role --role-name "$PREFIX-cfn-ss-exec" --assume-role-policy-document "file://$LAB_DIR/ss-exec-trust.json" \
  --tags "Key=LabId,Value=$LAB_ID" --query Role.Arn --output text
cat > "$LAB_DIR/ss-exec-policy.json" <<'EOF'
{ "Version": "2012-10-17", "Statement": [
  { "Effect": "Allow", "Action": ["cloudformation:*", "sns:*", "logs:*",
      "ssm:PutParameter", "ssm:DeleteParameter", "ssm:GetParameter", "ssm:GetParameters",
      "ssm:AddTagsToResource", "ssm:RemoveTagsFromResource", "ssm:ListTagsForResource"], "Resource": "*" } ] }
EOF
aws iam put-role-policy --role-name "$PREFIX-cfn-ss-exec" --policy-name baseline \
  --policy-document "file://$LAB_DIR/ss-exec-policy.json"
sleep 10
```

실무에서는 실행 역할을 대상 계정마다 미리 만들어야 하므로(닭과 달걀) 보통 service-managed 방식을 쓰거나, 실행 역할만 계정 생성 파이프라인(Control Tower·AFT 등)에서 넣습니다. 실행 역할에 `AdministratorAccess`를 주는 예제가 많지만 **템플릿이 만드는 리소스 유형만** 허용하는 것이 안전합니다.

### LAB 17-2. 템플릿과 StackSet 만들기

<!-- lab: paid tier=cloud -->
```bash
cat > "$LAB_DIR/baseline.yaml" <<'EOF'
AWSTemplateFormatVersion: "2010-09-09"
Description: efl baseline - alert topic, standard parameter, app log group
Parameters:
  Prefix:       { Type: String }
  Env:          { Type: String, Default: dev, AllowedValues: [dev, stg, prd] }
  LogRetention: { Type: Number, Default: 1 }
Resources:
  AlertTopic:
    Type: AWS::SNS::Topic
    Properties:
      TopicName: !Sub "${Prefix}-alerts"
      Tags: [{ Key: Env, Value: !Ref Env }]
  BaselineParam:
    Type: AWS::SSM::Parameter
    Properties:
      Name: !Sub "/${Prefix}/baseline/env"
      Type: String
      Value: !Sub "${Env}@${AWS::Region}"
  AppLogs:
    Type: AWS::Logs::LogGroup
    Properties:
      LogGroupName: !Sub "/efl/${Prefix}/app"
      RetentionInDays: !Ref LogRetention
Outputs:
  TopicArn: { Value: !Ref AlertTopic }
EOF
aws cloudformation validate-template --template-body "file://$LAB_DIR/baseline.yaml" --query 'Parameters[].ParameterKey' --output text

aws cloudformation create-stack-set --stack-set-name "$SS_NAME" --template-body "file://$LAB_DIR/baseline.yaml" \
  --parameters "ParameterKey=Prefix,ParameterValue=$PREFIX" "ParameterKey=Env,ParameterValue=dev" \
  --permission-model SELF_MANAGED --administration-role-arn "$SS_ADMIN_ARN" --execution-role-name "$PREFIX-cfn-ss-exec" \
  --tags "Key=LabId,Value=$LAB_ID" --query StackSetId --output text
```

### LAB 17-3. 두 리전에 스택 인스턴스 배포

<!-- lab: paid tier=cloud -->
```bash
ss_op_state() { aws cloudformation describe-stack-set-operation --stack-set-name "$SS_NAME" --operation-id "$1" \
  --query StackSetOperation.Status --output text; }
OP=$(aws cloudformation create-stack-instances --stack-set-name "$SS_NAME" --accounts "$ACCOUNT_ID" --regions $SS_REGIONS \
  --operation-preferences RegionConcurrencyType=PARALLEL,MaxConcurrentCount=2,FailureToleranceCount=0 \
  --query OperationId --output text)
wait_for "인스턴스 생성" SUCCEEDED ss_op_state "$OP"
aws cloudformation list-stack-instances --stack-set-name "$SS_NAME" \
  --query 'Summaries[].[Region,Status,StackInstanceStatus.DetailedStatus,DriftStatus]' --output table
for r in $SS_REGIONS; do aws ssm get-parameter --region "$r" --name "/$PREFIX/baseline/env" --query Parameter.Value --output text; done
```

### LAB 17-4. 템플릿 수정 반영과 리전별 덮어쓰기

<!-- lab: paid tier=cloud -->
```bash
# 1) 모든 인스턴스: 보존 기간 1 → 3일. 한 리전씩 순차(SEQUENTIAL)로
OP=$(aws cloudformation update-stack-set --stack-set-name "$SS_NAME" --use-previous-template \
  --parameters "ParameterKey=Prefix,UsePreviousValue=true" "ParameterKey=Env,UsePreviousValue=true" \
               "ParameterKey=LogRetention,ParameterValue=3" \
  --administration-role-arn "$SS_ADMIN_ARN" --execution-role-name "$PREFIX-cfn-ss-exec" \
  --operation-preferences RegionConcurrencyType=SEQUENTIAL,MaxConcurrentCount=1,FailureToleranceCount=0 \
  --query OperationId --output text)
wait_for "StackSet 수정" SUCCEEDED ss_op_state "$OP"

# 2) 서울 리전만 Env=stg 로 덮어쓰기
OP=$(aws cloudformation update-stack-instances --stack-set-name "$SS_NAME" --accounts "$ACCOUNT_ID" --regions ap-northeast-2 \
  --parameter-overrides "ParameterKey=Env,ParameterValue=stg" --query OperationId --output text)
wait_for "덮어쓰기" SUCCEEDED ss_op_state "$OP"
for r in $SS_REGIONS; do
  echo "$r: $(aws ssm get-parameter --region "$r" --name "/$PREFIX/baseline/env" --query Parameter.Value --output text)," \
       "보존 $(aws logs describe-log-groups --region "$r" --log-group-name-prefix "/efl/$PREFIX/app" --query 'logGroups[0].retentionInDays' --output text)일"
done
```

### LAB 17-5. 드리프트 찾기

<!-- lab: paid tier=cloud -->
```bash
# 누군가 서울 리전 파라미터를 콘솔에서 직접 고쳤다고 가정
aws ssm put-parameter --region ap-northeast-2 --name "/$PREFIX/baseline/env" --type String --value "hand-edited" --overwrite
OP=$(aws cloudformation detect-stack-set-drift --stack-set-name "$SS_NAME" --query OperationId --output text)
wait_for "드리프트 검사" SUCCEEDED ss_op_state "$OP"
aws cloudformation describe-stack-set --stack-set-name "$SS_NAME" \
  --query 'StackSet.StackSetDriftDetectionDetails.[DriftStatus,DriftedStackInstancesCount,InSyncStackInstancesCount]' --output text
SEOUL_STACK=$(aws cloudformation list-stack-instances --stack-set-name "$SS_NAME" \
  --query "Summaries[?Region=='ap-northeast-2'].StackId | [0]" --output text)
aws cloudformation describe-stack-resource-drifts --region ap-northeast-2 --stack-name "$SEOUL_STACK" \
  --stack-resource-drift-status-filters MODIFIED \
  --query 'StackResourceDrifts[].[LogicalResourceId,PropertyDifferences[0].PropertyPath,PropertyDifferences[0].ExpectedValue,PropertyDifferences[0].ActualValue]' --output table

# 되돌리기: 같은 값으로 인스턴스를 다시 배포하면 템플릿 값으로 덮어씀
OP=$(aws cloudformation update-stack-instances --stack-set-name "$SS_NAME" --accounts "$ACCOUNT_ID" --regions ap-northeast-2 \
  --parameter-overrides "ParameterKey=Env,ParameterValue=stg" --query OperationId --output text)
wait_for "재배포" SUCCEEDED ss_op_state "$OP"
```

CloudFormation이 "업데이트할 것이 없다"고 판단하면 드리프트가 남을 수 있습니다. 그럴 땐 파라미터를 바꿨다 되돌리거나, 리소스를 템플릿 값으로 직접 고칩니다. Config의 `cloudformation-stack-drift-detection-check` 규칙으로 정기 검사를 걸 수 있습니다.

### LAB 17-6. 변경 세트로 미리 보기 (일반 스택)

StackSet에는 변경 세트가 없어서, 같은 템플릿을 한 리전에 일반 스택으로 만들어 미리 보기를 연습합니다.

<!-- lab: paid tier=cloud -->
```bash
aws cloudformation deploy --stack-name "$PREFIX-preview" --template-file "$LAB_DIR/baseline.yaml" \
  --parameter-overrides "Prefix=$PREFIX-pv" Env=dev --tags "LabId=$LAB_ID"
sed -i 's/TopicName: !Sub "${Prefix}-alerts"/TopicName: !Sub "${Prefix}-alerts-v2"/' "$LAB_DIR/baseline.yaml"
aws cloudformation create-change-set --stack-name "$PREFIX-preview" --change-set-name rename-topic \
  --template-body "file://$LAB_DIR/baseline.yaml" --parameters "ParameterKey=Prefix,UsePreviousValue=true" \
  "ParameterKey=Env,UsePreviousValue=true" "ParameterKey=LogRetention,UsePreviousValue=true"
aws cloudformation wait change-set-create-complete --stack-name "$PREFIX-preview" --change-set-name rename-topic
aws cloudformation describe-change-set --stack-name "$PREFIX-preview" --change-set-name rename-topic \
  --query 'Changes[].ResourceChange.[Action,LogicalResourceId,Replacement]' --output table
aws cloudformation delete-change-set --stack-name "$PREFIX-preview" --change-set-name rename-topic
sed -i 's/-alerts-v2"/-alerts"/' "$LAB_DIR/baseline.yaml"
```

`Replacement=True`는 **지우고 새로 만든다**는 뜻입니다. SNS 토픽 이름을 바꾸면 ARN이 바뀌어 구독·알람 연결이 끊깁니다. RDS·DynamoDB에서 이 표시가 나오면 데이터가 사라질 수 있으니 반드시 멈추고 확인하세요(`DeletionPolicy: Retain`, 스택 정책으로 방어).

### LAB 17-7. service-managed 방식 (선택, 조직 관리 계정에서)

<!-- lab: paid tier=cloud -->
```bash
# OU_ID(ou-xxxx-xxxxxxxx)를 넣고 실행. 조직 관리 계정 또는 위임된 관리자 계정에서만 동작
if [ -n "${OU_ID:-}" ]; then
  aws cloudformation activate-organizations-access
  aws cloudformation create-stack-set --stack-set-name "$PREFIX-org-baseline" --template-body "file://$LAB_DIR/baseline.yaml" \
    --parameters "ParameterKey=Prefix,ParameterValue=$PREFIX" --permission-model SERVICE_MANAGED \
    --auto-deployment Enabled=true,RetainStacksOnAccountRemoval=false --capabilities CAPABILITY_NAMED_IAM
  aws cloudformation create-stack-instances --stack-set-name "$PREFIX-org-baseline" \
    --deployment-targets "OrganizationalUnitIds=$OU_ID" --regions $SS_REGIONS \
    --operation-preferences RegionConcurrencyType=PARALLEL,MaxConcurrentPercentage=25,FailureTolerancePercentage=10
fi
```

service-managed에서는 역할을 만들 필요가 없고(Organizations가 서비스 연결 역할 생성), OU에 새 계정이 들어오면 자동으로 배포됩니다. 대신 **관리 계정에는 배포되지 않으며**, 조직 밖 계정은 대상으로 못 합니다.

## 6. GCP·Azure에서 같은 일

| 할 일 | GCP | Azure |
| --- | --- | --- |
| 선언적 배포 단위 | **Infrastructure Manager**(관리형 Terraform), Config Connector | ARM/Bicep 배포, **Deployment Stacks** |
| 여러 프로젝트·구독에 같은 구성 | Terraform 모듈 + 폴더별 반복, 조직 정책 | 관리 그룹 범위 Deployment Stack, Azure Policy `deployIfNotExists` |
| 새 프로젝트·구독에 자동 적용 | Project Factory(Terraform), 조직 정책 상속 | Policy 할당(관리 그룹) + 수정 작업, Landing Zone |
| 드리프트 | `terraform plan` 차이 | `what-if`, Deployment Stack의 관리 리소스 비교 |
| 미리 보기 | Infra Manager **preview** | `az deployment ... what-if` |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: Infrastructure Manager (로컬 Terraform 폴더를 배포)
gcloud infra-manager deployments apply projects/PROJECT_ID/locations/asia-northeast3/deployments/baseline \
  --service-account projects/PROJECT_ID/serviceAccounts/infra-manager@PROJECT_ID.iam.gserviceaccount.com \
  --local-source ./baseline-tf --input-values env=dev
gcloud infra-manager previews create baseline-preview --location asia-northeast3 \
  --service-account projects/PROJECT_ID/serviceAccounts/infra-manager@PROJECT_ID.iam.gserviceaccount.com \
  --local-source ./baseline-tf
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: 구독 범위 Deployment Stack (스택에서 빠진 리소스는 삭제, 수동 변경 차단 옵션)
az stack sub create --name baseline --location koreacentral --template-file baseline.bicep \
  --parameters env=dev --action-on-unmanage deleteAll --deny-settings-mode denyDelete
az deployment sub what-if --location koreacentral --template-file baseline.bicep --parameters env=dev
```

Azure Deployment Stack의 `--deny-settings-mode`는 스택이 만든 리소스를 **포털에서 못 고치게** 막을 수 있어 드리프트를 사전에 차단합니다. AWS에서 같은 효과를 내려면 SCP나 권한 경계로 수동 변경을 막아야 합니다.

## 7. 정리

<!-- lab: paid tier=cloud -->
```bash
OP=$(aws cloudformation delete-stack-instances --stack-set-name "$SS_NAME" --accounts "$ACCOUNT_ID" --regions $SS_REGIONS \
  --no-retain-stacks --query OperationId --output text)
wait_for "인스턴스 삭제" SUCCEEDED ss_op_state "$OP"
aws cloudformation delete-stack-set --stack-set-name "$SS_NAME"
aws cloudformation delete-stack --stack-name "$PREFIX-preview"
```

역할은 `cleanup-services.sh`가 지웁니다. `--retain-stacks`를 주면 StackSet에서만 떼어 내고 리소스는 남깁니다(다른 StackSet으로 옮길 때).

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 인스턴스 남은 StackSet은 삭제 불가 | 인스턴스 먼저 삭제(또는 retain) |
| 동시 작업 1개 | 같은 StackSet에 작업이 돌고 있으면 다음 작업은 `OperationInProgressException` (managed execution을 켜면 큐에 쌓임) |
| 이름 충돌 | 전역·계정 고유 이름(S3 버킷, IAM 역할)은 `${AWS::Region}`·`${AWS::AccountId}`를 넣어야 리전 간 충돌 없음 |
| 관리 계정 제외 | service-managed는 조직 관리 계정에 배포 안 됨 |
| 실패 허용치 0 | 한 리전 실패로 전체가 멈춤. 대규모 배포는 백분율로 지정하고 카나리 리전 먼저 |
| 드리프트 미지원 리소스 | 일부 리소스·속성은 드리프트 검사 대상이 아님 |
| 교체(Replacement) | 이름·키 속성을 바꾸면 리소스 재생성 → 변경 세트로 확인 |

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 인스턴스 `INOPERABLE`·`OUTDATED` | `list-stack-instances`의 `StatusReason`, 대상 리전 스택 이벤트(`describe-stack-events`) |
| `Account ... should have 'AWSCloudFormationStackSetExecutionRole'` | 실행 역할 이름·신뢰 정책(관리 역할 ARN), `--execution-role-name` 지정 여부 |
| `AccessDenied` (대상 리전) | 실행 역할 정책에 템플릿 리소스 권한, SCP의 리전 제한(08의 DenyOtherRegions) |
| 작업이 `STOPPED` | 실패 허용치 초과 → 원인 수정 후 같은 작업 재시도 |

## 10. 확인 문제

1. 08의 SCP(허용 리전 제한)가 걸린 OU에 StackSet을 배포하면 어떤 리전 인스턴스가 실패하나요? 어떻게 설계해야 하나요?
2. 새 계정에 기본 구성이 자동으로 깔리게 하려면 self-managed와 service-managed 중 무엇이 맞고, 그 이유는?
3. 변경 세트에서 `Replacement=Conditional`은 무슨 뜻이고 언제 위험한가요?
