# AWS 01. IAM — 역할 위임(AssumeRole)과 거부 원인 찾기

[← AWS 00](00-account-guardrails.md) · [AWS 코스](../README.md) · [공통 강의 01](../../shared/lessons/01-iam.md) · [다음: AWS 02 네트워크 →](02-network.md)

같은 계정으로 VPC 목록은 볼 수 있는데 새 VPC를 만들면 요청이 거절됩니다. AWS에서 **역할**을 맡으면 그 역할에 허용된 작업만 할 수 있기 때문입니다. 읽기 전용 역할로 두 요청을 보내고 정책 시뮬레이터와 CloudTrail에서 거절 이유를 찾습니다.

## 1. AWS에서의 이름

| 공통 개념 | AWS |
| --- | --- |
| 프로그램용 신원 | IAM Role (+ trust policy: 누가 이 역할을 빌릴 수 있나) |
| 권한 묶음 | IAM Policy (AWS 관리형 / 고객 관리형 / 인라인) |
| 임시 토큰 | STS `AssumeRole` → AccessKeyId·SecretAccessKey·SessionToken (기본 1시간) |
| 조직 상한선 | SCP (Organizations) |
| 감사 | CloudTrail 이벤트 기록 (관리 이벤트 90일 무료) |

**그림 1-1. 논리 구조: 역할을 맡고 권한이 평가되는 순서**

```mermaid
flowchart LR
    ME["나 (SSO 사용자/역할)"] -- "sts:AssumeRole" --> TR{"trust policy:<br/>이 계정의 principal 허용?"}
    TR -- "예" --> TOK["임시 자격 증명 1시간"]
    TOK --> RO["efl-readonly 역할<br/>+ ReadOnlyAccess 정책"]
    RO -- "ec2:Describe*" --> OK["허용"]
    RO -- "ec2:CreateVpc" --> NO["AccessDenied → CloudTrail에 errorCode 기록"]
```

**그림 1-2. 물리 구조: 자격 증명과 기록이 놓이는 곳**

```mermaid
flowchart TB
    subgraph PC["작업 PC"]
        CLI["aws CLI"]
        PROF[("~/.aws/config<br/>profile efl-readonly (role_arn)")]
        CACHE[("~/.aws/cli/cache<br/>임시 자격 증명 1시간")]
    end
    subgraph AWS["AWS"]
        STS["STS us-east-1"]
        IAM[("IAM (전역)<br/>역할 · 신뢰 정책 · 권한 정책")]
        EC2["EC2 API us-east-1<br/>권한 평가"]
        CT[("CloudTrail 이벤트 기록<br/>errorCode AccessDenied")]
    end
    CLI -->|"읽기"| PROF
    CLI -->|"AssumeRole"| STS
    STS -->|"신뢰 정책 확인"| IAM
    CLI -->|"저장"| CACHE
    CLI -->|"Describe · Create 호출"| EC2
    EC2 -->|"정책 조회"| IAM
    EC2 -.->|"호출 기록"| CT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CLI,STS,EC2 proc
    class PROF,CACHE,IAM,CT store
```

## 2. 실습 비용

| 리소스 | 요금 | 공식 요금 |
| --- | --- | --- |
| IAM·STS·정책 시뮬레이터 | 무료 | [IAM 요금 안내](https://aws.amazon.com/iam/faqs/) |
| CloudTrail 이벤트 기록 조회 | 무료 (관리 이벤트 90일) | [CloudTrail 요금](https://aws.amazon.com/cloudtrail/pricing/) |

## 3. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　호출 주체와 정책 범위 → 허용된 작업과 거절된 작업

1. **Skydive에 요청** “이 실습에서 ‘호출 주체와 정책 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 1-1. 읽기 전용 역할 만들기’입니다.
3. **결과 확인** **허용된 작업과 거절된 작업**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** UnauthorizedOperation과 AccessDenied ... explicit deny in a service control policy는 누가 고쳐야 하나요?

실행기 계획 · 기본 제외 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: paid tier=cloud -->
```bash
source managed-cloud/aws/labs/env.sh
ROLE="$PREFIX-readonly"
ME_ARN=$(aws sts get-caller-identity --query Arn --output text)
```

### LAB 1-1. 읽기 전용 역할 만들기

trust policy는 "이 계정 안에서 `sts:AssumeRole` 권한이 있는 principal은 빌릴 수 있다"는 뜻입니다.

<!-- lab: paid tier=cloud -->
```bash
cat > /tmp/trust.json <<EOF
{"Version":"2012-10-17","Statement":[{"Effect":"Allow",
  "Principal":{"AWS":"arn:aws:iam::$ACCOUNT_ID:root"},
  "Action":"sts:AssumeRole"}]}
EOF
aws iam create-role --role-name "$ROLE" \
  --assume-role-policy-document file:///tmp/trust.json \
  --max-session-duration 3600 \
  --tags "Key=$TAG_KEY,Value=$TAG_VALUE" "Key=LabId,Value=$LAB_ID"
aws iam attach-role-policy --role-name "$ROLE" \
  --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws iam list-attached-role-policies --role-name "$ROLE"
```

### LAB 1-2. 역할 빌리기 — 조회는 성공, 생성은 거부

<!-- lab: paid tier=cloud -->
```bash
sleep 10                                   # IAM 전역 복제 대기
CREDS=$(aws sts assume-role --role-arn "arn:aws:iam::$ACCOUNT_ID:role/$ROLE" \
  --role-session-name efl-test --query Credentials --output json)

as_ro() {   # as_ro <aws 명령...> : 읽기 전용 역할로 실행
  AWS_ACCESS_KEY_ID=$(echo "$CREDS" | jq -r .AccessKeyId) \
  AWS_SECRET_ACCESS_KEY=$(echo "$CREDS" | jq -r .SecretAccessKey) \
  AWS_SESSION_TOKEN=$(echo "$CREDS" | jq -r .SessionToken) \
  aws "$@"
}
as_ro sts get-caller-identity --query Arn --output text   # ...:assumed-role/efl...-readonly/efl-test
as_ro ec2 describe-vpcs --query 'Vpcs[].VpcId' --output text   # 성공
as_ro ec2 create-vpc --cidr-block 10.99.0.0/16 2>&1 | tail -1  # UnauthorizedOperation
```

예상 오류: `An error occurred (UnauthorizedOperation) when calling the CreateVpc operation: You are not authorized to perform this operation. User: arn:aws:sts::...:assumed-role/... is not authorized to perform: ec2:CreateVpc ... because no identity-based policy allows the ec2:CreateVpc action.` 마지막 문장이 **원인 종류**(허용 정책 없음)를 알려 줍니다.

### LAB 1-3. 정책 시뮬레이터로 미리 확인

<!-- lab: paid tier=cloud -->
```bash
aws iam simulate-principal-policy \
  --policy-source-arn "arn:aws:iam::$ACCOUNT_ID:role/$ROLE" \
  --action-names ec2:DescribeVpcs ec2:CreateVpc s3:GetObject s3:PutObject \
  --query 'EvaluationResults[].[EvalActionName,EvalDecision]' --output table
```

`allowed`/`implicitDeny`/`explicitDeny` 세 가지가 나옵니다. SCP가 막는 경우는 시뮬레이터 결과의 `OrganizationsDecisionDetail`에 표시됩니다.

### LAB 1-4. CloudTrail에서 거부 기록 찾기

<!-- lab: paid tier=cloud -->
```bash
sleep 120                                  # CloudTrail 반영 지연 (최대 15분)
aws cloudtrail lookup-events \
  --lookup-attributes AttributeKey=EventName,AttributeValue=CreateVpc \
  --max-results 5 \
  --query 'Events[].CloudTrailEvent' --output text \
  | jq -r 'select(.errorCode != null) | [.eventTime, .userIdentity.arn, .errorCode] | @tsv'
```

`userIdentity.arn`에 세션 이름(`efl-test`)이 보입니다. **역할 세션 이름을 사람·작업별로 다르게 주면** 감사 로그에서 누가 했는지 구분됩니다.

### LAB 1-5. 장기 키 점검

<!-- lab: paid tier=cloud -->
```bash
aws iam generate-credential-report >/dev/null; sleep 5
aws iam get-credential-report --query Content --output text | base64 -d \
  | cut -d, -f1,4,9,10,11 | column -t -s,      # 사용자, 비밀번호 사용, 키1 활성·교체·마지막 사용
```

90일 넘게 교체하지 않은 액세스 키가 보이면 SSO로 바꾸고 키를 비활성화합니다.

## 4. 정리

<!-- lab: paid tier=cloud -->
```bash
aws iam detach-role-policy --role-name "$ROLE" --policy-arn arn:aws:iam::aws:policy/ReadOnlyAccess
aws iam delete-role --role-name "$ROLE"
unset CREDS
```

## 5. 제약·함정

| 함정 | 설명 |
| --- | --- |
| trust의 `:root` | "루트 사용자만"이 아니라 "이 계정 전체(권한 있는 principal)"라는 뜻 |
| 세션 정책 | `assume-role --policy`로 더 좁힐 수는 있어도 넓힐 수는 없음 |
| 역할 체이닝 | 역할에서 다시 역할을 빌리면 세션 최대 1시간 |
| EKS 접근 | IAM 권한이 있어도 클러스터 access entry가 없으면 `kubectl` 401 (03 강의) |

## 6. 문제 해결

| 증상 | 조치 |
| --- | --- |
| `AssumeRole ... is not authorized to perform: sts:AssumeRole` | 내 신원에 `sts:AssumeRole` 권한이 없거나 trust policy 불일치 |
| 방금 만든 역할로 `AccessDenied` | 10초 정도 후 재시도 (IAM 전역 복제) |
| CloudTrail에 안 보임 | 리전 확인 (`lookup-events`는 현재 리전), 15분 대기 |

## 7. 확인 문제

1. `UnauthorizedOperation`과 `AccessDenied ... explicit deny in a service control policy`는 누가 고쳐야 하나요?
2. 액세스 키를 파드에 넣는 대신 무엇을 쓰나요? (03 강의의 Pod Identity)
