# 05. 트랜잭션·정확히 한 번 딥다이브 — 여러 쓰기를 "전부 반영 또는 전부 취소"로 묶기

[← 04 소비자 그룹](04-consumer-group.md) · [학습 순서](../learning-path.md) · [다음: 06 KRaft controller →](06-kraft-controller.md)

[용어 사전](../glossary.md#트랜잭션) · [공식 문서: Design — Message delivery semantics](https://kafka.apache.org/43/design/design/) · [KIP-98 Exactly Once](https://cwiki.apache.org/confluence/display/KAFKA/KIP-98+-+Exactly+Once+Delivery+and+Transactional+Messaging)

처리 결과를 다른 토픽에 쓴 직후 프로그램이 멈추면 같은 입력을 다시 처리할 수 있습니다. Kafka에서는 결과를 쓰는 일과 다음에 읽을 위치를 저장하는 일을 하나의 트랜잭션으로 묶어 함께 확정하거나 취소할 수 있습니다.

이 강의를 마치면:

- 트랜잭션 레코드와 commit/abort 표시가 로그에 어떻게 남는지 직접 봅니다.
- 생산자가 트랜잭션 중간에 죽었을 때 `read_committed`와 `read_uncommitted` 소비자가 각각 무엇을 보는지 비교합니다.
- 같은 `transactional.id`로 다시 시작하면 이전 미완료 트랜잭션이 취소되는 것(fencing)을 확인합니다.
- "정확히 한 번"이 어디까지 보장되고 어디부터는 애플리케이션 몫인지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 최소 한 번 (at-least-once) | 택배가 두 번 올 수는 있어도 안 오지는 않음 | 실패하면 다시 처리하므로 같은 결과가 두 번 반영될 수 있는 방식 |
| 최대 한 번 (at-most-once) | 한 번만 보내고 잃어버리면 끝 | 처리 전에 다음 위치를 저장해 두므로 실패한 메시지가 처리되지 않고 넘어갈 수 있는 방식 |
| 정확히 한 번 (exactly-once) | 영수증 번호로 중복을 걸러 냄 | Kafka에 쓰는 결과와 다음에 읽을 위치를 한 번에 확정해 같은 결과가 중복 반영되지 않도록 하는 방식 |
| Idempotent 생산자 | 같은 송장 번호는 한 번만 접수 | 생산자 ID + 일련번호로 재시도 중복을 broker가 거름 ([02](02-producer.md)) |
| transactional.id | 계산대 번호 | 트랜잭션 생산자의 고정 이름. 재시작해도 같은 이름이면 같은 생산자로 인정 |
| Transaction coordinator | 계산대 장부 담당 | 트랜잭션 상태를 `__transaction_state` 토픽에 기록하는 broker |
| Commit / Abort marker | "결제 완료" / "취소" 도장 | 파티션 로그에 끼워 넣는 제어 레코드. offset 하나를 차지 |
| LSO (Last Stable Offset) | "여기까지는 결론 났음" 선 | 아직 열려 있는 트랜잭션의 첫 offset. `read_committed`는 여기 앞까지만 읽음 |
| Fencing | 옛 계산원 출입증 무효화 | 같은 transactional.id로 새 생산자가 오면 epoch를 올려 옛 생산자를 차단 |
| isolation.level | 영수증 확인 여부 | `read_uncommitted`(기본, 다 보여 줌) / `read_committed`(확정된 것만) |

## 2. 구조

**그림 5-1. 논리 구조: 트랜잭션 생산자·coordinator·데이터 파티션**

```mermaid
flowchart LR
    APP["트랜잭션 생산자<br/>transactional.id=tx-ok"]
    TC["Transaction coordinator<br/>(broker 하나)"]
    TS["__transaction_state<br/>(내부 토픽, 50 파티션)"]
    subgraph Data["데이터 파티션"]
        A["orders-0"]
        B2["payments-3"]
    end
    OFF["__consumer_offsets"]
    APP -- "1 InitProducerId / 4 EndTxn" --> TC
    TC -- "상태 기록" --> TS
    APP -- "2 레코드 쓰기" --> A
    APP -- "2 레코드 쓰기" --> B2
    APP -- "3 책갈피도 같이 (선택)" --> OFF
    TC -. "5 COMMIT/ABORT 표시" .-> A
    TC -. "5 표시" .-> B2
    TC -. "5 표시" .-> OFF
```

**그림 5-2. 물리 구조: 트랜잭션 상태와 커밋 마커가 저장되는 곳**

```mermaid
flowchart TB
    APP["생산자 프로세스<br/>transactional.id=tx-ok"]
    subgraph CL["Kafka 클러스터"]
        TC["transaction coordinator<br/>담당 __transaction_state 파티션의 리더 broker"]
        TS[("__transaction_state 파티션<br/>hash(transactional.id) % 50")]
        D1[("orders-0 로그<br/>데이터 + COMMIT 마커")]
        D2[("payments-3 로그<br/>데이터 + COMMIT 마커")]
    end
    APP --> TC
    TC --- TS
    APP --> D1
    APP --> D2
    TC -. "마커 쓰기" .-> D1
    TC -. "마커 쓰기" .-> D2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class APP,TC proc
    class TS,D1,D2 store
```

| 구성 요소 | 하는 일 |
| --- | --- |
| Transaction coordinator | `transactional.id`의 해시로 정해지는 `__transaction_state` 파티션의 리더. 생산자 ID·epoch 발급, 트랜잭션에 참여한 파티션 목록과 상태(Ongoing, PrepareCommit, CompleteCommit, CompleteAbort) 기록 |
| `__transaction_state` | 트랜잭션 상태 저장 토픽. 이 환경은 복제 3, min ISR 2 |
| 데이터 파티션 리더 | 트랜잭션 레코드를 일반 레코드처럼 저장. 열린 트랜잭션의 시작 offset을 기억해 LSO 계산 |
| `read_committed` 소비자 | LSO까지만 받고, 취소된 묶음은 건너뜀 (`.txnindex` 파일로 취소 구간을 앎) |

## 3. 동작 흐름

### 3-1. 정상 커밋

**그림 5-3. 동작 흐름: 정상 커밋**

```mermaid
sequenceDiagram
    autonumber
    participant P as 생산자 (tx-ok)
    participant TC as Transaction coordinator
    participant L as ledger-0 리더
    P->>TC: InitProducerId(tx-ok)
    TC-->>P: producerId=2009, epoch=0 (미완료 트랜잭션 있으면 먼저 abort)
    P->>TC: AddPartitionsToTxn(ledger-0)
    P->>L: Produce 레코드 0..9 (isTransactional)
    Note over L: LSO는 0에 멈춤 (열린 트랜잭션 시작점)
    P->>TC: EndTxn(COMMIT)
    TC->>TC: PrepareCommit 기록
    TC->>L: WriteTxnMarkers(COMMIT)
    L->>L: offset 10에 COMMIT 표시, LSO → 11
    TC->>TC: CompleteCommit 기록
```

`EndTxn`이 PrepareCommit으로 기록된 순간 결론이 정해집니다. 그 뒤 coordinator가 죽어도 새 coordinator가 표시 쓰기를 이어서 마칩니다.

### 3-2. 중간에 죽으면

| 상황 | 누가 정리하나 | 언제 |
| --- | --- | --- |
| 생산자가 같은 `transactional.id`로 다시 시작 | coordinator가 `InitProducerId` 때 epoch를 올리고 이전 트랜잭션 abort | 즉시 |
| 생산자가 돌아오지 않음 | coordinator가 시간 초과로 abort | `transaction.timeout.ms`(생산자 기본 60초) 뒤 |
| 옛 생산자가 살아나서 계속 쓰려 함 | broker가 낮은 epoch 요청을 거절 (`ProducerFencedException`) | 즉시 |

열린 트랜잭션이 정리되기 전까지 그 파티션의 LSO는 멈춰 있습니다. **`read_committed` 소비자는 그 뒤에 들어온 정상 레코드도 받지 못합니다.** 오래 열린 트랜잭션이 위험한 이유입니다.

### 3-3. 읽고-가공하고-쓰기를 정확히 한 번으로

**그림 5-4. 동작 흐름: 읽고-가공하고-쓰기를 정확히 한 번으로**

```mermaid
sequenceDiagram
    autonumber
    participant C as 소비자 (read_committed)
    participant App as 애플리케이션
    participant P as 트랜잭션 생산자
    C->>App: poll() → orders 레코드
    App->>P: beginTransaction()
    App->>P: send(결과 → invoices)
    App->>P: sendOffsetsToTransaction(orders 책갈피, 그룹 정보)
    App->>P: commitTransaction()
    Note over P: invoices 쓰기 + orders 책갈피가 함께 확정 또는 함께 취소
```

책갈피 저장이 같은 트랜잭션에 들어가므로, 중간에 죽으면 결과도 책갈피도 취소되고 처음부터 다시 처리합니다. 결과가 두 번 확정되는 일이 없습니다. Kafka Streams는 `processing.guarantee=exactly_once_v2` 한 줄로 이 흐름을 자동으로 해 줍니다.

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 설정 |
| --- | --- | --- |
| 멱등 생산자 | 재시도 중복 제거, 파티션 안 순서 유지 | `enable.idempotence=true` (3.0부터 기본) |
| 트랜잭션 생산자 | 여러 파티션·토픽 쓰기를 원자적으로 | `transactional.id=<고정 이름>` → `initTransactions()`, `beginTransaction()`, `commitTransaction()` / `abortTransaction()` |
| 책갈피 포함 | 소비자 책갈피를 같은 트랜잭션에 | `sendOffsetsToTransaction()` |
| 확정분만 읽기 | 열린·취소 트랜잭션 레코드 숨김 | 소비자 `isolation.level=read_committed` |
| 시간 초과 | 이 시간 넘게 열린 트랜잭션은 coordinator가 취소 | 생산자 `transaction.timeout.ms`(60초), broker 상한 `transaction.max.timeout.ms`(15분) |
| 상태 조회·강제 정리 | 열린 트랜잭션 찾기, 걸린 트랜잭션 취소 | `kafka-transactions.sh list / describe / describe-producers / find-hanging / abort` |
| Streams EOS | 위 흐름 자동화 | `processing.guarantee=exactly_once_v2` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　트랜잭션 확정 여부와 읽기 격리 수준 → 소비자에게 보이는 레코드

1. **Skydive에 요청** “이 실습에서 ‘트랜잭션 확정 여부와 읽기 격리 수준’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. 정상 트랜잭션과 commit 표시’입니다.
3. **결과 확인** **소비자에게 보이는 레코드**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 5-1에서 레코드 20건을 썼는데 끝 offset이 22인 이유는 무엇인가요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의](00-overview-first-message.md#lab-0-1-3대짜리-클러스터-띄우기)의 클러스터를 씁니다. 새 터미널이면 환경부터 불러옵니다. 콘솔 생산자는 트랜잭션을 지원하지 않으므로 `kafka-producer-perf-test.sh`의 트랜잭션 옵션으로 트랜잭션 생산자를 흉내 냅니다. `--payload-monotonic`은 값으로 0, 1, 2…를 보냅니다.

```bash
source streaming/kafka/labs/env.sh
lab_up
```

두 가지 읽기 방식으로 레코드 수를 세는 도우미를 만듭니다.

```bash
count() {  # 사용법: count read_uncommitted | read_committed
  kafka-console-consumer.sh --bootstrap-server $B --topic ledger --from-beginning --timeout-ms 5000 \
    --command-property isolation.level=$1 2>/dev/null | wc -l
}
```

### LAB 5-1. 정상 트랜잭션과 commit 표시

파티션 1개짜리 `ledger` 토픽에 20건을 1초짜리 트랜잭션으로 나눠 씁니다(초당 10건 → 트랜잭션 2개).

```bash
kafka-topics.sh --bootstrap-server $B --create --topic ledger --partitions 1 --replication-factor 3
kafka-producer-perf-test.sh --topic ledger --num-records 20 --throughput 10 --payload-monotonic \
  --transactional-id tx-ok --transaction-duration-ms 1000 --command-property bootstrap.servers=$B
kafka-get-offsets.sh --bootstrap-server $B --topic ledger
echo "read_uncommitted: $(count read_uncommitted)  read_committed: $(count read_committed)"
```

예상 출력:

<!-- lab: expect -->
```text
Created topic ledger.
20 records sent,
ledger:0:22
read_uncommitted: 20  read_committed: 20
```

레코드는 20건인데 끝 offset이 22입니다. **트랜잭션마다 COMMIT 표시가 offset 하나씩을 차지**하기 때문입니다. 소비자는 표시를 레코드로 받지 않습니다. 그래서 transactional 토픽에서는 "offset 차이 = 레코드 수"가 성립하지 않습니다.

### LAB 5-2. 트랜잭션 도중 생산자가 죽으면

10분짜리 긴 트랜잭션을 시작하고 8초 뒤 강제 종료(`kill -9`)합니다. 생산자 프로세스는 kafka-1 컨테이너 안에 있으므로 `kx 1 pkill`로 컨테이너 안에서 죽입니다.

```bash
kafka-producer-perf-test.sh --topic ledger --num-records 1000 --throughput 20 --payload-monotonic \
  --transactional-id tx-crash --transaction-duration-ms 600000 --command-property bootstrap.servers=$B > /tmp/crash.log 2>&1 &
sleep 8
kx 1 pkill -9 -f 'transactional-id tx-crash'
sleep 1
kafka-get-offsets.sh --bootstrap-server $B --topic ledger
echo "read_uncommitted: $(count read_uncommitted)  read_committed: $(count read_committed)"
kafka-transactions.sh --bootstrap-server $B describe --transactional-id tx-crash
kafka-transactions.sh --bootstrap-server $B describe-producers --topic ledger --partition 0
```

출력 예시(개수와 ID는 실행마다 조금 다름):

```text
ledger:0:158
read_uncommitted: 156  read_committed: 20
CoordinatorId	TransactionalId	ProducerId	ProducerEpoch	TransactionState	TransactionTimeoutMs	CurrentTransactionStartTimeMs	TransactionDurationMs	TopicPartitions
1            	tx-crash       	6019      	4            	Ongoing         	60000               	1796524352589                	23649                	ledger-0
ProducerId	ProducerEpoch	LatestCoordinatorEpoch	LastSequence	LastTimestamp	CurrentTransactionStartOffset
6019      	4            	-1                    	135         	1796524359283	22
2009      	7            	5                     	-1          	1796524335790	None
```

| 관찰 | 의미 |
| --- | --- |
| read_uncommitted 156 | 확정 안 된 136건까지 다 보임 |
| read_committed 20 | LSO가 열린 트랜잭션 시작점(offset 22)에 멈춰 그 뒤를 못 받음 |
| `TransactionState: Ongoing` | coordinator는 아직 결론을 내지 않음 |
| `CurrentTransactionStartOffset: 22` | 이 파티션에서 열린 트랜잭션이 시작된 위치 = LSO |
| `TransactionTimeoutMs: 60000` | 이대로 두면 60초 뒤 coordinator가 abort |

### LAB 5-3. 같은 이름으로 다시 시작하면 이전 것은 취소된다 (fencing)

60초를 기다리지 않고, 같은 `transactional.id`로 생산자를 다시 띄웁니다. 새 생산자가 `InitProducerId`를 보내는 순간 coordinator가 epoch를 올리고 남아 있던 트랜잭션을 abort합니다.

```bash
kafka-producer-perf-test.sh --topic ledger --num-records 10 --throughput 10 --payload-monotonic \
  --transactional-id tx-crash --transaction-duration-ms 1000 --command-property bootstrap.servers=$B
kafka-transactions.sh --bootstrap-server $B describe --transactional-id tx-crash | cut -f4,5
kafka-get-offsets.sh --bootstrap-server $B --topic ledger
echo "read_uncommitted: $(count read_uncommitted)  read_committed: $(count read_committed)"
```

출력 예시(개수는 LAB 5-2에서 죽기 전까지 보낸 수에 따라 다름):

```text
10 records sent, 10.626993 records/sec (0.00 MB/sec), ...
ProducerEpoch	TransactionState
7           	CompleteCommit
ledger:0:170
read_uncommitted: 166  read_committed: 30
```

`read_committed`는 20 + 새로 확정된 10 = 30건만 받았습니다. 취소된 136건은 로그에 그대로 있지만 건너뜁니다. 반면 `read_uncommitted`는 **취소된 레코드까지** 166건을 모두 받았습니다. 트랜잭션을 쓰는 토픽을 읽는 소비자는 반드시 `read_committed`로 설정해야 하는 이유입니다.

다시 시작하지 않았다면 60초 뒤 `describe` 결과가 `CompleteAbort`로 바뀝니다. 직접 보고 싶으면 LAB 5-2를 다른 이름(`tx-crash2`)으로 다시 하고 70초 뒤 `describe`를 실행합니다.

### LAB 5-4. 로그 안의 commit/abort 표시 보기

`ledger-0`의 복제본은 세 broker 모두에 있으므로 `kafka-1`의 파일을 직접 읽습니다.

```bash
kafka-dump-log.sh --files /var/lib/kafka/data/logs/ledger-0/00000000000000000000.log --print-data-log | grep endTxnMarker
kx 1 ls /var/lib/kafka/data/logs/ledger-0/
```

출력 예시(offset 번호는 LAB 5-2의 개수에 따라 다름):

```text
| offset: 12 CreateTime: 1796524334881 keySize: 4 valueSize: 6 sequence: -1 headerKeys: [] endTxnMarker: COMMIT coordinatorEpoch: 5
| offset: 21 CreateTime: 1796524335790 keySize: 4 valueSize: 6 sequence: -1 headerKeys: [] endTxnMarker: COMMIT coordinatorEpoch: 5
| offset: 158 CreateTime: 1796524379063 keySize: 4 valueSize: 6 sequence: -1 headerKeys: [] endTxnMarker: ABORT coordinatorEpoch: 4
| offset: 169 CreateTime: 1796524380201 keySize: 4 valueSize: 6 sequence: -1 headerKeys: [] endTxnMarker: COMMIT coordinatorEpoch: 4
00000000000000000000.index
00000000000000000000.log
00000000000000000000.timeindex
00000000000000000000.txnindex
leader-epoch-checkpoint
partition.metadata
```

로그를 offset 순서로 그리면 다음과 같습니다.

```text
0 ─ 11  : tx-ok 레코드 12건 (첫 트랜잭션)         12 : COMMIT
13 ─ 20 : tx-ok 레코드 8건 (두 번째 트랜잭션)       21 : COMMIT
22 ─ 157: tx-crash 레코드 136건 (죽은 트랜잭션)    158 : ABORT
159 ─ 168: tx-crash 레코드 10건 (재시작 후)        169 : COMMIT
```

`.txnindex` 파일은 취소된 구간(22~157)을 기록해 두었다가 `read_committed` 소비자가 그 구간을 건너뛰게 합니다.

### LAB 5-5. 걸린 트랜잭션 찾기

운영에서는 클라이언트 버그로 coordinator가 모르는 트랜잭션이 파티션에 남는 일이 드물게 생깁니다(hanging transaction). 이 경우 LSO가 영원히 멈춥니다. 찾는 명령은 다음과 같습니다.

```bash
kafka-transactions.sh --bootstrap-server $B list
kafka-transactions.sh --bootstrap-server $B find-hanging --broker-id 1
```

출력 예시(ProducerId는 실행마다 다름):

```text
TransactionalId	Coordinator	ProducerId	TransactionState
tx-crash       	1          	6019      	CompleteCommit
tx-ok          	1          	2009      	CompleteCommit
Topic	Partition	ProducerId	ProducerEpoch	CoordinatorEpoch	StartOffset	LastTimestamp	Duration(min)
```

`find-hanging`의 결과가 비어 있으면 정상입니다. 행이 나오면 `kafka-transactions.sh abort --topic <토픽> --partition <번호> --start-offset <StartOffset>`으로 그 트랜잭션만 취소합니다. 진짜 진행 중인 트랜잭션을 취소하면 그 애플리케이션이 실패하므로, `describe`로 생산자가 정말 사라졌는지 먼저 확인합니다.

### 정리

```bash
kafka-topics.sh --bootstrap-server $B --delete --topic ledger
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 보장 범위는 Kafka 안까지 | DB 쓰기, 외부 API 호출, 메일 발송은 트랜잭션에 포함 안 됨 | 외부 쓰기는 멱등 키(이벤트 ID)로 중복 방지, 또는 같은 DB 트랜잭션에 처리 기록 저장 |
| `read_uncommitted`는 취소분도 보임 | LAB 5-3처럼 취소된 136건을 처리해 버림 | 트랜잭션 토픽 소비자는 `read_committed` |
| 열린 트랜잭션이 LSO를 막음 | 그 파티션의 `read_committed` 소비자 전체가 멈춤 (lag 증가) | 트랜잭션을 짧게, `transaction.timeout.ms`를 필요한 만큼만 |
| 표시가 offset을 차지 | offset 차이로 레코드 수를 계산하면 틀림 | 개수는 실제 소비 수로 셈 |
| `transactional.id`가 겹치면 서로 차단 | 인스턴스 둘이 같은 이름을 쓰면 한쪽이 계속 fenced | 인스턴스마다 고유하고 재시작해도 같은 이름 (예: `앱이름-파티션번호`) |
| 처리량 감소 | 트랜잭션마다 coordinator 왕복과 표시 쓰기 | 트랜잭션 하나에 여러 레코드를 묶음 (보통 100ms 단위) |
| 지연 증가 | 소비자는 commit 전까지 레코드를 못 받음 | 트랜잭션 주기 = 최소 종단 지연이라는 점을 설계에 반영 |
| 콘솔 도구로는 트랜잭션 생산자 불가 | 실습은 perf-test로만 흉내 | 실제 애플리케이션은 Java·librdkafka 등 클라이언트 API 사용 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `read_committed` 소비자 lag이 줄지 않음 | `describe-producers`의 `CurrentTransactionStartOffset`, `kafka-transactions.sh list`에서 Ongoing이 오래된 것 |
| `ProducerFencedException` | 같은 `transactional.id`를 쓰는 다른 인스턴스가 있는지, 재시작 직후 옛 프로세스가 남았는지 |
| `InvalidTxnStateException` / `TRANSACTION_ABORTABLE` | 실패한 트랜잭션은 `abortTransaction()` 후 다시 시작 |
| 트랜잭션 생산자가 시작부터 멈춤 | `__transaction_state`의 ISR이 min ISR(2) 이상인지 |
| 같은 결과가 두 번 저장됨 | 소비자가 `read_committed`인지, 외부 DB 쓰기가 트랜잭션 밖에서 일어나는지 |
| `find-hanging`에 행이 나옴 | 해당 생산자가 정말 없는지 확인 후 `kafka-transactions.sh abort` |

## 확인 문제

1. LAB 5-1에서 레코드 20건을 썼는데 끝 offset이 22인 이유는 무엇인가요?
2. 트랜잭션 생산자가 죽은 뒤 60초 동안, 같은 파티션에 다른 생산자가 일반 레코드를 계속 씁니다. `read_committed` 소비자는 그 레코드를 언제 받나요?
3. 주문 이벤트를 읽어 PostgreSQL에 저장하는 소비자가 있습니다. Kafka 트랜잭션만 켜면 DB에 정확히 한 번 저장되나요?
4. 인스턴스 3개로 돌아가는 Streams 앱이 모두 `transactional.id=billing`을 쓰면 무슨 일이 생기나요?

<details><summary>답 보기</summary>

1. 트랜잭션이 2개였고, 각 트랜잭션 끝에 COMMIT 표시가 offset 하나씩을 차지했기 때문입니다.
2. 열린 트랜잭션이 정리될 때(재시작으로 fencing되거나 60초 시간 초과로 abort될 때)까지 받지 못합니다. LSO가 열린 트랜잭션 시작점에 멈춰 있기 때문입니다.
3. 아닙니다. DB 쓰기는 Kafka 트랜잭션에 포함되지 않습니다. 이벤트 ID에 unique 제약을 두거나, 처리 기록과 업무 데이터를 같은 DB 트랜잭션으로 저장해 중복을 막아야 합니다.
4. 서로를 계속 fencing해서 한 인스턴스만 쓰고 나머지는 `ProducerFencedException`으로 실패합니다. 인스턴스마다 고유한 이름이 필요합니다(Streams는 `application.id` 기반으로 자동 생성).

</details>

---

[← 04 소비자 그룹](04-consumer-group.md) · [학습 순서](../learning-path.md) · [다음: 06 KRaft controller →](06-kraft-controller.md)
