# AWS 08. 멀티 계정 IAM — Organizations·SCP·교차 계정 역할·EKS 액세스 항목

[← AWS 07](07-incident-drills.md) · [AWS 코스](../README.md) · [대응표: 보안·거버넌스](../../shared/service-map/06-security-governance.md#iam) · [다음: AWS 09 Transit Gateway →](09-transit-gateway.md)

다른 계정의 역할을 맡을 수 있어도 원하는 작업이 거절될 수 있습니다. **신뢰 정책**은 누가 역할을 맡는지, **권한 정책**은 맡은 뒤 무엇을 할 수 있는지 정합니다. 계정 하나로 위임 과정을 실습하고, 조직 관리 계정이 있으면 OU에 SCP를 적용해 권한이 어떻게 제한되는지도 확인합니다.

## 1. 쉬운 말 표

| 용어 | 쉬운 말 |
| --- | --- |
| Organizations | 여러 AWS 계정을 하나의 조직으로 관리하고 요금을 통합해 결제하는 서비스입니다. |
| OU | 조직 안에서 계정을 묶는 단위입니다. 적용한 정책은 하위 OU와 계정에 상속됩니다. |
| SCP | 조직이 멤버 계정의 권한 범위를 제한하는 정책입니다. 작업 권한 자체는 별도로 부여해야 합니다. |
| 신뢰 정책 | 역할 문에 붙은 출입 명단. 다른 계정 번호를 적으면 교차 계정 위임 |
| `sts:AssumeRole` | 역할을 맡아 임시 자격 증명(기본 1시간)을 받는 호출 |
| 외부 ID(ExternalId) | 역할을 맡을 때 함께 내야 하는 암호 같은 값. 제3자 위임에서 혼동된 대리인 문제 방지 |
| 권한 경계 | 역할이 가질 수 있는 최대 권한. 정책을 넓게 붙여도 경계 밖은 안 됨 |
| 액세스 항목 | EKS 클러스터에서 특정 IAM 역할에 허용할 작업과 네임스페이스를 지정하는 데 쓰는 항목입니다. |

## 2. 구조

**그림 8-1. 논리 구조: 조직·계정·역할의 신뢰 관계**

```mermaid
flowchart TB
    subgraph Org["조직 (관리 계정)"]
        SCP["SCP: 허용 리전 외 금지, CloudTrail 끄기 금지"]
        OU1["OU: 운영"] & OU2["OU: 개발"]
    end
    subgraph Tools["공유(도구) 계정"]
        CI["CI·운영자 (SSO 사용자, OIDC)"]
    end
    subgraph Work["워크로드 계정"]
        R["역할 deployer<br/>신뢰: 공유 계정 + 외부 ID<br/>권한: 배포에 필요한 것만<br/>경계: 최대 권한"]
        EKS["EKS 액세스 항목<br/>deployer → 네임스페이스 Edit"]
    end
    SCP -.상한선.-> OU1 & OU2
    OU1 --> Work
    CI -- "sts:AssumeRole + ExternalId" --> R
    R --> EKS
```

**그림 8-2. 물리 구조: 자격 증명이 오가는 엔드포인트**

```mermaid
flowchart TB
    subgraph RUNNER["CI 러너 또는 운영자 PC"]
        JOB["aws CLI · kubectl"]
        CRED[("임시 자격 증명<br/>환경 변수·캐시, 1시간")]
    end
    subgraph AWS["AWS (리전 us-east-1)"]
        STS["STS 리전 엔드포인트<br/>sts.us-east-1.amazonaws.com"]
        IAM["IAM (전역)<br/>역할·신뢰 정책 저장"]
        subgraph WORKACC["워크로드 계정"]
            EKSAPI["EKS API 서버 엔드포인트"]
        end
    end
    JOB -->|"AssumeRole + ExternalId"| STS
    STS -->|"신뢰 정책·SCP 확인"| IAM
    STS -->|"자격 증명 반환"| CRED
    JOB -->|"서명된 요청 (토큰)"| EKSAPI
    EKSAPI -.->|"액세스 항목 확인"| IAM
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class JOB,EKSAPI proc
    class CRED store
    class STS,IAM ctrl
```

## 3. 동작 흐름: 다른 계정의 역할을 맡을 때

**그림 8-3. 동작 흐름: 다른 계정의 역할을 맡을 때**

```mermaid
sequenceDiagram
    autonumber
    participant U as 공유 계정 사용자
    participant STS as STS
    participant R as 워크로드 계정 역할
    participant API as AWS API
    U->>STS: AssumeRole(RoleArn, ExternalId)
    STS->>STS: 1) 사용자 쪽 정책에 sts:AssumeRole 허용?<br/>2) 역할 신뢰 정책이 이 주체·외부 ID 허용?<br/>3) 양쪽 계정 SCP가 막지 않나?
    STS-->>U: 임시 자격 증명(AccessKey·Secret·SessionToken, 만료 시각)
    U->>API: ec2:DescribeInstances (임시 자격 증명)
    API->>API: 명시적 거부 → SCP → 권한 경계 → 세션 정책 → 역할 권한 정책 순으로 평가
    API-->>U: 허용 또는 AccessDenied
```

## 4. 실습 비용

| 리소스 | 요금 | 공식 요금 |
| --- | --- | --- |
| IAM 역할·정책, STS, Organizations·SCP, IAM Access Analyzer 정책 검사 | **무료** | [IAM](https://aws.amazon.com/iam/pricing/) |
| EKS 액세스 항목(8-5) | 무료(클러스터 시간 요금은 [AWS 03](03-eks.md)) | [EKS 요금](https://aws.amazon.com/eks/pricing/) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　계정 간 역할 신뢰와 호출 권한 → 최종 호출자의 계정과 역할

1. **Skydive에 요청** “이 실습에서 ‘계정 간 역할 신뢰와 호출 권한’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 8-1. 조직 안에서 내 위치 확인’입니다.
3. **결과 확인** **최종 호출자의 계정과 역할**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 워크로드 계정의 역할을 공유 계정 CI가 맡게 하려면 양쪽 계정에 각각 무엇을 설정해야 하나요?

실행기 계획 · 기본 제외 10 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
ME_ARN=$(aws sts get-caller-identity --query Arn --output text); echo "$ME_ARN"
```

### LAB 8-1. 조직 안에서 내 위치 확인

<!-- lab: paid tier=cloud -->
```bash
# 조직에 속해 있으면 관리 계정 번호와 기능 세트가 보임. 아니면 AWSOrganizationsNotInUseException
aws organizations describe-organization --query 'Organization.[Id,MasterAccountId,FeatureSet]' --output text
# 관리 계정이거나 위임 관리자일 때만 성공
aws organizations list-accounts --query 'Accounts[].[Id,Name,Status]' --output table
```

| 결과 | 의미 | 다음 |
| --- | --- | --- |
| `MasterAccountId`가 내 계정 | 관리 계정 | 8-2 진행 가능 |
| 다른 계정 번호 | 멤버 계정 | 8-2는 읽기만, 8-3부터 |
| `NotInUse` | 조직 없음(개인 계정) | 8-3부터. 원하면 `aws organizations create-organization --feature-set ALL`로 조직 생성(무료) |

### LAB 8-2. OU와 SCP (관리 계정일 때만)

SCP는 **비어 있는 OU**에 붙여 연습합니다. 계정이 들어 있는 OU에 붙이면 그 계정에 바로 적용됩니다.

<!-- lab: paid tier=cloud -->
```bash
ROOT_ID=$(aws organizations list-roots --query 'Roots[0].Id' --output text)
aws organizations enable-policy-type --root-id "$ROOT_ID" --policy-type SERVICE_CONTROL_POLICY  # 이미 켜져 있으면 오류, 무시

OU_ID=$(aws organizations create-organizational-unit --parent-id "$ROOT_ID" --name "$PREFIX-sandbox" \
  --query OrganizationalUnit.Id --output text)
lab_save OU_ID "$OU_ID"

cat > "$LAB_DIR/scp.json" <<'EOF'
{
  "Version": "2012-10-17",
  "Statement": [
    { "Sid": "DenyOtherRegions", "Effect": "Deny",
      "NotAction": ["iam:*", "organizations:*", "sts:*", "support:*", "budgets:*", "cloudfront:*", "route53:*", "waf:*"],
      "Resource": "*",
      "Condition": { "StringNotEquals": { "aws:RequestedRegion": ["us-east-1", "ap-northeast-2"] } } },
    { "Sid": "ProtectAudit", "Effect": "Deny",
      "Action": ["cloudtrail:StopLogging", "cloudtrail:DeleteTrail", "guardduty:DeleteDetector"],
      "Resource": "*" }
  ]
}
EOF
SCP_ID=$(aws organizations create-policy --name "$PREFIX-guardrails" --type SERVICE_CONTROL_POLICY \
  --description "efl lab guardrails" --content "file://$LAB_DIR/scp.json" --query Policy.PolicySummary.Id --output text)
lab_save SCP_ID "$SCP_ID"
aws organizations attach-policy --policy-id "$SCP_ID" --target-id "$OU_ID"
aws organizations list-policies-for-target --target-id "$OU_ID" --filter SERVICE_CONTROL_POLICY --query 'Policies[].Name'
```

전역 서비스(IAM·CloudFront·Route 53 등)는 요청 리전이 us-east-1로 찍히거나 리전이 없어서, 리전 제한 SCP에서 `NotAction`으로 빼 둡니다. 운영에서는 이 SCP를 Terraform `aws_organizations_policy`로 관리하고 PR 리뷰로 바꿉니다([Terraform 코스](../../../provisioning/terraform/README.md)).

### LAB 8-3. 교차 계정 역할 (한 계정으로 같은 구조 재현)

신뢰 정책의 `Principal`에 **다른 계정 번호**를 쓰면 교차 계정 위임이고, 여기서는 내 계정 번호를 써서 같은 흐름을 봅니다.

<!-- lab: paid tier=cloud -->
```bash
EXT_ID="efl-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')"; lab_save EXT_ID "$EXT_ID"

cat > "$LAB_DIR/trust.json" <<EOF
{ "Version": "2012-10-17",
  "Statement": [{ "Effect": "Allow",
    "Principal": { "AWS": "arn:aws:iam::$ACCOUNT_ID:root" },
    "Action": "sts:AssumeRole",
    "Condition": { "StringEquals": { "sts:ExternalId": "$EXT_ID" } } }] }
EOF
# 권한 경계: 이 역할이 가질 수 있는 최대치 = EC2·ELB·EKS 읽기 + 태그 붙은 리소스 변경
cat > "$LAB_DIR/boundary.json" <<'EOF'
{ "Version": "2012-10-17",
  "Statement": [
    { "Effect": "Allow", "Action": ["ec2:Describe*", "elasticloadbalancing:Describe*", "eks:Describe*", "eks:List*"], "Resource": "*" },
    { "Effect": "Allow", "Action": ["ec2:CreateTags", "ec2:AuthorizeSecurityGroupIngress", "ec2:RevokeSecurityGroupIngress"],
      "Resource": "*", "Condition": { "StringEquals": { "aws:ResourceTag/Project": "efl-managed-cloud" } } } ] }
EOF
BOUNDARY_ARN=$(aws iam create-policy --policy-name "$PREFIX-boundary" --policy-document "file://$LAB_DIR/boundary.json" \
  --query Policy.Arn --output text); lab_save BOUNDARY_ARN "$BOUNDARY_ARN"

DEPLOYER_ARN=$(aws iam create-role --role-name "$PREFIX-deployer" \
  --assume-role-policy-document "file://$LAB_DIR/trust.json" \
  --permissions-boundary "$BOUNDARY_ARN" --max-session-duration 3600 \
  --tags "Key=$TAG_KEY,Value=$TAG_VALUE" "Key=LabId,Value=$LAB_ID" --query Role.Arn --output text)
lab_save DEPLOYER_ARN "$DEPLOYER_ARN"

# 권한 정책은 일부러 넓게(ReadOnlyAccess) 붙임 → 경계가 실제 상한임을 확인
aws iam attach-role-policy --role-name "$PREFIX-deployer" --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
sleep 10   # IAM 전파
```

역할을 맡아 봅니다. 외부 ID 없이 맡으면 거부됩니다.

<!-- lab: paid tier=cloud -->
```bash
aws sts assume-role --role-arn "$DEPLOYER_ARN" --role-session-name no-extid 2>&1 | tail -1    # AccessDenied

CREDS=$(aws sts assume-role --role-arn "$DEPLOYER_ARN" --role-session-name efl-lab --external-id "$EXT_ID" \
  --query 'Credentials.[AccessKeyId,SecretAccessKey,SessionToken]' --output text)
as_deployer() {  # as_deployer aws ... : 맡은 역할로 명령 하나 실행
  AWS_ACCESS_KEY_ID=$(echo "$CREDS" | cut -f1) AWS_SECRET_ACCESS_KEY=$(echo "$CREDS" | cut -f2) \
  AWS_SESSION_TOKEN=$(echo "$CREDS" | cut -f3) "$@"
}
as_deployer aws sts get-caller-identity --query Arn --output text         # assumed-role/...-deployer/세션이름
as_deployer aws ec2 describe-vpcs --query 'length(Vpcs)'                   # 경계 안 → 성공
as_deployer aws s3 ls 2>&1 | tail -1                                       # ReadOnlyAccess엔 있지만 경계 밖 → AccessDenied
```

`s3 ls`가 거부되는 이유: 권한 정책(ReadOnlyAccess)은 S3 읽기를 허용하지만 **권한 경계에 S3가 없어서** 교집합이 비었습니다.

### LAB 8-4. 바꾸기 전에 정책 검사하기

<!-- lab: paid tier=cloud -->
```bash
# 1) 정책 문법·보안 경고 (Access Analyzer, 무료)
aws accessanalyzer validate-policy --policy-type IDENTITY_POLICY --policy-document "file://$LAB_DIR/boundary.json" \
  --query 'findings[].[findingType,issueCode]' --output table
aws accessanalyzer validate-policy --policy-type SERVICE_CONTROL_POLICY --policy-document "file://$LAB_DIR/scp.json" \
  --query 'findings[].[findingType,issueCode]' --output table

# 2) 시뮬레이션: 이 역할이 이 작업을 할 수 있나 (경계까지 반영)
aws iam simulate-principal-policy --policy-source-arn "$DEPLOYER_ARN" \
  --action-names ec2:DescribeInstances s3:ListAllMyBuckets ec2:TerminateInstances \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output table
```

시뮬레이터는 SCP를 반영하지 않습니다(조직 정책은 실제 호출이나 [AWS 13](13-cloudtrail-investigation.md)의 CloudTrail `errorCode`로 확인).

### LAB 8-5. EKS 액세스 항목

[AWS 03](03-eks.md)의 클러스터가 켜져 있을 때만 합니다. deployer 역할에 `default` 네임스페이스 읽기만 줍니다.

<!-- lab: paid tier=cloud -->
```bash
aws eks describe-cluster --name "$CLUSTER" --query 'cluster.accessConfig.authenticationMode' --output text  # API_AND_CONFIG_MAP 또는 API
aws eks create-access-entry --cluster-name "$CLUSTER" --principal-arn "$DEPLOYER_ARN" --type STANDARD
aws eks associate-access-policy --cluster-name "$CLUSTER" --principal-arn "$DEPLOYER_ARN" \
  --policy-arn arn:aws:eks::aws:cluster-access-policy/AmazonEKSViewPolicy \
  --access-scope type=namespace,namespaces=default
aws eks list-associated-access-policies --cluster-name "$CLUSTER" --principal-arn "$DEPLOYER_ARN" \
  --query 'associatedAccessPolicies[].[policyArn,accessScope.type]' --output text

# deployer로 kubeconfig를 만들고 권한 확인 (경계에 eks:Describe* 가 있어야 토큰 발급 가능)
as_deployer aws eks update-kubeconfig --name "$CLUSTER" --alias "$PREFIX-deployer" --kubeconfig "$LAB_DIR/kube-deployer"
KUBECONFIG="$LAB_DIR/kube-deployer" kubectl auth can-i list pods -n default      # yes
KUBECONFIG="$LAB_DIR/kube-deployer" kubectl auth can-i delete pods -n default    # no
KUBECONFIG="$LAB_DIR/kube-deployer" kubectl auth can-i list pods -n kube-system  # no
```

`kubectl` 토큰은 deployer 자격 증명이 만료되면(1시간) 함께 실패합니다. 다시 `assume-role` 하세요.

## 6. GCP·Azure에서 같은 일

| 하는 일 | GCP | Azure |
| --- | --- | --- |
| 상한선 | 조직 정책(리소스 위치 제한) | Azure Policy "허용 위치" 할당 |
| 위임 | 서비스 계정 가장(impersonation) | 관리 ID·역할 할당 범위 |
| 클러스터 권한 | IAM + RBAC | Azure RBAC for Kubernetes |

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# GCP: 서비스 계정을 만들고 내가 그 계정으로 가장할 수 있게 허용 → 키 파일 없이 위임
GCP_PROJECT=$(gcloud config get-value project)
gcloud iam service-accounts create efl-deployer --display-name "efl deployer"
SA="efl-deployer@$GCP_PROJECT.iam.gserviceaccount.com"
gcloud iam service-accounts add-iam-policy-binding "$SA" \
  --member "user:$(gcloud config get-value account)" --role roles/iam.serviceAccountTokenCreator
gcloud projects add-iam-policy-binding "$GCP_PROJECT" --member "serviceAccount:$SA" --role roles/compute.viewer
gcloud compute networks list --impersonate-service-account "$SA"
# 조직이 있을 때: 리소스 위치를 서울·미국으로 제한하는 조직 정책(프로젝트 범위에 적용)
cat > "$LAB_DIR/gcp-location.yaml" <<EOF
name: projects/$GCP_PROJECT/policies/gcp.resourceLocations
spec:
  rules:
  - values:
      allowedValues: ["in:asia-northeast3-locations", "in:us-locations"]
EOF
gcloud org-policies set-policy "$LAB_DIR/gcp-location.yaml"
```

<!-- lab: skip reason="GCP·Azure 대응 예시(이 코스 계정으로는 실행하지 않음)" -->
```bash
# Azure: 관리 그룹 + "허용 위치" 기본 제공 정책 + 범위가 좁은 역할 할당
az account management-group create --name efl-sandbox
az policy assignment create --name efl-allowed-locations \
  --policy e56962a6-4747-49cd-b67b-bf8b01975c4c \
  --scope /providers/Microsoft.Management/managementGroups/efl-sandbox \
  --params '{"listOfAllowedLocations":{"value":["koreacentral","eastus"]}}'
az role assignment create --assignee "$(az ad signed-in-user show --query id -o tsv)" \
  --role Reader --scope "/subscriptions/$(az account show --query id -o tsv)/resourceGroups/efl-lab"
```

## 7. 정리

<!-- lab: paid tier=cloud -->
```bash
aws eks delete-access-entry --cluster-name "$CLUSTER" --principal-arn "$DEPLOYER_ARN" 2>/dev/null
aws iam detach-role-policy --role-name "$PREFIX-deployer" --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws iam delete-role --role-name "$PREFIX-deployer"
aws iam delete-policy --policy-arn "$BOUNDARY_ARN"
# 8-2를 했다면
aws organizations detach-policy --policy-id "$SCP_ID" --target-id "$OU_ID"
aws organizations delete-policy --policy-id "$SCP_ID"
aws organizations delete-organizational-unit --organizational-unit-id "$OU_ID"
```

GCP는 `gcloud iam service-accounts delete "$SA"`, Azure는 `az policy assignment delete --name efl-allowed-locations --scope ...` 후 `az account management-group delete --name efl-sandbox`.

## 8. 제약·함정

| 함정 | 설명 |
| --- | --- |
| SCP는 관리 계정에 안 걸림 | 관리 계정에서 테스트하면 "SCP가 안 먹는다"고 착각 |
| SCP에 Allow만 쓰면 아무 효과 없음 | 기본 `FullAWSAccess`가 붙어 있으면 Deny 문으로 막아야 함 |
| 역할 체이닝 세션 최대 1시간 | 역할로 다른 역할을 맡으면 `--duration-seconds`를 늘려도 1시간 |
| 신뢰 정책에 `root` | "그 계정 전체"가 아니라 "그 계정이 IAM으로 허용한 주체"라는 뜻. 상대 계정에서도 `sts:AssumeRole` 허용이 필요 |
| 액세스 항목과 `aws-auth` | 인증 모드를 `API`로 바꾸면 ConfigMap 매핑은 무시되고 되돌릴 수 없음 |
| 시뮬레이터 | SCP·리소스 정책 일부를 반영하지 않음 |

## 9. 문제 해결

| 증상 | 확인 |
| --- | --- |
| `AssumeRole` AccessDenied | 신뢰 정책 주체·외부 ID, 호출자 쪽 `sts:AssumeRole` 허용, SCP |
| 역할은 맡았는데 작업 거부 | `simulate-principal-policy`, 권한 경계, SCP, 리소스 정책(S3·KMS) |
| `kubectl` "Unauthorized" | 액세스 항목 존재·정책 연결, kubeconfig의 `--role-arn`, 자격 증명 만료 |
| 조직 API `AccessDenied` | 멤버 계정에서 호출(관리 계정·위임 관리자만 가능) |

## 10. 확인 문제

1. ReadOnlyAccess를 붙였는데 S3 목록이 거부된 이유를 정책 평가 순서로 설명하세요.
2. 워크로드 계정의 역할을 공유 계정 CI가 맡게 하려면 **양쪽 계정에** 각각 무엇을 설정해야 하나요?
3. SCP로 리전을 막을 때 IAM·CloudFront를 예외로 두지 않으면 어떤 일이 생기나요?
