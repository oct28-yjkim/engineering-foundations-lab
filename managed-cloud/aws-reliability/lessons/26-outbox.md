# AWS 26. 주문은 저장됐는데 왜 배송팀은 모를까요?

[← 25강](25-s3-versions.md) · [과정 안내](../README.md) · [27강 →](27-async-traces.md)

주문 42번을 저장한 뒤 배송팀에 알리기 직전에 프로그램이 멈췄습니다. 고객은 주문 내역을 볼 수 있는데 창고에는 아무 일감도 없습니다. [AWS 19강](../../aws/lessons/19-events-messaging.md)에서 만든 실패 메시지 큐를 열어도 이 주문이 보이지 않는 이유는 뭘까요?

먼저 **아직 전송하지 않은 주문**을 찾아봅니다. 그다음에는 전송은 됐지만 보냈다는 표시를 못 남긴 경우를 재현합니다.

[용어 사전](../glossary.md) · [Builder Center의 PostgreSQL 예제](https://builder.aws.com/content/3LyZ0poFsMcM58cqO3bYWqO8lko/stop-losing-events-implementing-the-transactional-outbox-pattern-on-aws) · [AWS의 아웃박스 설계 지침](https://docs.aws.amazon.com/prescriptive-guidance/latest/cloud-design-patterns/transactional-outbox.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 트랜잭션 | 함께 확정하는 두 장의 서류 | 여러 변경을 한꺼번에 반영하거나 모두 취소합니다. |
| 아웃박스 | 발송 대장 | 주문과 함께 발송할 알림을 기록하는 표입니다. 한 트랜잭션에서 두 기록을 함께 저장합니다. |
| 릴레이 | 발송 담당자 | 미발송 행을 읽어 외부에 보내고 전송 상태를 갱신합니다. |
| 멱등성 | 같은 접수증을 다시 보여 주기 | 같은 이벤트를 다시 처리해도 업무 결과가 더 늘지 않는 성질입니다. |

## 2. 구조

**그림 26-1. 물리 구조: 로컬 DB의 커밋과 큐 전달을 분리**

```mermaid
flowchart TB
    subgraph PC["독자 PC · Python 프로세스 한 개"]
    APP["outbox.py"] -->|"주문과 배송 기록 저장"| DATA[("메모리 SQLite 한 개와 별도 큐 목록")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class APP proc
    class DATA store
```

**그림 26-2. 논리 구조: 두 트랜잭션 사이의 전달 경로**

```mermaid
flowchart LR
    A["주문 접수"] -->|"함께 커밋"| B[("orders와 outbox")]
    B -->|"미발송 조회"| R["릴레이"]
    R -.->|"전송"| Q["큐"]
    Q -->|"소비"| D[("seen과 shipping_actions")]
```

첫 트랜잭션은 주문과 발송할 일을 저장합니다. 두 번째 트랜잭션은 소비자가 처리한 이벤트 번호와 배송 작업을 기록합니다. 그 사이의 큐는 어느 쪽 DB 커밋에도 포함되지 않습니다.

## 3. 동작 흐름

**그림 26-3. 동작 흐름: 전송 완료 표시 직전에 중단**

```mermaid
sequenceDiagram
    autonumber
    participant D as 발송 대장
    participant R as 릴레이
    participant Q as 큐
    participant C as 배송팀
    D-->>R: 미발송 E1
    R->>Q: E1 전송
    Note over R: 완료 기록 전에 중단
    D-->>R: 재개 후에도 미발송 E1
    R->>Q: E1 다시 전송
    R->>D: 발송 표시
    Q->>C: E1 첫 처리
    Q->>C: E1 중복 도착
    Note over C: 처리 이력과 대조해 두 번째 작업 생략
```

실습에서 `E1`은 배송 접수, `E2`는 같은 주문 42번의 취소입니다. 소비자는 `seen.event_id`에 고유 제약을 두고 처음 등록됐을 때만 배송 작업을 남깁니다. 처리 이력과 실제 작업 중 하나라도 실패하면 둘 다 취소해야 합니다.

## 4. 기능 한눈에

| 코드 또는 설정 | 확인할 내용 |
| --- | --- |
| `save` | 주문과 보내야 할 이벤트를 함께 저장할지 선택합니다. |
| `relay` | 큐에 보낸 직후 중단하거나 전송 완료까지 기록합니다. |
| `consume` | `ON CONFLICT(event_id) DO NOTHING`으로 같은 이벤트를 구별합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　DB 커밋과 이벤트 발행 사이의 중단 → 저장된 주문과 전달된 배송 이벤트

1. **Skydive에 요청** “이 실습에서 ‘DB 커밋과 이벤트 발행 사이의 중단’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 로컬 예제를 실행하고 같은 요청의 조건별 결과를 적으세요. 실제 클라우드의 동작은 별도 측정이 필요합니다. 첫 실습은 ‘LAB 26-1. 발송 전에 멈추기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 4줄입니다. 첫 줄이 `orders=1 pending_at_restart=0 deliveries=-`인지 확인하세요. “**저장된 주문과 전달된 배송 이벤트**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 전송 전에 발송 완료로 표시하면 안전할까요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/outbox.py)을 포함한 [저장소를 내려받고](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 실행하세요. Windows에서는 `python3` 대신 `py -3`을 써도 됩니다.

### LAB 26-1. 발송 전에 멈추기

첫 실행은 주문만 저장하고 멈춥니다. 다음은 아웃박스도 함께 커밋하고 같은 시점에 멈춥니다. `pending_at_restart`는 재개 직전의 미발송 수입니다.

```bash
python3 managed-cloud/aws-reliability/labs/outbox.py gap
python3 managed-cloud/aws-reliability/labs/outbox.py resume
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
orders=1 pending_at_restart=0 deliveries=-
create=0 cancel=0
orders=1 pending_at_restart=1 deliveries=E1
create=1 cancel=0
```

두 경우 모두 주문은 한 건입니다. `gap`은 다시 읽을 기록이 없어 배송이 0건이고, `resume`은 미발송 E1을 찾아 배송을 한 번 접수합니다. 큐까지 가지 않은 이벤트는 실패 큐에도 없습니다.

### LAB 26-2. 보냈는데 다시 보내면

두 실행 모두 E1을 보낸 직후 완료 표시를 잃습니다. 먼저 E1이 두 번 전달될 때의 배송 횟수를 비교하세요. 마지막 실행에는 별도 취소 E2도 들어옵니다.

```bash
python3 managed-cloud/aws-reliability/labs/outbox.py unprotected
python3 managed-cloud/aws-reliability/labs/outbox.py replay
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
orders=1 pending_at_restart=1 deliveries=E1,E1
create=2 cancel=0
orders=1 pending_at_restart=1 deliveries=E1,E1,E2
create=1 cancel=1
```

보호가 없으면 `create=2`입니다. 마지막에는 세 번 전달됐지만 E1을 한 번만 반영하고 E2도 처리합니다. 주문 번호 42만 저장해 중복을 걸렀다면 정상 취소까지 무시할 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 메모리 DB에서 함수 중단으로 재현 | 실제 프로세스를 종료하면 메모리 DB도 사라집니다. | 영속 DB의 재기동 내구성과 이 실습의 트랜잭션 경계를 구분합니다. |
| 배송 작업은 DB 행으로 한정 | 외부 배송사 API는 소비자 DB 커밋에 참여하지 않습니다. | 상대 시스템의 멱등 키와 결과 조회 절차까지 설계합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 주문은 있는데 발송 이력 0건 | 업무와 이벤트를 따로 저장 | 테스트에서 outbox 삽입을 실패시킨 뒤 orders도 비었는지 확인합니다. |
| 처리 완료 표시는 있는데 배송이 빠짐 | 처리 이력만 먼저 커밋 | 배송 삽입을 실패시킨 뒤 seen 행이 함께 취소됐는지 확인합니다. |

### PostgreSQL과 SQS로 옮긴다면

[RDS PostgreSQL](../../aws/lessons/04-rds.md)에서는 가장 오래된 미발송 행의 나이와 건수를 먼저 구합니다. [SQS 표준 큐의 중복 전달](https://docs.aws.amazon.com/AWSSimpleQueueService/latest/SQSDeveloperGuide/standard-queues-at-least-once-delivery.html)에 대비해 전송을 다시 시도해도 같은 업무 이벤트 ID를 사용합니다. 같은 주문의 여러 변경이 뒤바뀌는 문제에는 순번과 상태 전이 검사가 추가로 필요합니다.

## 확인 문제

<details>
<summary>전송 전에 발송 완료로 표시하면 안전할까요?</summary>
<p>표시한 직후 전송 전에 멈추면 릴레이가 다시 찾지 못합니다.</p>
</details>

<details>
<summary>아웃박스만으로 중복이 사라질까요?</summary>
<p>전송과 완료 기록 사이에 중단될 수 있으므로 소비자도 중복을 처리해야 합니다.</p>
</details>

<details>
<summary>같은 이벤트 번호에 다른 내용이 오면요?</summary>
<p>일반 중복으로 넘기기 전에 저장한 입력과 비교하고 충돌을 따로 조사해야 합니다.</p>
</details>

[데이터 파이프라인 프로젝트](../../../capstones/data-pipeline-pg-kafka-ch.md)에서는 릴레이를 직접 구현할 수 있습니다. 다음 강의에서는 주문이 어디서 늦었는지 기록으로 찾습니다.

[← 25강](25-s3-versions.md) · [과정 안내](../README.md) · [27강 →](27-async-traces.md)
