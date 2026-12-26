# AWS 24. 주문 처리가 1분 멈췄는데 왜 5분을 더 기다릴까요?

[← 23강](23-cache.md) · [과정 안내](../README.md) · [25강 →](25-s3-versions.md)

초당 100건씩 주문을 받는 서점에서 배송 프로그램이 60초 멈췄습니다. 다시 켜니 초당 120건을 처리합니다. 밀린 주문 6,000건을 120으로 나눠 **50초 후 정상화**라고 공지해도 될까요?

프로그램이 다시 켜진 시각과 밀린 주문을 모두 처리한 시각을 따로 기록합니다. 처리하는 동안에도 새 주문이 들어오니까요.

[용어 사전](../glossary.md) · [Amazon Builders’ Library의 대기열 적체 사례](https://builder.aws.com/content/3EuRcgkTP1MI0c7zM8W6HL3WIqA/avoiding-insurmountable-queue-backlogs) · [SQS의 CloudWatch 지표](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-available-cloudwatch-metrics.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 워커 | 출고 직원 | 대기 중인 주문을 가져와 처리하는 프로그램입니다. |
| 적체량 | 줄 선 사람 수 | 이 모형에서 아직 처리를 마치지 못한 주문 수입니다. |
| 순감소량 | 줄에서 빠진 사람과 새로 선 사람 수의 차이 | 밀린 주문이 있는 동안 초당 완료 수에서 유입 수를 뺀 값입니다. |
| 역압 | 접수 속도 조절 | 처리 한계에 맞춰 앞단의 유입을 늦추는 방식입니다. |

## 2. 구조

**그림 24-1. 물리 구조: 실제 5분을 기다리지 않는 초 단위 모형**

```mermaid
flowchart TB
    subgraph PC["독자 PC · Python 프로세스 한 개"]
    APP["backlog.py"] -->|"도착 시각별 건수 기록"| DATA[("메모리 대기열")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class APP proc
    class DATA store
```

**그림 24-2. 논리 구조: 한 초 동안 들어오고 나가는 주문**

```mermaid
flowchart LR
    A["새 주문"] -->|"초당 100건"| Q[("대기열")]
    Q -->|"앞에서부터 꺼내기"| W["워커"]
    W -->|"초당 최대 120건"| D["처리 완료"]
```

매초 시작할 때 주문을 넣고 그 초가 끝날 때 먼저 도착한 것부터 처리합니다. 대기열 맨 앞에 남은 주문의 도착 시각도 보관합니다.

## 3. 동작 흐름

**그림 24-3. 동작 흐름: 다시 켠 직후의 1초**

```mermaid
sequenceDiagram
    autonumber
    participant A as 주문 접수
    participant Q as 대기열
    participant W as 워커
    Note over Q: 재개 시점에 6000건
    A->>Q: 100건 도착
    Q->>W: 앞에서 120건 처리
    Note over Q: 5980건 남음
```

한 초에 20건씩 줄어듭니다. 6,000 ÷ (120 − 100) = 300초입니다. 처음 50초 동안 원래 기다리던 6,000건은 처리되지만 그사이 새로 온 5,000건이 뒤에 남습니다. ‘원래 주문을 다 처리했다’와 ‘줄이 사라졌다’는 서로 다른 시각입니다.

## 4. 기능 한눈에

| 코드 또는 설정 | 확인할 내용 |
| --- | --- |
| `--capacity` | 재개 후 초당 최대 완료 수입니다. |
| `depth` · `oldest_s` | 남은 건수와 가장 오래 기다린 주문의 나이(초)입니다. |
| `done` · `drain_s` | 누적 완료 수와 재개 후 처음으로 줄이 빈 시각입니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　분당 도착량과 처리 용량 → 밀린 주문이 사라지는 시점

1. **Skydive에 요청** “이 실습에서 ‘분당 도착량과 처리 용량’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 24-1. 도착과 완료를 검산하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 5줄입니다. 첫 줄이 `t=0 depth=6000 oldest_s=60 done=0`인지 확인하세요. “**밀린 주문이 사라지는 시점**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 50초라는 답은 언제 맞을까요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/backlog.py)을 포함한 [저장소를 내려받고](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 실행하세요. Windows에서는 `python3` 대신 `py -3`을 써도 됩니다.

### LAB 24-1. 도착과 완료를 검산하기

재개 시점이 0초입니다. 60초 뒤 남아 있을 건수를 먼저 적어 보세요.

```bash
python3 managed-cloud/aws-reliability/labs/backlog.py
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
t=0 depth=6000 oldest_s=60 done=0
t=60 depth=4800 oldest_s=48 done=7200
t=150 depth=3000 oldest_s=30 done=18000
t=300 depth=0 oldest_s=0 done=36000
drain_s=300
```

1분 지나서도 4,800건이 남아 있습니다. 처음 6,000건과 새 6,000건을 합친 뒤 완료된 7,200건을 빼면 됩니다. `oldest_s`가 60에서 48로 줄었으므로 가장 오래 기다리는 고객의 지연도 나아지고 있습니다.

### LAB 24-2. 처리량만 바꾸기

초당 100건을 처리하면 유입 속도와 같습니다. 200건이면 얼마가 남을까요?

```bash
python3 managed-cloud/aws-reliability/labs/backlog.py --capacity 100
python3 managed-cloud/aws-reliability/labs/backlog.py --capacity 200
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
t=0 depth=6000 oldest_s=60 done=0
t=60 depth=6000 oldest_s=60 done=6000
t=150 depth=6000 oldest_s=60 done=15000
t=300 depth=6000 oldest_s=60 done=30000
drain_s=never
t=0 depth=6000 oldest_s=60 done=0
t=60 depth=0 oldest_s=0 done=12000
t=150 depth=0 oldest_s=0 done=21000
t=300 depth=0 oldest_s=0 done=36000
drain_s=60
```

첫 경우에는 30,000건을 처리했어도 줄은 여전히 6,000건입니다. 두 번째는 초당 100건씩 줄어 60초 만에 해소됩니다. `never`는 같은 유입과 능력이 계속된다는 가정입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 유입량 고정 | 실제 주문은 몰릴 수 있습니다. | 짧은 구간의 유입과 완료를 함께 기록하세요. |
| 한 번에 성공하는 선입선출 모형 | 표준 SQS에는 중복과 순서 변경도 있습니다. | 재시도 횟수와 고유 주문 완료 수를 분리하세요. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 워커가 정상인데 줄이 그대로임 | 완료와 유입이 같음 | `--capacity 100`에서 60초와 300초의 depth를 대조합니다. |
| 완료 수가 늘어도 대기가 길어짐 | 유입이 더 큼 | `--capacity 90`으로 바꿔 300초의 oldest_s를 확인합니다. |

### AWS에서 확인할 두 그래프

[AWS 19의 큐](../../aws/lessons/19-events-messaging.md)를 관찰한다면 `ApproximateNumberOfMessagesVisible`과 `ApproximateAgeOfOldestMessage`를 [CloudWatch](../../aws/lessons/05-cloudwatch.md)에서 함께 봅니다. 처리 중인 메시지는 별도의 `ApproximateNumberOfMessagesNotVisible`에도 나타납니다. 값은 근사치이며 반복 실패한 메시지 때문에 나이 지표가 모든 고객의 경험을 대표하지 않을 수 있습니다. 워커를 늘리기 전 DB에 추가 요청을 받을 여력이 있는지도 확인하세요.

## 확인 문제

<details>
<summary>50초라는 답은 언제 맞을까요?</summary>
<p>재개 후 새 주문이 없거나, 처음 쌓인 주문만 모두 꺼내는 시각을 구할 때입니다.</p>
</details>

<details>
<summary>2분 안에 줄을 없애려면요?</summary>
<p>초당 100건에 6000 ÷ 120을 더한 150건이 필요합니다.</p>
</details>

<details>
<summary>용량이 110이면 300초 안에 줄이 비나요?</summary>
<p>600초가 필요하므로 관측 구간을 넘깁니다. 영원히 줄지 않는 경우와 다릅니다.</p>
</details>

뒤늦게 도착한 작업이 어제의 매출 파일을 가리킵니다. 그동안 같은 이름의 파일이 교체됐다면 어떤 데이터를 읽어야 할까요?

[← 23강](23-cache.md) · [과정 안내](../README.md) · [25강 →](25-s3-versions.md)
