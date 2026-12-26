# AWS 28. 한 가게에 주문이 몰리면 옆 가게의 배송도 늦어질까요?

[← 27강](27-async-traces.md) · [과정 안내](../README.md) · [29강 →](29-stock.md)

A 서점의 일괄 주문 900건이 먼저 들어왔고 곧바로 B 서점의 주문 100건이 붙었습니다. 모든 주문이 끝나는 데 10초가 걸립니다. 순서만 바꿔도 **B 서점의 95번째 주문**은 얼마나 일찍 시작할 수 있을까요?

전체 처리량과 가게별 대기 시간을 따로 계산합니다. B의 대기를 줄였을 때 A가 치른 비용도 확인하세요.

[용어 사전](../glossary.md) · [Amazon Builders’ Library의 공유 시스템 설계](https://builder.aws.com/content/3Eupj3d2bo4fEvlzYbICMZNhQ3B/fairness-in-multi-tenant-systems) · [Amazon SQS Fair Queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-fair-queues.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 테넌트 | 한 건물에 입점한 가게 | 자원을 함께 쓰지만 작업을 따로 구별하는 고객 단위입니다. |
| 선입선출 | 접수순 줄 | 먼저 접수한 주문부터 차례로 꺼내 처리하는 방식입니다. |
| 라운드 로빈 | 가게마다 한 번씩 차례 주기 | 남은 작업이 있는 가게를 번갈아 선택합니다. |
| p95 | 100명 중 95번째 기록 | 작은 값부터 정렬하고 개수의 95%를 올림한 순번에서 값을 읽습니다. |

## 2. 구조

**그림 28-1. 물리 구조: 한 워커가 10밀리초마다 작업 하나 시작**

```mermaid
flowchart TB
    subgraph PC["독자 PC · Python 프로세스 한 개"]
    APP["fairness.py"] -->|"작업 순서 계산"| DATA[("가게별 주문 목록과 대기 시간")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class APP proc
    class DATA store
```

**그림 28-2. 논리 구조: 같은 작업과 서로 다른 선택 규칙**

```mermaid
flowchart LR
    A["A 서점 900건"] -->|"접수"| S["다음 가게 선택"]
    B["B 서점 100건"] -->|"접수"| S
    S -->|"한 건씩 전달"| W["워커 한 개"]
    W -->|"시작 시각 기록"| P["가게별 대기 p95"]
```

계산 편의를 위해 도착 시각은 모두 0으로 둡니다. 먼저 넣은 A 주문이 앞에 있습니다. 처음 시작한 주문의 대기는 0밀리초이고 끝난 시각은 10밀리초입니다.

## 3. 동작 흐름

**그림 28-3. 동작 흐름: 교대로 처리할 때 첫 두 차례**

```mermaid
sequenceDiagram
    autonumber
    participant A as A 서점
    participant B as B 서점
    participant W as 워커
    A->>W: 0ms A 첫 주문 시작
    B->>W: 10ms B 첫 주문 시작
    A->>W: 20ms A 두 번째 시작
    B->>W: 30ms B 두 번째 시작
```

접수순이면 B의 95번째 주문 앞에 A 900건과 B 94건이 있습니다. 994 × 10 = 9,940밀리초입니다. 교대로 꺼내면 A 95건과 B 94건만 앞에 있어 1,890밀리초입니다.

## 4. 기능 한눈에

| 코드 또는 설정 | 확인할 내용 |
| --- | --- |
| `--a` | A 서점의 주문 수입니다. B는 100건으로 고정합니다. |
| `fifo` · `rotate` | 모든 A 주문을 먼저 처리하거나 두 가게를 번갈아 선택합니다. |
| `elapsed_ms` | 마지막 작업까지 끝난 시각입니다. 대기 시간에는 본인의 처리 시간이 빠집니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　가게별 요청 분포 → 옆 가게 주문의 대기 시간

1. **Skydive에 요청** “이 실습에서 ‘가게별 요청 분포’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 28-1. 두 가게가 비슷한 날’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `fifo orders=200 elapsed_ms=2000 A_p95_ms=940 B_p95_ms=1940`인지 확인하세요. “**옆 가게 주문의 대기 시간**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 교대로 처리하면 총시간도 줄어드나요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/fairness.py)을 포함한 [저장소를 내려받고](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 실행하세요. Windows에서는 `python3` 대신 `py -3`을 써도 됩니다.

### LAB 28-1. 두 가게가 비슷한 날

A와 B에 각각 주문 100건을 넣고, 먼저 접수한 A에 어떤 차이가 생길지 예상하세요.

```bash
python3 managed-cloud/aws-reliability/labs/fairness.py --a 100
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
fifo orders=200 elapsed_ms=2000 A_p95_ms=940 B_p95_ms=1940
rotate orders=200 elapsed_ms=2000 A_p95_ms=1880 B_p95_ms=1890
```

총 2초는 같습니다. 접수순이면 A는 일찍 끝납니다. 교대로 꺼내면 A와 B의 대기 p95 차이가 10밀리초로 좁혀집니다.

### LAB 28-2. A 서점만 아홉 배로 늘리기

B의 주문량과 워커 속도는 그대로입니다. B가 기다린 시간과 함께 A의 숫자도 기록하세요.

```bash
python3 managed-cloud/aws-reliability/labs/fairness.py --a 900
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
fifo orders=1000 elapsed_ms=10000 A_p95_ms=8540 B_p95_ms=9940
rotate orders=1000 elapsed_ms=10000 A_p95_ms=9540 B_p95_ms=1890
```

두 규칙 모두 초당 100건입니다. 교대 처리 시 B의 p95는 9,940에서 1,890밀리초로 줄고 A의 p95는 8,540에서 9,540밀리초로 늘어납니다. 어느 가게에 어떤 대기 목표를 약속했는지에 따라 선택이 달라집니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 작업 길이가 모두 같음 | 실제 주문마다 처리 비용이 다릅니다. | 가게별 동시 처리 수와 작업 시간도 봅니다. |
| 교대 규칙은 설명용 | SQS의 실제 전달 알고리즘이나 지연 보장을 구현하지 않습니다. | 가게별 수신 시각을 실제로 수집해 효과를 비교합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 전체 처리량이 같은데 B 문의가 늘어남 | 평균이 가게별 격차를 가림 | A와 B의 대기 p95를 따로 계산합니다. |
| 두 가게가 모두 느림 | 전체 처리 여력 부족 | 24강처럼 유입과 완료 속도를 먼저 비교합니다. |

### 표준 SQS에서 비교할 설정

[AWS 19](../../aws/lessons/19-events-messaging.md)의 표준 큐를 확장한다면 송신 시 판매자별로 일정한 `MessageGroupId`를 지정한 경우와 생략한 경우를 비교하세요. [SQS Fair Queues](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/sqs-fair-queues.html)는 처리 중인 메시지가 한 그룹에 치우칠 때 다른 그룹의 대기를 줄이도록 우선순위를 조정합니다. 표준 큐에서 그룹을 지정해도 FIFO 순서를 보장하지 않습니다. 동일한 입력으로 가게별 전송부터 첫 수신까지 걸린 시간을 비교하세요.

## 확인 문제

<details>
<summary>교대로 처리하면 총시간도 줄어드나요?</summary>
<p>이 조건에서는 워커 수와 작업 원가가 같아 총시간은 같습니다.</p>
</details>

<details>
<summary>B의 첫 주문은 언제 시작하나요?</summary>
<p>A 900건을 먼저 끝내면 9000밀리초, 교대로 처리하면 10밀리초입니다.</p>
</details>

<details>
<summary>처리 시간까지 포함한 B의 교대 p95는요?</summary>
<p>모든 주문에 10밀리초를 더하므로 1900밀리초입니다.</p>
</details>

[24강의 적체 계산](24-backlog.md)과 연결해 보세요. 시스템 전체가 따라잡을 수 있는지, 그동안 어떤 가게가 가장 오래 기다리는지는 각각 확인할 문제입니다.

[← 27강](27-async-traces.md) · [과정 안내](../README.md) · [29강 →](29-stock.md)
