# AWS 32. 배포 전에 큐의 대기 시간이 짧다는 걸 알 수 있을까요?

[← 31강](31-contract.md) · [과정 안내](../README.md) · [RAG 평가 →](../../../ai-agents/rag-evaluation/lessons/00-retrieval-and-answer.md)

[AWS 19강](../../aws/lessons/19-events-messaging.md)의 배송 함수는 최대 10초 동안 실행됩니다. 큐에서 메시지는 30초간 숨겨집니다. 함수가 끝날 시간은 충분해 보입니다. 그런데 배치가 차기를 기다리는 1초와 호출 제한으로 다시 시도할 여유까지 넣으면 어떨까요?

**연결을 만들 때 적용되는 시간 조건**과 **재시도 여유를 위한 AWS 권장값**을 배포 전에 따로 검사합니다.

[용어 사전](../glossary.md) · [AWS Samples 원본](https://github.com/aws-samples/aws-cdk-examples/blob/185d0d39d9f94c4c02ba5345c1d88c6900cf246c/go/sqs-lambda/sqs-lambda_test.go) · [Apache-2.0](https://github.com/aws-samples/aws-cdk-examples/blob/185d0d39d9f94c4c02ba5345c1d88c6900cf246c/LICENSE) · [Lambda와 SQS 설정 기준](https://docs.aws.amazon.com/lambda/latest/dg/services-sqs-configure.html) · [CDK 테스트](https://docs.aws.amazon.com/cdk/v2/guide/testing.html)

## 1. 쉬운 말로 먼저

| 용어 | 이 사례에서의 뜻 |
| --- | --- |
| 가시성 제한 시간 | SQS에서 받은 메시지를 다른 소비자가 당장 가져갈 수 없도록 숨기는 시간입니다. |
| 배치 대기 시간 | 여러 메시지를 모아 한 번에 호출하려고 기다릴 수 있는 시간입니다. |
| CDK 합성 | 코드로 적은 인프라를 CloudFormation 템플릿으로 만드는 과정입니다. |

## 2. 구조

**그림 32-1. 물리 구조: 배포 전에 읽는 세 설정**

```mermaid
flowchart TB
    subgraph PC["독자 PC"]
    A["queue_check.py"] -->|"함수와 큐와 연결 설정 검사"| B[("템플릿 속성 세 개")]
    end
```

**그림 32-2. 논리 구조: 하나의 설정으로 두 기준 판정**

```mermaid
flowchart LR
    Q["큐 가시성 30초"] -->|"10초 이상인가"| A["연결 시간 요건 충족"]
    Q -->|"61초 이상인가"| B["권장값 미달"]
```

기본 예제는 템플릿에서 필요한 세 속성만 남긴 데이터입니다. AWS Samples의 Go 코드는 합성한 큐의 설정이 300초인지 확인합니다. 여기서는 함수의 실행 제한과 배치 대기 시간에 따라 권장값을 다시 계산합니다.

## 3. 동작 흐름

**그림 32-3. 동작 흐름: 설정 변경을 검사하는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant D as 개발자
    participant T as 템플릿
    participant C as 검사 함수
    D->>T: 큐 가시성 60초로 변경
    T->>C: 함수 10초와 배치 1초
    C-->>D: 연결 시간 요건 통과, 권장값까지 1초 부족
```

이벤트 소스 매핑을 만들거나 갱신할 때 함수의 실행 제한은 가시성 제한 이하여야 합니다. 여기에 호출 제한 시 재시도 여유를 고려한 권장값은 **6 × 함수 제한 + 최대 배치 대기**입니다. 이 예제의 계산은 6 × 10 + 1 = 61초입니다.

## 4. 기능 한눈에

| 확인할 항목 | 읽는 방법 |
| --- | --- |
| `visibility` | 큐의 `VisibilityTimeout` 값입니다. |
| `mapping_time_ok` | 큐 가시성이 함수 `Timeout` 이상인지 확인합니다. |
| `retry_budget_ok` | `MaximumBatchingWindowInSeconds`까지 더한 권장값을 충족하는지 봅니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　배포 전 큐의 시간 설정 → 검사에서 지목한 설정과 허용 조건

1. **Skydive에 요청** “이 실습에서 ‘배포 전 큐의 시간 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 32-1. 9초와 30초의 차이’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `visibility=9 target=61 mapping_time_ok=False retry_budget_ok=False`인지 확인하세요. “**검사에서 지목한 설정과 허용 조건**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 함수가 10초일 때 10초로 연결할 수 있나요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/queue_check.py)이 든 [저장소를 내려받아](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 Python 3.9 이상으로 실행합니다. 기본 실습에는 AWS 계정이 필요 없습니다. Windows에서는 `python3` 대신 `py -3`을 쓸 수 있습니다.

### LAB 32-1. 9초와 30초의 차이

어느 설정에서 두 검사 결과가 서로 다를까요?

```bash
python3 -B managed-cloud/aws-reliability/labs/queue_check.py 9
python3 -B managed-cloud/aws-reliability/labs/queue_check.py 30
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
visibility=9 target=61 mapping_time_ok=False retry_budget_ok=False
visibility=30 target=61 mapping_time_ok=True retry_budget_ok=False
```

9초는 함수의 10초보다 짧습니다. 19강의 30초는 시간 요건은 충족하지만 재시도 여유에 대한 권장값에는 미달합니다.

### LAB 32-2. 딱 1초 차이 찾기

함수 제한의 여섯 배인 60초와 배치 대기까지 더한 61초를 대조합니다.

```bash
python3 -B managed-cloud/aws-reliability/labs/queue_check.py 60
python3 -B managed-cloud/aws-reliability/labs/queue_check.py 61
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
visibility=60 target=61 mapping_time_ok=True retry_budget_ok=False
visibility=61 target=61 mapping_time_ok=True retry_budget_ok=True
```

배치 대기를 0초로 바꾸면 60초도 두 검사를 통과합니다. [단위 테스트](../labs/test_samples.py)에서 이 경우도 확인합니다.

### 직접 CDK로 합성하기

[선택 코드](../labs/cdk_local.py)는 `Template.from_stack`으로 템플릿을 만든 뒤 큐 속성을 검사하고 같은 판정 함수에 전달합니다. [실행 방법과 실측값](../labs/validation.md#cdk-local)을 비교해 보세요. 배포용 권한을 구성하거나 AWS에 업로드하지 않습니다.

## 6. 제약사항과 주의점

| 제약 | 확인할 점 |
| --- | --- |
| 숫자로 명시한 리소스 한 쌍 | 큐가 여러 개면 매핑이 가리키는 대상부터 찾아야 합니다. 이 코드는 판정을 중단합니다. |
| 시간 속성만 검사 | 권한이나 메시지 중복, 실제 처리량은 별도 확인이 필요합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 60초에서 실패 | 배치 대기를 빠뜨림 | `target`이 61인지 확인합니다. |
| 실패 메시지 큐가 아직 비어 있음 | 기존 관찰 시간이 짧음 | 19강의 고정 대기 90초와 변경한 가시성, 실제 수신 횟수를 함께 봅니다. |

## 확인 문제

<details>
<summary>함수가 10초일 때 10초로 연결할 수 있나요?</summary>
<p>시간 요건은 충족합니다. 배치가 1초면 권장값은 61초입니다.</p>
</details>

<details>
<summary>함수가 15초이고 배치가 2초라면요?</summary>
<p>6 × 15 + 2로 92초입니다.</p>
</details>

<details>
<summary>권장값을 맞추면 중복 배송이 사라질까요?</summary>
<p>중복 전달은 가능합니다. 소비자의 중복 처리 방지도 필요합니다.</p>
</details>

[18강의 빌드 단계](../../aws/lessons/18-codepipeline.md)에 어떤 검사를 실패 조건으로 넣고 어떤 결과를 경고로 남길지 정해 보세요.

[실습 검증 기록](../labs/validation.md) · [← 31강](31-contract.md) · [과정 안내](../README.md) · [RAG 평가 →](../../../ai-agents/rag-evaluation/lessons/00-retrieval-and-answer.md)
