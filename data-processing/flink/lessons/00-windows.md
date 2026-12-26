# Flink 00. 같은 주문 두 건이 왜 다른 분에 집계될까요?

[← 데이터 처리](../../README.md) · [과정 안내](../README.md) · [Spark 05 →](../../spark/lessons/05-structured-streaming.md)

12시 00분에 주문을 받은 기록은 있는데 같은 분의 집계표는 비었습니다. 잠시 뒤 12시 01분에 두 건이 한꺼번에 잡혔습니다. 주문이 누락됐는지 판단하려면 먼저 **누가 찍은 시각으로 묶었는지** 알아야 합니다.

| 주문 | 고객이 주문한 시각 | 작업자가 처리한 시각 |
| --- | --- | --- |
| 42 | 12시 00분 55초 | 12시 01분 05초 |
| 43 | 12시 01분 05초 | 12시 01분 06초 |

종이에 두 줄을 주문 시각 기준으로 한 번, 처리 시각 기준으로 한 번 묶어 보세요.

[용어 사전](../glossary.md) · [AWS Samples 원본](https://github.com/aws-samples/amazon-managed-service-for-apache-flink-examples/blob/2153f99d42f2e26d030adcfe296b0dfefca9898f/java/Windowing/README.md) · [MIT-0](https://github.com/aws-samples/amazon-managed-service-for-apache-flink-examples/blob/2153f99d42f2e26d030adcfe296b0dfefca9898f/LICENSE) · [Apache Flink의 시간 창](https://nightlies.apache.org/flink/flink-docs-stable/docs/dev/datastream/operators/windows/)

## 1. 쉬운 말로 먼저

| 용어 | 이 사례에서의 뜻 |
| --- | --- |
| 이벤트 시간 | 주문서에 찍혀 있는 주문 발생 시각입니다. |
| 처리 시간 | 프로그램이 해당 주문을 처리하는 시각입니다. 이 실습에서는 기록된 값을 재생합니다. |
| 고정 창(Tumbling Window) | 겹치지 않는 같은 길이의 시간 구간입니다. 여기서는 1분씩 자릅니다. |

## 2. 구조

**그림 00-1. 물리 구조: 한 컴퓨터에서 두 시각을 재생하는 기본 실습**

```mermaid
flowchart TB
    subgraph PC["독자 PC"]
    A["windows.py"] -->|"정오부터 지난 초로 계산"| B[("주문 두 줄과 구간별 건수")]
    end
```

**그림 00-2. 논리 구조: 주문 42번만 분 경계를 건너는 이유**

```mermaid
flowchart LR
    A["42번"] -->|"주문 55초"| F["첫째 분"]
    A -->|"처리 65초"| S["둘째 분"]
    B["43번"] -->|"주문 65초"| S
    B -->|"처리 66초"| S
```

원본은 처리 시간과 이벤트 시간, 고정 창과 이동 창을 조합해 네 가지 결과를 Kinesis로 내보냅니다. 여기서는 창 길이를 60초로 고정하고 시각만 바꿉니다. 같은 데이터를 [Flink SQL](../labs/orders.sql)로도 계산할 수 있습니다.

## 3. 동작 흐름

**그림 00-3. 동작 흐름: 주문과 처리가 분 경계 양쪽에 있을 때**

```mermaid
sequenceDiagram
    autonumber
    participant C as 서점
    participant Q as 큐
    participant W as 작업자
    C->>Q: 55초에 42번 주문
    Note over C,W: 60초에서 다음 분 시작
    Q->>W: 65초에 42번 처리
    C->>Q: 65초에 43번 주문
    Q->>W: 66초에 43번 처리
```

정오부터 지난 초를 60으로 나눈 몫에 60을 곱하면 구간 시작점입니다. 55초는 0초, 65초는 60초에서 시작하는 구간에 들어갑니다. `[0,60)`은 0초를 포함하고 60초는 제외합니다. 정확히 60초에 찍힌 주문은 다음 분에 한 번만 들어갑니다.

## 4. 기능 한눈에

| 확인할 항목 | 읽는 방법 |
| --- | --- |
| `event` | 고객이 언제 주문했는지 집계합니다. |
| `processing` | 작업자가 언제 처리했는지 집계합니다. |
| `total` | 주문 두 건이 각 계산에 한 번씩 포함되는지 확인합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 한 주문에는 발생한 시각과 처리한 시각이 있습니다. 집계 기준을 바꾸면 시간 경계를 넘긴 주문이 다른 구간으로 이동합니다.

1. **Skydive에 요청** “같은 주문 두 건이 왜 다른 분에 잡힐까요? 우선 비교할 두 조건만 화면에서 짚고 내 예측을 기다려 줘.”
2. **직접 실습** 42번 주문은 55초에 발생해 65초에 처리되고 43번은 65초에 발생해 66초에 처리됩니다. 60초를 경계로 주문 시각과 처리 시각에 따라 각각 두 칸에 나눕니다. 아래 Python 예제를 실행하세요.
3. **결과 확인** 발생 시각으로는 1건·1건, 처리 시각으로는 0건·2건입니다. 총 2건이 유지됩니다. Python으로 시각을 계산한 결과입니다. Skydive에 판단의 근거가 된 줄을 짚어 달라고 하세요.

**마무리 질문** 전체 합계가 같아도 첫 분에 주문이 없었다고 결론 내리면 왜 틀릴까요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/windows.py)이 든 [저장소를 내려받아](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 Python 3.9 이상으로 실행합니다. 기본 실습에는 AWS 계정이 필요 없습니다. Windows에서는 `python3` 대신 `py -3`을 쓸 수 있습니다.

### LAB 00-1. 고객이 주문한 시각으로 집계하기

55초와 65초를 각각 어느 구간에 넣을지 예상합니다.

```bash
python3 -B data-processing/flink/labs/windows.py event
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
event [0,60)=1 [60,120)=1 total=2
```

첫째 분과 둘째 분에 각각 한 건이 있습니다. 고객이 어느 시점에 몰렸는지 보려면 주문서의 시각을 사용합니다.

### LAB 00-2. 기록된 처리 시각으로 다시 집계하기

주문 두 줄은 그대로 두고 65초와 66초 열을 읽습니다.

```bash
python3 -B data-processing/flink/labs/windows.py processing
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
processing [0,60)=0 [60,120)=2 total=2
```

첫째 분에 처리한 주문은 없습니다. 두 건이 둘째 분으로 모였지만 전체 건수는 그대로 2입니다. 총량과 구간별 차이를 함께 봅니다.

### Flink SQL에서 빈 구간이 보이지 않는 이유

[컨테이너 실행 방법과 실측 결과](../labs/validation.md#flink-sql)를 열어 보세요. `TUMBLE`에 전달하는 시간 열만 `placed_at`에서 `handled_at`으로 바꿉니다. SQL 결과는 세 행입니다. 처리 시각 기준 첫째 분은 입력이 없어 그룹이 생기지 않습니다. Python은 같은 구간을 명시적으로 조회해 0으로 표시합니다.

## 6. 제약사항과 주의점

| 제약 | 확인할 점 |
| --- | --- |
| 과거에 기록한 처리 시각 | 두 열 모두 고정된 타임스탬프입니다. 실시간 Flink 작업의 `PROCTIME()`이나 실행 지연을 측정하지 않습니다. |
| 끝이 정해진 입력 | 이 예제는 창 마감 후 도착한 주문을 버리지 않습니다. 늦은 입력과 워터마크는 [Spark 05강](../../spark/lessons/05-structured-streaming.md)에 이어집니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 두 시계의 총건수가 다름 | 일부 이벤트가 빠졌거나 중복됨 | 주문 번호별 입력 횟수를 먼저 비교합니다. |
| 60초 주문이 두 번 집계됨 | 범위 끝도 포함함 | [경계 테스트](../labs/test_windows.py)에서 59초와 60초의 결과를 읽습니다. |

## 확인 문제

<details>
<summary>정각 12시 01분 00초에 발생하면 어느 분에 들어갈까요?</summary>
<p>시작점을 포함하는 둘째 분입니다.</p>
</details>

<details>
<summary>42번의 처리 시각을 59초로 바꾸면요?</summary>
<p>두 방식 모두 첫째 분 1건, 둘째 분 1건입니다.</p>
</details>

<details>
<summary>작업량이 몰린 분과 주문이 몰린 분은 같을까요?</summary>
<p>큐에서 기다린 시간이 분 경계를 넘기면 달라집니다.</p>
</details>

[Kafka 소비자 그룹](../../../streaming/kafka/lessons/04-consumer-group.md)과 [AWS의 주문 적체](../../../managed-cloud/aws-reliability/lessons/24-backlog.md)를 함께 읽으면 작업이 늦어진 원인을 추적할 수 있습니다.

[실습 검증 기록](../labs/validation.md) · [← 데이터 처리](../../README.md) · [과정 안내](../README.md) · [Spark 05 →](../../spark/lessons/05-structured-streaming.md)
