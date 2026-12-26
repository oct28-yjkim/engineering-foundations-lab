# AWS 27. 주문 접수는 80밀리초인데 배송 준비까지 왜 5초가 걸릴까요?

[← 26강](26-outbox.md) · [과정 안내](../README.md) · [28강 →](28-fair-queues.md)

주문이 접수됐다는 답을 받기까지 80밀리초, 배송 준비가 끝나기까지 5초가 걸렸습니다. 배송 워커를 더 띄우기 전에 **메시지가 도착하기를 기다린 시간**과 **도착한 뒤 일한 시간** 중 무엇이 긴지 알아봅시다.

두 사건의 시작과 끝은 같습니다. 주문 두 개의 시각이 섞여 있는 예제 기록을 읽고, 어느 시각 하나가 달라졌는지 찾는 것이 목표입니다.

[용어 사전](../glossary.md) · [Builder Center의 비동기 추적 사례](https://builder.aws.com/content/3IStDGtl4iH0qJmlyahRKMF7r0N) · [OpenTelemetry 메시징 규약](https://opentelemetry.io/docs/specs/semconv/messaging/messaging-spans/)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 이벤트 ID | 작업표 번호 | 여러 기록에서 같은 업무 사건을 구분하는 값입니다. |
| 트레이스 | 요청의 이동 기록 | 여러 작업의 연결 관계와 소요 시간을 보여 줍니다. |
| 스팬 | 구간별 스톱워치 | 요청을 처리하는 개별 작업입니다. 시작과 종료 시각을 기록해 작업별 소요 시간을 구합니다. |
| 스팬 링크 | 함께 처리한 작업표 묶음 | 관련 스팬의 컨텍스트를 참조해 연결을 남깁니다. |

## 2. 구조

**그림 27-1. 물리 구조: 한 시계로 만든 두 주문 기록**

```mermaid
flowchart TB
    subgraph PC["독자 PC · Python 프로세스 한 개"]
    APP["trace_order.py"] -->|"시각을 사건별로 정리"| DATA[("합성 기록 열 줄")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class APP proc
    class DATA store
```

**그림 27-2. 논리 구조: 응답과 배송 처리가 갈라지는 지점**

```mermaid
flowchart LR
    A["요청 시작"] -->|"60ms 뒤"| S["큐에 전송"]
    S -->|"20ms 뒤"| R["접수 응답"]
    S -.->|"전달 대기"| W["워커 수신"]
    W -->|"작업 수행"| D["배송 준비 완료"]
```

접수 응답을 만드는 동안 큐에 전달된 주문은 이미 기다리고 있습니다. 두 구간이 겹치므로 API 응답 시간에 큐 대기와 작업 시간을 그대로 더하면 일부 시간을 두 번 세게 됩니다.

## 3. 동작 흐름

**그림 27-3. 동작 흐름: 대기 시간이 긴 E1의 시각**

```mermaid
sequenceDiagram
    autonumber
    participant A as 주문 API
    participant Q as 큐
    participant W as 배송 워커
    Note over A: 0ms 요청 시작
    A->>Q: 60ms 전송
    Note over A: 80ms 접수 응답
    Q-->>W: 4860ms 수신
    Note over W: 5000ms 준비 완료
```

E1에서 전송까지 60, 전송부터 수신까지 4,800, 수신부터 완료까지 140밀리초입니다. 세 값을 더하면 5,000입니다. 여기에 접수 응답을 위한 20밀리초를 더할 필요가 없습니다.

## 4. 기능 한눈에

| 코드 또는 설정 | 확인할 내용 |
| --- | --- |
| `--raw` | 시각(밀리초), 이벤트 ID, 단계가 적힌 기록을 출력합니다. |
| `queue` · `worker` | 수신 시각만 바꾸고 요청, 전송, 응답, 완료 시각은 고정합니다. |
| `spans` | 이벤트마다 시각을 모으고 빠지거나 중복된 단계가 있으면 멈춥니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　주문 접수부터 배송 준비까지의 각 시각 → 고객 응답 뒤에 남은 시간

1. **Skydive에 요청** “이 실습에서 ‘주문 접수부터 배송 준비까지의 각 시각’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 27-1. 같은 번호만 따라가기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 10줄입니다. 첫 줄이 `0 E1 request`인지 확인하세요. “**고객 응답 뒤에 남은 시간**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** E2는 전체 시간이 얼마인가요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/trace_order.py)을 포함한 [저장소를 내려받고](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 실행하세요. Windows에서는 `python3` 대신 `py -3`을 써도 됩니다.

### LAB 27-1. 같은 번호만 따라가기

E2는 E1보다 먼저 완료됩니다. E1 줄만 골라서 수신 시각에서 전송 시각을 빼세요.

```bash
python3 managed-cloud/aws-reliability/labs/trace_order.py queue --raw
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
0 E1 request
10 E2 request
50 E2 send
60 E1 send
80 E1 ack
95 E2 ack
120 E2 receive
300 E2 finish
4860 E1 receive
5000 E1 finish
```

E1의 전송은 60, 수신은 4,860입니다. 바로 다음 수신 기록인 120을 사용하면 다른 주문 E2와 섞입니다.

### LAB 27-2. 총시간이 같은 두 사건

두 사건에서 E1의 `api_ms`와 `total_ms`가 같다는 점부터 확인하세요.

```bash
python3 managed-cloud/aws-reliability/labs/trace_order.py queue
python3 managed-cloud/aws-reliability/labs/trace_order.py worker
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
E1 api_ms=80 to_send_ms=60 queue_ms=4800 work_ms=140 total_ms=5000
E2 api_ms=85 to_send_ms=40 queue_ms=70 work_ms=180 total_ms=290
E1 api_ms=80 to_send_ms=60 queue_ms=100 work_ms=4840 total_ms=5000
E2 api_ms=85 to_send_ms=40 queue_ms=70 work_ms=180 total_ms=290
```

앞쪽 E1은 큐에서 4,800밀리초, 뒤쪽 E1은 워커에서 4,840밀리초를 보냈습니다. 앞쪽은 큐와 수신 여력을, 뒤쪽은 워커 내부의 DB 조회나 외부 호출을 더 조사합니다. 구간을 찾았어도 원인까지 확정된 것은 아닙니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 시계 하나 | 실제 호스트 시각에는 오차가 있습니다. | 음수 구간이 나오면 시계 동기화와 사건 연결을 먼저 봅니다. |
| 이벤트당 한 번 수신 | 재시도 때는 같은 단계가 반복됩니다. | 이벤트 ID와 처리 시도 ID를 함께 기록합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 한 주문의 합산 시간이 5020ms | 전송 후 응답까지 20ms 중복 | `api_ms` 대신 `to_send_ms`를 더합니다. |
| 추적 화면에 큐 다음이 안 보임 | 추적 컨텍스트 누락 또는 링크된 별도 트레이스 | 메시지 속성과 소비자 스팬 링크를 함께 확인합니다. |

### 기존 추적 실습에서 한 단계 더

[OpenTelemetry와 Tempo](../../../observability/onprem-monitoring/lessons/06-traces-otel-tempo.md)에서 보던 스팬을 [AWS 19의 송신과 수신](../../aws/lessons/19-events-messaging.md)에 대응시켜 보세요. 한 배치가 서로 다른 요청을 담으면 한 요청을 임의로 부모로 고르지 말고 각 메시지의 생성 컨텍스트를 스팬 링크로 연결할 수 있습니다. 이 예제의 E1은 업무 ID이며 실제 추적 ID는 별도로 기록합니다.

## 확인 문제

<details>
<summary>E2는 전체 시간이 얼마인가요?</summary>
<p>시작 10에서 완료 300까지 290밀리초입니다.</p>
</details>

<details>
<summary>수신 기록이 없으면 워커 시간을 알 수 있나요?</summary>
<p>전송부터 완료까지는 알 수 있어도 대기와 처리 시간을 분리할 수 없습니다.</p>
</details>

<details>
<summary>API 응답이 같으면 고객이 기다리는 시간도 같을까요?</summary>
<p>접수 뒤 비동기 단계가 달라질 수 있으므로 완료 시각을 따로 봅니다.</p>
</details>

이번에는 고객 한 명의 기록을 따라갔습니다. 다음에는 같은 대기열을 쓰는 두 가게의 기록을 나눠 봅니다.

[← 26강](26-outbox.md) · [과정 안내](../README.md) · [28강 →](28-fair-queues.md)
