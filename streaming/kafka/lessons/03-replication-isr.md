# 03. 복제·ISR·리더 선출 딥다이브 — broker가 죽어도 데이터가 남는 이유

[← 02 생산자](02-producer.md) · [학습 순서](../learning-path.md) · [다음: 04 소비자 그룹 →](04-consumer-group.md)

[용어 사전](../glossary.md#복제) · [공식 문서: Design — Replication](https://kafka.apache.org/43/design/design/)

메시지를 받던 서버가 멈추면 어느 서버가 이어서 처리할까요? Kafka는 여러 브로커에 같은 파티션의 복제본을 둘 수 있습니다. 쓰기를 맡은 복제본을 리더라고 합니다. 리더와 동기화된 복제본 목록(ISR)에서 다음 리더 후보를 확인합니다.

이 강의를 마치면:

- `--describe` 출력의 Leader, Replicas, Isr, Elr 칸을 읽고 지금 상태를 설명합니다.
- broker 하나를 멈췄을 때 ISR과 리더가 어떻게 바뀌는지 직접 봅니다.
- `acks=all`과 `min.insync.replicas`가 만났을 때 쓰기가 거절되는 조건을 재현합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Replication factor | 장부 사본 수 | 파티션 하나에 둘 복제본의 수. 리더도 포함합니다. |
| Leader | 원본 담당 사서 | 파티션에 들어오는 쓰기 요청을 맡고 기본적으로 읽기 요청에도 응답하는 복제본 |
| Follower | 원본을 베껴 쓰는 사서 | 리더에게 새 기록을 요청해 자신의 데이터를 갱신하는 복제본 |
| ISR | "지금 원본과 같은" 사서 명단 | 리더와 정해진 시간 안에 리더의 기록을 따라잡은 복제본의 집합 |
| High watermark (HW) | "모두 베껴 쓴 줄"까지 표시 | ISR 전체에 복제된 마지막 경계. 소비자(consumer)는 여기까지만 읽음 |
| min.insync.replicas | 최소 사서 수 | `acks=all` 쓰기에 필요한 최소 ISR 수 (이 환경 2) |
| Preferred leader | 평소 원본 담당 | Replicas 목록의 첫 번째 broker |
| ELR | 잠시 명단에서 빠졌지만 믿을 수 있는 사서 | ISR이 min ISR보다 줄 때 빠진 복제본 중 데이터 손실 없이 리더가 될 수 있는 목록 (Kafka 4.x) |
| Unclean leader election | 명단 밖 사서에게 원본을 맡김 | ISR 밖 복제본을 리더로 뽑는 것. 데이터 유실 가능 (기본 꺼짐) |

## 2. 구조

**그림 3-1. 논리 구조: 파티션 복제본·ISR·high watermark**

```mermaid
flowchart LR
    P["생산자"] -->|"쓰기"| L
    subgraph Part["orders 파티션 0 (Replicas: 2,3,1)"]
        L["kafka-2<br/>리더<br/>offset 0..105"]
        F1["kafka-3<br/>팔로워<br/>offset 0..105"]
        F2["kafka-1<br/>팔로워<br/>offset 0..103"]
    end
    F1 -->|"Fetch"| L
    F2 -->|"Fetch"| L
    L -->|"HW = 104까지만"| C["소비자"]
    CTRL["Controller"] -. "ISR 변경 기록<br/>리더 선출" .-> Part
```

**그림 3-2. 물리 구조: 파티션 3개 × 복제 3이 broker 디스크에 놓인 모습**

```mermaid
flowchart TB
    subgraph K1["kafka-1 · kafka-1-data"]
        A0["orders-0 팔로워"]
        A1["orders-1 팔로워"]
        A2["orders-2 리더"]
    end
    subgraph K2["kafka-2 · kafka-2-data"]
        B0["orders-0 리더"]
        B1["orders-1 팔로워"]
        B2["orders-2 팔로워"]
    end
    subgraph K3["kafka-3 · kafka-3-data"]
        C0["orders-0 팔로워"]
        C1["orders-1 리더"]
        C2["orders-2 팔로워"]
    end
    A0 -- "Fetch" --> B0
    C0 -- "Fetch" --> B0
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class A2,B0,C1 proc
    class A0,A1,B1,B2,C0,C2 store
```

| 역할 | 하는 일 |
| --- | --- |
| 리더 broker | 쓰기를 받고, 팔로워가 어디까지 가져갔는지 보고 HW를 올림. 오래 못 따라오는 팔로워를 ISR에서 빼 달라고 controller에 요청 |
| 팔로워 broker | 리더에게 Fetch를 보내 같은 순서로 로그에 추가 |
| Controller | ISR 변경을 메타데이터에 기록. broker가 죽으면 그 broker가 리더였던 파티션의 새 리더를 ISR(또는 ELR)에서 선출 |

위 그림에서 kafka-1은 103까지만 복제했으므로 HW는 104(=모두 가진 마지막 offset 103의 다음)입니다. 소비자는 offset 103까지만 받을 수 있습니다.

## 3. 동작 흐름

### 3-1. broker 하나가 죽을 때

**그림 3-3. 동작 흐름: broker 하나가 죽을 때**

```mermaid
sequenceDiagram
    autonumber
    participant B2 as kafka-2 (파티션 0 리더)
    participant CT as Controller
    participant B3 as kafka-3
    participant B1 as kafka-1
    Note over B2: 프로세스 정지
    CT->>CT: kafka-2 heartbeat 끊김 감지
    CT->>CT: 파티션 0의 ISR {2,3,1}에서 새 리더 선택 → kafka-3
    CT->>B3: 메타데이터 갱신: 너가 리더, ISR={3,1}
    CT->>B1: 메타데이터 갱신: 리더는 kafka-3
    Note over B3,B1: 생산자와 소비자가 메타데이터 갱신<br/>새 리더 kafka-3에 연결
    Note over B2: 재시작
    B2->>B3: Fetch로 따라잡기
    B3->>CT: kafka-2가 따라잡았음 → ISR={3,1,2}
    CT->>CT: (5분마다 또는 수동) preferred leader 선출 → 리더를 kafka-2로 되돌림
```

### 3-2. acks=all과 min.insync.replicas

| ISR 수 (RF=3) | `min.insync.replicas=2` | `acks=all` 쓰기 | `acks=1` 쓰기 |
| --- | --- | --- | --- |
| 3 | 충족 | 성공 | 성공 |
| 2 | 충족 | 성공 (두 곳에 저장) | 성공 |
| 1 | 미달 | **`NotEnoughReplicasException`으로 거절** | 리더는 받아 주지만 **HW가 올라가지 않아 소비자에게 안 보임** (4.x, LAB 3-3) |

`min.insync.replicas`는 "적어도 이만큼 복제되지 않으면 성공이라고 말하지 않겠다"는 약속입니다. 가용성(쓰기를 계속 받기)보다 내구성(유실 없음)을 택한 설정입니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 명령 |
| --- | --- |
| 복제 상태 보기 | `kafka-topics.sh --describe --topic T` |
| 복제본이 부족한 파티션만 | `--describe --under-replicated-partitions` |
| 쓰기가 거절될 파티션만 | `--describe --under-min-isr-partitions` |
| 한 대만 더 죽으면 거절될 파티션 | `--describe --at-min-isr-partitions` |
| 리더가 없는 파티션 | `--describe --unavailable-partitions` |
| 리더를 원래 담당으로 되돌리기 | `kafka-leader-election.sh --election-type preferred --all-topic-partitions` |
| 복제본 위치 옮기기 | `kafka-reassign-partitions.sh` ([07](07-operations.md)) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　리더와 동기화된 복제본 수 → 쓰기 성공 조건과 선출 뒤의 데이터

1. **Skydive에 요청** “이 실습에서 ‘리더와 동기화된 복제본 수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. 복제 상태 읽기’입니다.
3. **결과 확인** **쓰기 성공 조건과 선출 뒤의 데이터**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** RF=3, min.insync.replicas=2에서 broker 2대가 동시에 죽으면 acks=all 생산자와 소비자는 각각 어떻게 되나요?

실행기 계획 · 출력 대조 10 / 실행 후 직접 확인 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-message.md#lab-0-1-3대짜리-클러스터-띄우기)처럼 `source streaming/kafka/labs/env.sh`와 `lab_up`을 실행한 터미널 하나에서 진행합니다. broker를 멈추고 켜는 명령은 `$KC stop kafka-2`처럼 Docker Compose를 직접 부릅니다. Kafka 명령은 kafka-1 안에서 실행되므로 kafka-2를 멈춰도 계속 쓸 수 있습니다.

### LAB 3-1. 복제 상태 읽기

```bash
kafka-topics.sh --bootstrap-server $B --describe --topic orders
```

예상 출력:

<!-- lab: expect -->
```text
Topic: orders	TopicId: J7ayeHFjQiCtca1QgqAxdw	PartitionCount: 3	ReplicationFactor: 3	Configs: min.insync.replicas=2
	Topic: orders	Partition: 0	Leader: 2	Replicas: 2,3,1	Isr: 2,3,1	Elr: 	LastKnownElr:
	Topic: orders	Partition: 1	Leader: 3	Replicas: 3,1,2	Isr: 3,1,2	Elr: 	LastKnownElr:
	Topic: orders	Partition: 2	Leader: 1	Replicas: 1,2,3	Isr: 1,2,3	Elr: 	LastKnownElr:
```

각 줄에서 확인할 것: Leader가 Replicas의 첫 번호(preferred leader)와 같은가, Isr에 Replicas가 모두 있는가. 둘 다 그렇다면 건강한 상태입니다.

### LAB 3-2. broker 하나 멈추기

```bash
$KC stop kafka-2
```

15초쯤 기다렸다가 다시 봅니다.

```bash
sleep 15
kafka-topics.sh --bootstrap-server $B --describe --topic orders
```

예상 출력:

<!-- lab: expect -->
```text
Topic: orders	TopicId: J7ayeHFjQiCtca1QgqAxdw	PartitionCount: 3	ReplicationFactor: 3	Configs: min.insync.replicas=2
	Topic: orders	Partition: 0	Leader: 3	Replicas: 2,3,1	Isr: 3,1	Elr: 	LastKnownElr:
	Topic: orders	Partition: 1	Leader: 3	Replicas: 3,1,2	Isr: 3,1	Elr: 	LastKnownElr:
	Topic: orders	Partition: 2	Leader: 1	Replicas: 1,2,3	Isr: 1,3	Elr: 	LastKnownElr:
```

- 모든 Isr에서 2가 빠졌습니다.
- kafka-2가 리더였던 파티션 0의 리더가 3으로 바뀌었습니다.
- Replicas 목록은 그대로입니다. "어디에 복제본을 두기로 했나"는 바뀌지 않고, "지금 누가 따라오고 있나(ISR)"만 바뀝니다.

이 상태에서도 쓰기가 되는지 확인합니다. ISR이 2개이고 `min.insync.replicas=2`이므로 성공해야 합니다.

```bash
echo 'user-9|broker-2-down' | kafka-console-producer.sh --bootstrap-server $B --topic orders \
  --reader-property parse.key=true --reader-property key.separator='|' \
  --command-property acks=all && echo PRODUCE_OK
kafka-topics.sh --bootstrap-server $B --describe --under-replicated-partitions --exclude-internal
```

예상 출력:

<!-- lab: expect -->
```text
PRODUCE_OK
	Topic: orders	Partition: 0	Leader: 3	Replicas: 2,3,1	Isr: 3,1	Elr: 	LastKnownElr:
	Topic: orders	Partition: 1	Leader: 3	Replicas: 3,1,2	Isr: 3,1	Elr: 	LastKnownElr:
	Topic: orders	Partition: 2	Leader: 1	Replicas: 1,2,3	Isr: 1,3	Elr: 	LastKnownElr:
```

`PRODUCE_OK`가 나오면 쓰기가 성공한 것입니다. 두 번째 명령은 kafka-2 복제본이 빠진 파티션을 모두 보여 줍니다. 운영에서 가장 먼저 보는 경보가 이 "under-replicated partition" 수입니다.

### LAB 3-3. 복제본이 부족하면 쓰기를 거절한다

kafka-2를 멈춘 상태 그대로, `min.insync.replicas=3`인 엄격한 토픽을 만듭니다.

```bash
kafka-topics.sh --bootstrap-server $B --create --topic strict --partitions 1 \
  --replication-factor 3 --config min.insync.replicas=3
kafka-topics.sh --bootstrap-server $B --describe --topic strict
```

예상 출력:

<!-- lab: expect -->
```text
Created topic strict.
Topic: strict	TopicId: OleYhKgDSTW0HXKiGHmITw	PartitionCount: 1	ReplicationFactor: 3	Configs: min.insync.replicas=3
	Topic: strict	Partition: 0	Leader: 3	Replicas: 3,1,2	Isr: 3,1	Elr: 	LastKnownElr:
```

ISR이 2개뿐이니 `acks=all`은 거절돼야 합니다.

```bash
echo 'k|v0' | kafka-console-producer.sh --bootstrap-server $B --topic strict \
  --reader-property parse.key=true --reader-property key.separator='|' \
  --command-property acks=all delivery.timeout.ms=15000 request.timeout.ms=5000 2>&1 | \
  grep -o 'NotEnoughReplicas[A-Za-z]*' | head -1
```

예상 출력:

<!-- lab: expect -->
```text
NotEnoughReplicasException
```

이제 `acks=1`로 보내 봅니다.

```bash
echo 'k|v1' | kafka-console-producer.sh --bootstrap-server $B --topic strict \
  --reader-property parse.key=true --reader-property key.separator='|' \
  --command-property acks=1 && echo ACKS1_OK
kafka-get-offsets.sh --bootstrap-server $B --topic strict
kafka-console-consumer.sh --bootstrap-server $B --topic strict --from-beginning --timeout-ms 5000
```

예상 출력:

<!-- lab: expect -->
```text
ACKS1_OK
strict:0:0
[2026-12-06 08:22:39,982] ERROR Error processing message, terminating consumer process:  (org.apache.kafka.tools.consumer.ConsoleConsumer)
org.apache.kafka.common.errors.TimeoutException
Processed a total of 0 messages
```

생산자(producer)는 성공 응답을 받았지만 **소비자에게는 보이지 않고, 끝 offset도 0**입니다. Kafka 4.x는 ISR이 `min.insync.replicas`보다 적으면 high watermark를 올리지 않기 때문입니다. 리더 디스크에는 있지만 "확정"되지 않은 상태입니다.

```bash
kafka-topics.sh --bootstrap-server $B --describe --under-min-isr-partitions --exclude-internal
```

예상 출력:

<!-- lab: expect -->
```text
	Topic: strict	Partition: 0	Leader: 3	Replicas: 3,1,2	Isr: 3,1	Elr: 	LastKnownElr:
```

`strict` 파티션이 `Elr: 2`와 함께 보입니다. ISR이 min ISR 아래로 줄어들 때 빠진 kafka-2가 ELR(데이터 손실 없이 리더가 될 수 있는 후보)로 기록된 것입니다.

### LAB 3-4. broker 복구와 리더 되돌리기

```bash
$KC start kafka-2
```

30초쯤 기다렸다가 봅니다.

```bash
sleep 30
kafka-topics.sh --bootstrap-server $B --describe --topic strict
kafka-get-offsets.sh --bootstrap-server $B --topic strict
kafka-console-consumer.sh --bootstrap-server $B --topic strict --from-beginning --timeout-ms 5000
```

예상 출력:

<!-- lab: expect -->
```text
Topic: strict	TopicId: OleYhKgDSTW0HXKiGHmITw	PartitionCount: 1	ReplicationFactor: 3	Configs: min.insync.replicas=3
	Topic: strict	Partition: 0	Leader: 3	Replicas: 3,1,2	Isr: 1,2,3	Elr: 	LastKnownElr:
strict:0:1
v1
[2026-12-06 08:23:24,793] ERROR Error processing message, terminating consumer process:  (org.apache.kafka.tools.consumer.ConsoleConsumer)
org.apache.kafka.common.errors.TimeoutException
Processed a total of 1 messages
```

ISR이 3개로 돌아오자 HW가 올라가고, 아까 보낸 `v1`이 이제 보입니다.

`orders`의 리더 분포도 봅니다.

```bash
kafka-topics.sh --bootstrap-server $B --describe --topic orders
```

kafka-2가 돌아왔어도 리더가 kafka-3에 남아 있을 수 있습니다. Kafka는 기본적으로 5분마다(`leader.imbalance.check.interval.seconds=300`) 리더를 preferred leader로 되돌립니다. 기다리지 않고 바로 되돌리려면:

```bash
kafka-leader-election.sh --bootstrap-server $B --election-type preferred --all-topic-partitions | head -1
kafka-topics.sh --bootstrap-server $B --describe --topic orders
```

예상 출력:

<!-- lab: expect -->
```text
Topic: orders	TopicId: J7ayeHFjQiCtca1QgqAxdw	PartitionCount: 3	ReplicationFactor: 3	Configs: min.insync.replicas=2
	Topic: orders	Partition: 0	Leader: 2	Replicas: 2,3,1	Isr: 1,2,3	Elr: 	LastKnownElr:
	Topic: orders	Partition: 1	Leader: 3	Replicas: 3,1,2	Isr: 1,2,3	Elr: 	LastKnownElr:
	Topic: orders	Partition: 2	Leader: 1	Replicas: 1,2,3	Isr: 1,2,3	Elr: 	LastKnownElr:
```

모든 파티션의 Leader가 Replicas의 첫 번호와 같아집니다. 리더가 한 broker에 몰리면 그 broker만 바빠지기 때문에, 장애 복구 후 리더 분포를 확인하는 습관이 중요합니다.

### LAB 3-5. 관련 broker 설정 확인

```bash
kafka-configs.sh --bootstrap-server $B --entity-type brokers --entity-name 1 --describe --all | \
  grep -E 'auto.leader.rebalance|leader.imbalance.check|replica.lag.time.max|unclean.leader|min.insync'
```

예상 출력:

<!-- lab: expect -->
```text
auto.leader.rebalance.enable=true
leader.imbalance.check.interval.seconds=300
min.insync.replicas=2
replica.lag.time.max.ms=30000
unclean.leader.election.enable=false
```

### 정리

```bash
kafka-topics.sh --bootstrap-server $B --delete --topic strict
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 리더 하나만 쓰기를 받음 | 리더 broker가 그 파티션의 병목. 리더가 몰리면 특정 broker 과부하 | preferred leader 선출, 리더 분포 모니터링 |
| RF=3, min ISR=2는 "1대 장애"까지만 | 2대가 동시에 빠지면 `acks=all` 쓰기 중단 | 더 큰 장애 허용이 필요하면 RF·랙 분산 설계 |
| min ISR 미달 시 `acks=1` 쓰기는 안 보임 (4.x) | 성공 응답을 받았는데 소비자가 못 읽음 | 중요한 데이터는 `acks=all`로 실패를 명확히 받기 |
| ISR 판단은 시간 기준 (30초) | 느린 팔로워가 늦게 빠지고 늦게 들어옴 | 네트워크·디스크 지연 모니터링 |
| Unclean 선출은 유실을 감수 | 켜면 ISR 밖 복제본이 리더가 되어 확정된 데이터가 사라질 수 있음 | 기본값(false) 유지. 켤 때는 유실 감수 여부를 결정한 뒤 |
| 리더 이동 중 잠깐 오류 | 클라이언트가 `NOT_LEADER_OR_FOLLOWER`를 받고 메타데이터를 갱신하는 동안 지연 | 클라이언트 재시도 기본값 유지 |
| 복제는 같은 데이터센터 가정 | broker 간 지연이 크면 ISR이 자주 흔들림 | 데이터센터 간 복제는 MirrorMaker 2 등 별도 구성 |
| 복제 트래픽 = 쓰기 × (RF−1) | RF=3이면 broker 간 네트워크가 쓰기의 2배 | 네트워크 용량 계산에 포함 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| under-replicated 파티션이 계속 있음 | 빠진 broker가 살아 있는가, 디스크·네트워크 지연, broker 로그 |
| `NotEnoughReplicasException` | `--under-min-isr-partitions`, 토픽·broker의 `min.insync.replicas` |
| 특정 broker만 CPU·네트워크 높음 | 리더 분포 (`--describe`), preferred leader 선출 |
| 쓰기는 성공하는데 소비자가 못 읽음 | ISR 수 < min ISR인지 (LAB 3-3 상황) |
| 파티션 리더가 `none` | `--unavailable-partitions`. 복제본을 가진 broker가 모두 죽었는지 |

## 확인 문제

1. RF=3, `min.insync.replicas=2`에서 broker 2대가 동시에 죽으면 `acks=all` 생산자와 소비자는 각각 어떻게 되나요?
2. broker가 복구된 뒤에도 리더가 한 broker에 몰려 있습니다. 왜 그런가요? 어떻게 해결하나요?
3. "생산자가 성공 응답을 받았으면 소비자는 반드시 읽을 수 있다"는 말이 틀린 경우를 이 강의의 LAB에서 찾아 설명해 보세요.

<details><summary>답 보기</summary>

1. ISR이 1개가 되어 `acks=all` 쓰기는 `NotEnoughReplicasException`으로 거절됩니다. 소비자는 이미 확정된(HW까지의) 데이터는 남은 리더에서 계속 읽을 수 있습니다.
2. broker가 죽을 때 리더가 다른 broker로 옮겨 갔고, 돌아와도 자동으로 되돌리기까지 최대 5분이 걸립니다. `kafka-leader-election.sh --election-type preferred`로 바로 되돌립니다.
3. LAB 3-3: ISR이 min ISR보다 적을 때 `acks=1`로 보낸 레코드는 성공 응답을 받지만 HW가 올라가지 않아 broker가 복구될 때까지 소비자에게 보이지 않습니다.

</details>

---

[← 02 생산자](02-producer.md) · [학습 순서](../learning-path.md) · [다음: 04 소비자 그룹 →](04-consumer-group.md)
