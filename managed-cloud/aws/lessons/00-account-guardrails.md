# AWS 00. 계정 확인·예산 알림·태그 — 실습 전 가드레일

[AWS 코스](../README.md) · [공통 강의 00](../../shared/lessons/00-overview.md) · [다음: AWS 01 IAM →](01-iam.md)

어제 연습 삼아 만든 저장 공간이 아직 남아 있는지 확인하려고 AWS 콘솔을 열었다고 해 봅시다. 목록이 비어 있으면 다 정리됐다고 안심해도 될까요? 다른 계정으로 로그인했다면 어제 만든 저장 공간이 그대로 있어도 이 화면에서는 보이지 않습니다.

그래서 첫 실습에서는 명령을 실행할 **계정 번호와 리전**부터 적어 둡니다. 그다음 파일을 담는 S3 버킷을 하나 만들고, 이번 실습을 구별할 `LabId`라는 태그를 붙입니다. 이름을 외우지 않아도 태그로 그 버킷을 찾고, 정리한 뒤 다시 확인할 수 있습니다.

실제 AWS 계정을 쓰는 만큼 비용도 먼저 챙깁니다. 여기서 설정하는 **월 10달러는 알림 기준**입니다. 실제 비용이 5달러를 넘거나 예상 비용이 10달러를 넘으면 이메일을 보내도록 설정합니다. [알림이 도착하기까지 시간이 걸릴 수 있고](https://docs.aws.amazon.com/cost-management/latest/userguide/budgets-managing-costs.html) 이 설정만으로 자원이 멈추지는 않습니다. 5절의 삭제 명령은 안에 든 파일까지 지웁니다. 실행 전에는 `$BUCKET` 값이 이번 실습에서 만든 빈 버킷의 이름인지 확인하세요.

## 1. AWS에서의 이름

| 공통 개념 | AWS |
| --- | --- |
| 계정 | Account는 자원과 비용을 구분하는 단위입니다. 12자리 ID로 확인합니다. |
| 조직 | AWS Organizations에서 여러 계정을 OU로 묶고 SCP로 권한의 범위를 제한합니다. |
| 사용자 로그인 | 평소에는 IAM Identity Center(SSO)를 사용합니다. 루트 계정에는 다중 인증(MFA)을 설정하고 필요한 경우에만 사용하세요. |
| 예산 알림 | AWS Budgets |
| 태그 검색 | Resource Groups Tagging API |

**그림 0-1. 논리 구조: 계정·예산·태그의 관계**

```mermaid
flowchart LR
    ORG["Organizations<br/>(있으면) OU · SCP"] -->|"상한선"| ACC["계정 12자리<br/>결제·리소스 경계"]
    SSO["Identity Center 사용자"] -->|"권한 세트로 로그인"| ACC
    ROOT["루트 사용자<br/>MFA 걸고 봉인"] -.->|"비상용"| ACC
    ACC -->|"가짐"| BUD["Budget $10/월<br/>실제 50% · 예측 100%"]
    BUD -->|"알림"| MAIL["이메일"]
    ACC -->|"가짐"| RES["리소스<br/>LabId · Course 태그"]
    TAGAPI["Resource Groups Tagging API"] -->|"태그로 찾기"| RES
```

**그림 0-2. 물리 구조: 명령이 닿는 엔드포인트**

```mermaid
flowchart TB
    subgraph PC["작업 PC"]
        CLI["aws CLI<br/>AWS_REGION=us-east-1"]
        CFG[("~/.aws/config · SSO 캐시")]
    end
    subgraph AWS["AWS"]
        STS["STS<br/>get-caller-identity"]
        BUDAPI["Budgets API (전역)<br/>us-east-1 엔드포인트"]
        subgraph REG["리전 us-east-1"]
            EC2API["EC2 API"]
            RES["태그 붙은 리소스"]
        end
    end
    CLI -->|"읽기"| CFG
    CLI -->|"나는 누구"| STS
    CLI -->|"예산 생성"| BUDAPI
    CLI -->|"생성·조회·삭제"| EC2API
    EC2API -->|"만듦"| RES
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class CLI,EC2API proc
    class CFG store
    class STS,BUDAPI ctrl
```

## 2. 실습 비용

| 리소스 | 요금 | 무료 혜택 | 공식 요금 |
| --- | --- | --- | --- |
| AWS Budgets | 이 실습의 모니터링·알림은 무료. 자동 조치를 연결한 예산은 별도 요금 기준 적용 | — | [Budgets 요금](https://aws.amazon.com/aws-cost-management/aws-budgets/pricing/) |
| S3 버킷(빈 버킷, 몇 분) | 사실상 0원 | 무료 플랜 크레딧 | [S3 요금](https://aws.amazon.com/s3/pricing/) |
| 신규 계정 무료 플랜 | 가입 $100 + 활동 보상 최대 $100, **6개월 또는 크레딧 소진 시 종료** | — | [AWS Free Tier](https://aws.amazon.com/free/) |

## 3. 준비

[AWS 환경 준비](../environment.md)에서 AWS CLI v2 설치와 로그인(`aws configure sso` 또는 액세스 키)을 마칩니다.

<!-- lab: skip reason="러너는 저장소 루트에서 env.sh를 미리 불러옴" -->
```bash
cd ~/engineering-foundations-lab          # 저장소 루트
source managed-cloud/aws/labs/env.sh
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　작업 계정과 태그 → 예산 알림 대상과 비용 귀속

1. **Skydive에 요청** “이 실습에서 ‘작업 계정과 태그’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 먼저 본문의 명령에서 대상과 예상 변화를 표시하세요. 실제 실행은 비용과 정리 범위를 확인한 전용 실습 환경에서 한 단계씩 직접 진행하세요. 첫 실습은 ‘LAB 0-1. 나는 누구이고 어디에 있나’입니다.
3. **결과 확인** **예산 알림 대상과 비용 귀속**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** aws sts get-caller-identity의 Arn이 assumed-role/...이면 어떤 방식으로 로그인한 것인가요?

실행기 계획 · 기본 제외 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 0-1. 나는 누구이고 어디에 있나

<!-- lab: paid tier=cloud -->
```bash
aws sts get-caller-identity               # Account, Arn(사용자/역할), UserId
aws configure list                        # 자격 증명이 어디서 왔나(env, sso, 파일)
aws ec2 describe-availability-zones --query 'AvailabilityZones[].ZoneName' --output text
aws account get-region-opt-status --region-name ap-northeast-2 2>/dev/null || true
```

`Arn`이 `:root`로 끝나면 루트 사용자로 실습하는 중입니다. 루트는 MFA만 걸어 두고, IAM Identity Center 사용자나 관리자 역할로 바꿉니다.

무료 플랜 계정이면 남은 크레딧과 플랜 상태를 확인합니다.

<!-- lab: paid tier=cloud -->
```bash
aws freetier get-account-plan-state 2>/dev/null || echo "(무료 플랜이 아니거나 CLI가 오래됨)"
```

### LAB 0-2. 월 $10 예산 알림 (실제 50%, 예측 100%)

<!-- lab: paid tier=cloud -->
```bash
EMAIL="${LAB_EMAIL:-you@example.com}"   # 본인 이메일: export LAB_EMAIL=... 또는 직접 바꿈

aws budgets create-budget --account-id "$ACCOUNT_ID" \
  --budget '{"BudgetName":"efl-monthly-10usd","BudgetLimit":{"Amount":"10","Unit":"USD"},"TimeUnit":"MONTHLY","BudgetType":"COST"}' \
  --notifications-with-subscribers "[
    {\"Notification\":{\"NotificationType\":\"ACTUAL\",\"ComparisonOperator\":\"GREATER_THAN\",\"Threshold\":50,\"ThresholdType\":\"PERCENTAGE\"},
     \"Subscribers\":[{\"SubscriptionType\":\"EMAIL\",\"Address\":\"$EMAIL\"}]},
    {\"Notification\":{\"NotificationType\":\"FORECASTED\",\"ComparisonOperator\":\"GREATER_THAN\",\"Threshold\":100,\"ThresholdType\":\"PERCENTAGE\"},
     \"Subscribers\":[{\"SubscriptionType\":\"EMAIL\",\"Address\":\"$EMAIL\"}]}
  ]"

aws budgets describe-budgets --account-id "$ACCOUNT_ID" \
  --query 'Budgets[].{name:BudgetName,limit:BudgetLimit.Amount,actual:CalculatedSpend.ActualSpend.Amount}'
```

예산은 **알림만** 보냅니다. 리소스를 멈추지 않으므로 매 LAB 끝의 정리 명령이 진짜 안전장치입니다. 이 예산은 코스가 끝날 때까지 남겨 둡니다.

### LAB 0-3. 태그 붙은 첫 리소스 만들고 찾고 지우기

<!-- lab: paid tier=cloud -->
```bash
BUCKET="$PREFIX-first-$ACCOUNT_ID"
if [ "$AWS_REGION" = "us-east-1" ]; then
  aws s3api create-bucket --bucket "$BUCKET"
else
  aws s3api create-bucket --bucket "$BUCKET" --create-bucket-configuration "LocationConstraint=$AWS_REGION"
fi
aws s3api put-bucket-tagging --bucket "$BUCKET" \
  --tagging "TagSet=[{Key=$TAG_KEY,Value=$TAG_VALUE},{Key=LabId,Value=$LAB_ID}]"

sleep 20; lab_resources                   # arn:aws:s3:::efl...-first-... 가 보이면 성공
```

태그 검색 결과에 반영되기까지 수십 초 걸릴 수 있습니다. 이후 모든 LAB은 `LabId` 태그를 붙이고, [정리 스크립트](../labs/cleanup.sh)는 이 태그로 남은 리소스를 찾습니다.

## 5. 정리

<!-- lab: paid tier=cloud -->
```bash
aws s3 rb "s3://$BUCKET" --force
sleep 20; lab_resources                   # 비어 있으면 끝
# 예산은 코스 끝까지 유지. 지우려면:
# aws budgets delete-budget --account-id "$ACCOUNT_ID" --budget-name efl-monthly-10usd
```

## 6. 제약·함정

| 함정 | 설명 |
| --- | --- |
| 예산 이메일 지연 | 청구 데이터가 하루 몇 번 갱신되므로 알림은 몇 시간 늦음 |
| S3 버킷 이름 | 전 세계에서 유일해야 함 → 계정 ID를 붙임 |
| us-east-1 예외 | `create-bucket`은 us-east-1에서만 `LocationConstraint`를 빼야 함 |
| 태그 검색 범위 | `get-resources`는 현재 리전만 봄. IAM 역할 같은 전역 리소스는 us-east-1에서 보임 |

## 7. 문제 해결

| 증상 | 조치 |
| --- | --- |
| `Unable to locate credentials` | `aws configure sso` 또는 `aws sso login --profile <p>` 후 `export AWS_PROFILE=<p>` |
| `ExpiredToken` | SSO 세션 만료 → `aws sso login` |
| 예산 생성 `AccessDeniedException` | 결제 정보 접근 권한(IAM 사용자의 결제 접근 활성화, `budgets:*`) |

## 8. 확인 문제

1. `aws sts get-caller-identity`의 `Arn`이 `assumed-role/...`이면 어떤 방식으로 로그인한 것인가요?
2. 예산 알림 메일을 받은 뒤 가장 먼저 실행할 명령은 무엇인가요? (힌트: `lab_resources`)
