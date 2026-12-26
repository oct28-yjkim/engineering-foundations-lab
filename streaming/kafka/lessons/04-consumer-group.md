# 04. 소비자(consumer)·소비자 그룹(consumer group) 딥다이브 — 일을 나눠 읽고, 어디까지 읽었는지 기억하는 법

[← 03 복제·ISR](03-replication-isr.md) · [학습 순서](../learning-path.md) · [다음: 05 트랜잭션 →](05-transactions.md)

[용어 사전](../glossary.md#소비자) · [공식 문서: 소비자 재조정 protocol](https://kafka.apache.org/documentation/#consumer_rebalance_protocol)

결제 기록을 읽던 프로그램이 멈추면 다른 프로그램이 어디서부터 이어서 읽을까요? 같은 소비자 그룹은 파티션을 나눠 맡고, 파티션마다 다음에 읽을 위치를 Kafka에 저장합니다.

이 강의를 마치면:

- 소비자를 1명 → 2명 → 3명으로 늘리고 줄이면서 파티션 담당이 어떻게 바뀌는지 직접 봅니다.
- `kafka-consumer-groups.sh --describe`의 CURRENT-OFFSET, LOG-END-OFFSET, LAG을 읽습니다.
- 책갈피를 처음으로, 특정 offset으로, N칸 뒤로 되돌려 다시 읽습니다.
- Kafka 4.x의 두 가지 그룹 방식(`classic`, `consumer`)과 큐처럼 쓰는 share group의 차이를 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 소비자 | 장부를 읽는 직원 | 브로커에 읽기 요청(Fetch)을 보내 메시지를 가져오는 프로그램 |
| 소비자 그룹 | 같은 일을 나눠 하는 팀 | 같은 `group.id`를 사용해 파티션을 나누어 읽는 소비자들의 모임 |
| Assignment | 담당 구역 | 각 소비자에게 배정된 파티션 목록 |
| 재조정(rebalance) | 담당 구역 재배치 | 소비자가 들어오거나 나갈 때 파티션의 담당을 다시 정하는 과정 |
| Group coordinator | 팀장 역할 broker | 그룹의 구성원과 읽기 위치를 관리하는 브로커 |
| Committed offset | 책갈피 | 그룹이 다음에 읽을 위치로 저장한 번호. Kafka의 `__consumer_offsets` 토픽에 기록됩니다. |
| Lag | 밀린 일 | log end offset − committed offset |
| auto.offset.reset | 책갈피가 없을 때 시작점 | `latest`(기본, 새로 오는 것부터) / `earliest`(처음부터) / `by_duration:<기간>` |
| Heartbeat | "저 살아 있어요" 신호 | 이게 끊기면 coordinator가 팀에서 빼고 담당을 넘김 |
| Share group | 은행 번호표 창구 | 파티션을 나누지 않고 레코드 단위로 나눠 받는 그룹. 큐처럼 동작 |

## 2. 구조

**그림 4-1. 논리 구조: 파티션과 소비자 배정**

```mermaid
flowchart LR
    subgraph Topic["payments 토픽 (파티션 6개)"]
        P0["p0"]; P1["p1"]; P2["p2"]; P3["p3"]; P4["p4"]; P5["p5"]
    end
    subgraph Group["소비자 그룹: lab4"]
        C1["c1"]; C2["c2"]; C3["c3"]
    end
    P0 --> C1
    P1 --> C1
    P2 --> C3
    P3 --> C2
    P4 --> C2
    P5 --> C3
    GC["Group coordinator<br/>(broker 하나)"] -. "담당 배정·하트비트" .-> Group
    Group -. "책갈피 commit" .-> OFF["__consumer_offsets<br/>(내부 토픽, 50 파티션)"]
```

**그림 4-2. 물리 구조: 소비자 프로세스·group coordinator·책갈피 저장 위치**

```mermaid
flowchart TB
    subgraph APPS["소비자 프로세스 3개"]
        C1["c1"]
        C2["c2"]
        C3["c3"]
    end
    subgraph CL["Kafka 클러스터"]
        GC["group coordinator<br/>그룹을 맡은 __consumer_offsets 파티션의 리더 broker"]
        PL["payments 파티션 리더들<br/>broker 3대에 흩어짐"]
        OF[("__consumer_offsets 파티션<br/>hash(group.id) % 50")]
    end
    C1 -- "ConsumerGroupHeartbeat" --> GC
    C2 --> GC
    C3 --> GC
    C1 -- "Fetch" --> PL
    C2 --> PL
    C3 --> PL
    GC --- OF
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class C1,C2,C3,GC proc
    class PL,OF store
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 소비자 | 담당 파티션의 리더 broker에서 레코드를 가져와 처리하고, 처리한 위치를 commit |
| Group coordinator | `__consumer_offsets`에서 이 그룹이 들어갈 파티션의 리더 broker. 명단 관리, 담당 계산(`consumer` 방식), 책갈피 저장 |
| `__consumer_offsets` | 그룹별 책갈피와 그룹 상태를 담는 내부 토픽. 복제 계수 3으로 보호됨 |
| Assignor | 파티션을 팀원에게 나누는 규칙. `consumer` 방식은 broker의 `uniform`(기본)·`range` |

**핵심 규칙:** 팀원 수가 파티션 수보다 많으면 남는 팀원은 놀게 됩니다. 파티션 6개면 한 그룹에서 동시에 일하는 소비자는 최대 6명입니다. 다른 그룹은 같은 토픽을 처음부터 따로 읽을 수 있습니다(서로의 책갈피를 건드리지 않음).

## 3. 동작 흐름

### 3-1. 팀원이 들어올 때 (`consumer` 방식, KIP-848)

**그림 4-3. 동작 흐름: 팀원이 들어올 때 (`consumer` 방식, KIP-848)**

```mermaid
sequenceDiagram
    autonumber
    participant C3 as 새 소비자 c3
    participant GC as Group coordinator
    participant C2 as 기존 소비자 c2
    C3->>GC: Heartbeat(joining, 구독 토픽=payments)
    GC->>GC: 그룹 epoch +1, 새 목표 배정 계산 (uniform)
    GC-->>C2: Heartbeat 응답: p5는 내놓으세요
    C2->>C2: p5 처리 중인 것 마무리 + commit
    C2->>GC: Heartbeat: p5 반납 완료
    GC-->>C3: Heartbeat 응답: p2, p5 가져가세요
    Note over C2,C3: 나머지 파티션(p3, p4)은 멈추지 않고 계속 처리
```

`consumer` 방식은 **바뀌는 파티션만** 옮깁니다. 옛 classic 방식(eager)은 재조정마다 모든 팀원이 모든 파티션을 내려놓고 다시 받았기 때문에 그동안 그룹 전체가 멈췄습니다.

### 3-2. 읽고, 처리하고, 책갈피 남기기

**그림 4-4. 동작 흐름: 읽고, 처리하고, 책갈피 남기기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 소비자
    participant L as 파티션 리더 broker
    participant GC as Group coordinator
    C->>GC: 이 파티션 책갈피? (OffsetFetch)
    GC-->>C: 18 (없으면 auto.offset.reset)
    C->>L: Fetch(offset=18)
    L-->>C: 레코드 18..23
    C->>C: 처리
    C->>GC: OffsetCommit(24)  ← "다음엔 24부터"
```

자동 commit(`enable.auto.commit=true`, 기본)은 5초(`auto.commit.interval.ms`)마다 **다음 poll 때** 직전까지 가져간 위치를 commit합니다. 처리 도중 죽으면 마지막 commit 이후 레코드를 다시 받습니다. 그래서 Kafka 소비자의 기본 보장은 **최소 한 번(at-least-once)**이고, 처리 로직은 같은 레코드를 두 번 받아도 안전해야 합니다.

### 3-3. 팀원이 죽을 때

| 상황 | coordinator가 알아채는 시점 | 결과 |
| --- | --- | --- |
| 정상 종료 (`close()`, Ctrl+C) | 즉시 (탈퇴 하트비트) | 바로 재배정 |
| 프로세스가 갑자기 죽음 | 하트비트가 `group.consumer.session.timeout.ms`(45초) 동안 없을 때 | 45초 뒤 재배정. 그동안 그 파티션은 아무도 안 읽음 |
| 살아 있지만 처리가 너무 느림 | `max.poll.interval.ms`(5분) 안에 다음 poll이 없을 때 | 클라이언트가 스스로 탈퇴 → 재배정 |

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 설정·명령 |
| --- | --- | --- |
| 그룹 방식 선택 | classic(클라이언트가 배정 계산) / 소비자(broker가 계산, 증분 이동) | `group.protocol=classic`(4.3 클라이언트 기본) · `consumer` |
| 배정 규칙 | `consumer` 방식: `uniform`(골고루), `range`(토픽별 연속 구간) | 클라이언트 `group.remote.assignor`, broker `group.consumer.assignors` |
| 고정 멤버 | 재시작해도 같은 멤버로 인정해 불필요한 재조정 방지 | `group.instance.id` |
| 수동 commit | 처리 끝난 뒤에만 commit해서 유실·중복 범위를 통제 | `enable.auto.commit=false` + `commitSync()` |
| 한 번에 가져올 양 | poll 한 번에 최대 레코드 수 | `max.poll.records`(500) |
| 확정된 것만 읽기 | 트랜잭션 확정 레코드만 | `isolation.level=read_committed` ([05](05-transactions.md)) |
| 책갈피 되돌리기 | 처음·끝·offset·시각·N칸 이동 | `kafka-consumer-groups.sh --reset-offsets` |
| 책갈피 보존 기간 | 그룹이 빈 뒤 책갈피를 지우기까지 | broker `offsets.retention.minutes`(7일) |
| Share group | 파티션 수보다 많은 소비자가 레코드 단위로 나눠 처리, 개별 확인(ack) | `kafka-console-share-consumer.sh`, 4.2부터 정식 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　소비자가 처리한 위치와 커밋한 위치 → 재시작 뒤 처음 읽는 레코드

1. **Skydive에 요청** “이 실습에서 ‘소비자가 처리한 위치와 커밋한 위치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. 실습 토픽과 데이터 준비’입니다.
3. **결과 확인** **재시작 뒤 처음 읽는 레코드**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 파티션 6개 토픽을 읽는 그룹에 소비자가 8명 있습니다. 몇 명이 일하나요? 처리량을 더 올리려면 무엇을 바꿔야 하나요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의](00-overview-first-message.md#lab-0-1-3대짜리-클러스터-띄우기)의 클러스터를 씁니다. 새 터미널이면 먼저 환경을 불러옵니다. `lab_up`은 이미 떠 있으면 그대로 둡니다. 이 강의는 소비자를 여러 개 띄우는데, `env.sh`의 Kafka 명령 함수가 CLI 힙을 128MiB로 제한하므로 broker가 메모리 부족으로 함께 죽지 않습니다.

```bash
source streaming/kafka/labs/env.sh
lab_up
```

### LAB 4-1. 실습 토픽과 데이터 준비

파티션 6개짜리 `payments` 토픽에 사용자 10명의 결제 60건을 key와 함께 넣습니다.

```bash
kafka-topics.sh --bootstrap-server $B --create --topic payments --partitions 6 --replication-factor 3
for i in $(seq 1 60); do echo "user-$((i % 10)):pay-$i"; done \
  | kafka-console-producer.sh --bootstrap-server $B --topic payments \
      --reader-property parse.key=true --reader-property key.separator=:
kafka-get-offsets.sh --bootstrap-server $B --topic payments
```

예상 출력:

<!-- lab: expect -->
```text
Created topic payments.
payments:0:0
payments:1:12
payments:2:18
payments:3:6
payments:4:6
payments:5:18
```

key 해시로 파티션이 정해지므로 p0에는 하나도 들어가지 않았습니다. key 10개를 파티션 6개에 나누면 이렇게 고르지 않을 수 있습니다([01 강의](01-topic-partition-log.md)).

### LAB 4-2. 팀원을 늘리고 줄이며 담당 보기

세 개의 도우미 함수를 만듭니다. `start_consumer`는 소비자 하나를 백그라운드로 띄우고, `stop_consumer`는 이름으로 정상 종료하며, `who`는 파티션별 담당자를 한 줄로 보여 줍니다. 소비자 프로세스는 kafka-1 컨테이너 안에서 돌기 때문에 종료도 `kx 1 pkill`로 컨테이너 안에서 합니다. 출력은 호스트의 `/tmp/이름.log`에 쌓입니다.

```bash
start_consumer() {  # 사용법: start_consumer 그룹 이름
  kafka-console-consumer.sh --bootstrap-server $B --topic payments --group "$1" \
    --command-property group.protocol=consumer --command-property client.id="$2" \
    --from-beginning --formatter-property print.partition=true > /tmp/$2.log 2>&1 &
}
stop_consumer() { kx 1 pkill -f "client.id=$1"; sleep 2; }   # 사용법: stop_consumer 이름
who() {
  kafka-consumer-groups.sh --bootstrap-server $B --describe --group "$1" 2>/dev/null \
    | awk -v g="$1" '$1==g {print "p" $3 "=" $9}' | sort | paste -sd' '
}
```

한 명씩 늘립니다. 각 줄 사이의 `sleep`은 재조정이 끝나기를 기다리는 시간입니다.

```bash
start_consumer lab4 c1; sleep 8;  echo "1명: $(who lab4)"
start_consumer lab4 c2; sleep 8;  echo "2명: $(who lab4)"
start_consumer lab4 c3; sleep 15; echo "3명: $(who lab4)"
```

출력 예시(배정 결과는 실행마다 조금 다름):

```text
1명: p0=c1 p1=c1 p2=c1 p3=c1 p4=c1 p5=c1
2명: p0=c1 p1=c1 p2=c1 p3=c2 p4=c2 p5=c2
3명: p0=c1 p1=c1 p2=c3 p3=c2 p4=c2 p5=c3
```

c3가 들어올 때 c1은 p2만, c2는 p5만 내놓았습니다. 나머지 담당은 그대로입니다(증분 이동). 어떤 파티션이 `-`로 보이면 아직 넘겨주는 중이니 몇 초 뒤 다시 `who lab4`를 실행합니다.

이제 새 결제 30건을 넣고 누가 몇 건 받았는지 셉니다.

```bash
for i in $(seq 61 90); do echo "user-$((i % 10)):pay-$i"; done \
  | kafka-console-producer.sh --bootstrap-server $B --topic payments \
      --reader-property parse.key=true --reader-property key.separator=:
sleep 8
grep -c Partition /tmp/c1.log /tmp/c2.log /tmp/c3.log
```

출력 예시(위 배정 기준):

```text
/tmp/c1.log:66
/tmp/c2.log:6
/tmp/c3.log:18
```

c1은 혼자 있을 때 기존 60건을 다 읽었고, 새 30건 중 자기 파티션(p0, p1) 몫 6건을 더 받았습니다. 새 30건은 6 + 6 + 18로 나뉘었습니다. **소비자를 늘려도 일이 고르게 나뉘는 것은 아닙니다.** 파티션별 데이터 양이 다르면 소비자별 부하도 다릅니다.

c1을 정상 종료하고 담당이 어떻게 넘어가는지 봅니다.

```bash
stop_consumer c1; sleep 6; echo "c1 종료: $(who lab4)"
```

출력 예시:

```text
c1 종료: p0=c3 p1=c2 p2=c3 p3=c2 p4=c2 p5=c3
```

c1이 갖고 있던 p0, p1만 남은 두 명에게 넘어갔습니다. 정상 종료(SIGTERM)라 바로 넘어갔고, 프로세스가 갑자기 죽었다면(`kx 1 pkill -9 -f client.id=c1`) 45초 뒤에 넘어갑니다. 끝나면 나머지도 종료합니다.

```bash
stop_consumer c2; stop_consumer c3
kafka-consumer-groups.sh --bootstrap-server $B --describe --group lab4 --state
```

예상 출력:

<!-- lab: expect -->
```text
Consumer group 'lab4' has no active members.

GROUP           COORDINATOR (ID)          ASSIGNMENT-STRATEGY  STATE                #MEMBERS
lab4            kafka-2:19092  (2)        uniform              Empty                0
```

`COORDINATOR`는 그룹 이름의 해시로 정해지므로 다른 broker일 수 있습니다. `uniform`은 broker가 계산하는 `consumer` 방식의 기본 배정 규칙입니다.

### LAB 4-3. Lag 읽기

모두 종료된 그룹에 결제 30건을 더 넣고 책갈피와 끝 위치를 비교합니다.

```bash
kafka-consumer-groups.sh --bootstrap-server $B --describe --group lab4 | awk 'NR>1 && NF {print $3, $4, $5, $6}'
for i in $(seq 91 120); do echo "user-$((i % 10)):pay-$i"; done \
  | kafka-console-producer.sh --bootstrap-server $B --topic payments \
      --reader-property parse.key=true --reader-property key.separator=:
kafka-consumer-groups.sh --bootstrap-server $B --describe --group lab4 | awk 'NR>1 && NF {print $3, $4, $5, $6}'
```

예상 출력(앞이 추가 전, 뒤가 추가 후):

<!-- lab: expect -->
```text
Consumer group 'lab4' has no active members.
PARTITION CURRENT-OFFSET LOG-END-OFFSET LAG
0 0 0 0
1 18 18 0
2 27 27 0
3 9 9 0
4 9 9 0
5 27 27 0

Consumer group 'lab4' has no active members.
PARTITION CURRENT-OFFSET LOG-END-OFFSET LAG
0 0 0 0
1 18 24 6
2 27 36 9
3 9 12 3
4 9 12 3
5 27 36 9
```

| 칸 | 뜻 |
| --- | --- |
| CURRENT-OFFSET | 이 그룹의 책갈피. 다음에 읽을 offset |
| LOG-END-OFFSET | 파티션 끝(다음에 쓰일 offset). 정확히는 소비자가 읽을 수 있는 끝(HW) |
| LAG | 둘의 차이 = 아직 처리하지 않은 레코드 수. 합계 30 |

운영에서 lag이 **계속 늘어나면** 소비자 처리 속도가 쓰기 속도를 못 따라가는 것입니다. 잠깐 튀었다 줄어드는 것은 정상입니다.

### LAB 4-4. 책갈피는 언제 저장되나

새 그룹으로 5건만 읽고 종료한 뒤 책갈피를 봅니다.

```bash
kafka-console-consumer.sh --bootstrap-server $B --topic payments --group lab4-commit --from-beginning \
  --command-property group.protocol=consumer --max-messages 5 \
  --formatter-property print.partition=true --formatter-property print.offset=true
kafka-consumer-groups.sh --bootstrap-server $B --describe --group lab4-commit | awk 'NR>1 && NF {print $3, $4, $5, $6}'
```

출력 예시(어느 파티션이 먼저 오는지는 실행마다 다름):

```text
Partition:4	Offset:0	pay-5
Partition:4	Offset:1	pay-15
Partition:4	Offset:2	pay-25
Partition:4	Offset:3	pay-35
Partition:4	Offset:4	pay-45
Processed a total of 5 messages
PARTITION CURRENT-OFFSET LOG-END-OFFSET LAG
0 0 0 0
1 0 24 24
2 0 36 36
3 0 12 12
4 5 12 7
5 0 36 36
```

읽은 파티션은 "다음엔 5부터"로, 아직 안 읽은 파티션은 0으로 저장됐습니다. 책갈피는 **마지막으로 처리한 offset이 아니라 다음에 읽을 offset**입니다. 다시 같은 그룹으로 읽으면 p4는 offset 5부터 이어집니다.

### LAB 4-5. 책갈피 되돌리기 (재처리)

장애 뒤 "어제 오후부터 다시 처리"처럼 책갈피를 옮길 때 씁니다. **그룹에 활성 소비자가 없어야 합니다.** 먼저 `--dry-run`으로 바뀔 값을 보고, 맞으면 `--execute`로 실행합니다.

```bash
# 1) 모든 파티션을 3칸씩 뒤로 (미리보기)
kafka-consumer-groups.sh --bootstrap-server $B --group lab4 --topic payments --reset-offsets --shift-by -3 --dry-run

# 2) 처음으로 되돌리기 (실행)
kafka-consumer-groups.sh --bootstrap-server $B --group lab4 --topic payments --reset-offsets --to-earliest --execute

# 3) p1만 offset 5로
kafka-consumer-groups.sh --bootstrap-server $B --group lab4 --topic payments:1 --reset-offsets --to-offset 5 --execute
kafka-consumer-groups.sh --bootstrap-server $B --describe --group lab4 | awk 'NR>1 && NF {print $3, $4, $6}'
```

예상 출력(`...`은 줄인 부분, 파티션 순서는 실행마다 다름):

<!-- lab: expect -->
```text
[2026-12-06 08:25:05,351] WARN New offset (-3) is lower than earliest offset for topic partition payments-0. Value will be set to 0 (org.apache.kafka.tools.OffsetsUtils)
GROUP           TOPIC           PARTITION  NEW-OFFSET
lab4            payments        1          15
...
GROUP           TOPIC           PARTITION  NEW-OFFSET
lab4            payments        1          5

Consumer group 'lab4' has no active members.
PARTITION CURRENT-OFFSET LAG
0 0 0
1 5 19
2 0 36
3 0 12
4 0 12
5 0 36
```

| 옵션 | 이동 위치 |
| --- | --- |
| `--to-earliest` / `--to-latest` | 남아 있는 가장 앞 / 끝 |
| `--to-offset N` | 지정 offset |
| `--shift-by N` | 지금 위치에서 N칸 (음수면 뒤로) |
| `--to-datetime 2026-12-06T09:00:00.000` | 그 시각 이후 첫 레코드 (UTC 기준) |
| `--by-duration PT1H` | 지금부터 1시간 전 |

소비자가 살아 있는 상태에서 실행하면 거절됩니다.

```bash
start_consumer lab4 c1; sleep 8
kafka-consumer-groups.sh --bootstrap-server $B --group lab4 --topic payments --reset-offsets --to-earliest --execute
stop_consumer c1
```

예상 출력:

<!-- lab: expect -->
```text
Error: Assignments can only be reset if the group 'lab4' is inactive, but the current state is Stable.
```

### LAB 4-6. Share group — 파티션 하나를 여러 명이 나눠 처리

일반 소비자 그룹은 파티션 하나를 한 명만 읽습니다. 작업 큐처럼 "파티션은 1개인데 일꾼은 여러 명"이 필요할 때 share group을 씁니다(Kafka 4.2부터 정식, 이 클러스터는 기본으로 켜져 있음).

```bash
kafka-topics.sh --bootstrap-server $B --create --topic jobs --partitions 1 --replication-factor 3
for n in 1 2; do
  kafka-console-share-consumer.sh --bootstrap-server $B --topic jobs --group workers \
    --command-property client.id=w$n --command-property max.poll.records=5 \
    --formatter-property print.offset=true > /tmp/w$n.log 2>&1 &
done
sleep 10
for i in $(seq 1 10); do
  seq $((i*10-9)) $((i*10)) | sed 's/^/job-/' | kafka-console-producer.sh --bootstrap-server $B --topic jobs
done
sleep 5
grep -c job- /tmp/w1.log /tmp/w2.log
kafka-share-groups.sh --bootstrap-server $B --describe --group workers --members
```

출력 예시(나뉘는 비율은 실행마다 다름):

```text
Created topic jobs.
/tmp/w1.log:50
/tmp/w2.log:50
GROUP           CONSUMER-ID            HOST            CLIENT-ID       #PARTITIONS  ASSIGNMENT
workers         T2vxZX1iRnOq58QSY24Xxg /172.18.0.3     w2              1            jobs:0
workers         xCQdxPKoRLqlvwpkJN4KMQ /172.18.0.3     w1              1            jobs:0
```

두 일꾼 모두 `jobs:0`을 배정받았고 레코드 100건을 나눠 받았습니다. share group은 레코드마다 잠금(기본 30초, `group.share.record.lock.duration.ms`)을 걸어 한 명에게만 주고, 확인(ack)이 오면 완료로 표시합니다. 처리 실패로 돌려보낸 레코드는 다른 일꾼이 다시 받으며, 5번(`group.share.delivery.count.limit`) 넘게 실패하면 버려집니다.

| | 소비자 그룹 | Share group |
| --- | --- | --- |
| 나누는 단위 | 파티션 | 레코드 |
| 일꾼 수 상한 | 파티션 수 | 파티션 수와 무관 (기본 그룹당 200명) |
| 순서 보장 | 파티션 안에서 보장 | 보장 안 함 |
| 진행 표시 | 파티션별 책갈피 하나 | 레코드별 상태(처리 중·완료·재시도) |
| 맞는 일 | 순서가 중요한 이벤트 처리, 스트림 처리 | 순서 상관없는 작업 큐, 처리 시간이 들쭉날쭉한 일 |

```bash
kx 1 pkill -f ConsoleShareConsumer
```

### 정리

```bash
kafka-topics.sh --bootstrap-server $B --delete --topic jobs
kafka-consumer-groups.sh --bootstrap-server $B --delete --group lab4 --group lab4-commit
```

`payments` 토픽은 [05 강의](05-transactions.md)에서 쓰지 않으므로 지워도 됩니다(`--delete --topic payments`).

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 그룹 안 동시 처리 수 ≤ 파티션 수 | 파티션 6개에 소비자 10명이면 4명은 논다 | 처리량 목표에 맞게 파티션 수를 미리 정함. 파티션은 늘릴 수만 있고 늘리면 key→파티션 매핑이 바뀜 |
| 파티션별 데이터 양이 다르면 부하도 다름 | LAB 4-2처럼 한 소비자만 바쁨 | key 분포 점검, 뜨거운 key 분리 |
| 기본은 최소 한 번 | 처리 후 commit 전에 죽으면 같은 레코드를 다시 받음 | 처리 로직을 멱등하게(같은 결제 ID는 한 번만 반영) |
| 자동 commit은 "가져간 것" 기준 | 처리 전에 commit될 수 있어, 다른 스레드에 넘겨 처리하면 유실 가능 | 처리 끝난 뒤 수동 commit |
| 갑자기 죽으면 45초 공백 | 그 파티션은 세션 만료 때까지 아무도 안 읽음 | 정상 종료 처리(`close()`), 필요하면 세션 시간 조정 |
| 처리가 5분 넘게 걸리면 탈퇴 | `max.poll.interval.ms` 초과로 재조정 반복 | `max.poll.records`를 줄이거나 처리 시간 단축 |
| 책갈피 7일 뒤 삭제 | 7일 넘게 멈춘 그룹은 다시 켜면 `auto.offset.reset` 위치에서 시작 | 장기 정지 그룹은 재시작 전 위치 확인 |
| `classic`과 `consumer` 방식 혼용 | 한 그룹에 섞이면 classic 규칙으로 동작하며 이점이 사라짐 | 그룹 단위로 한 방식으로 통일. 4.3 클라이언트 기본은 아직 classic |
| share group은 순서 보장 없음 | 같은 key 레코드가 다른 일꾼에게 동시에 갈 수 있음 | 순서가 중요하면 소비자 그룹 사용 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| lag이 계속 늘어남 | 파티션별 lag(한 파티션만인가), 소비자 처리 시간, 소비자 수 ≤ 파티션 수인가 |
| 같은 레코드가 두 번 처리됨 | 재조정·재시작 직후인가. commit 시점과 처리 시점 순서 |
| 새 그룹이 아무것도 안 읽음 | `auto.offset.reset=latest`(기본)라 새로 오는 것만 기다리는 중. 처음부터면 `earliest` 또는 `--from-beginning` |
| 재조정이 계속 반복됨 | `max.poll.interval.ms` 초과 로그, 소비자가 재시작을 반복하는지, `--describe --members` |
| `--reset-offsets` 거절 | `--describe --state`로 활성 멤버 확인 후 모두 종료 |
| 그룹 상태가 `Reconciling`에서 안 바뀜 | 파티션을 내놓아야 하는 소비자가 처리에 막혀 있는지 |
| 소비자가 갑자기 죽고 broker도 같이 죽음 (이 실습) | 컨테이너 안에서 직접 실행하면서 `KAFKA_HEAP_OPTS="-Xms32m -Xmx128m"`을 빠뜨려 컨테이너 메모리(1GiB)를 넘김. `lab_up`으로 broker 재기동 |

## 확인 문제

1. 파티션 6개 토픽을 읽는 그룹에 소비자가 8명 있습니다. 몇 명이 일하나요? 처리량을 더 올리려면 무엇을 바꿔야 하나요?
2. 소비자가 offset 100~149를 가져가 처리하던 중 offset 130에서 프로세스가 죽었습니다. 자동 commit으로 마지막에 저장된 책갈피가 100이었다면, 다음 소비자는 어디서부터 읽나요? 무엇이 두 번 처리되나요?
3. 같은 토픽을 "결제 정산"팀과 "알림 발송"팀이 각각 모든 레코드를 받아야 합니다. 그룹을 어떻게 나누나요?
4. 이미지 변환 작업 큐가 있습니다. 작업마다 1초~2분이 걸리고 순서는 상관없습니다. 소비자 그룹과 share group 중 무엇이 맞나요?

<details><summary>답 보기</summary>

1. 6명입니다. 2명은 담당 파티션이 없어 놉니다. 처리량을 올리려면 파티션 수를 늘리거나 소비자 하나의 처리 속도를 높여야 합니다.
2. 책갈피 100부터 다시 읽습니다. 100~129는 이미 처리했지만 다시 처리됩니다(최소 한 번). 처리 로직이 멱등해야 하는 이유입니다.
3. 서로 다른 `group.id`를 씁니다(예: `settlement`, `notification`). 그룹마다 책갈피가 따로라 둘 다 모든 레코드를 받습니다.
4. share group입니다. 순서가 필요 없고 처리 시간이 들쭉날쭉하면, 파티션에 묶이지 않고 레코드 단위로 한가한 일꾼에게 나눠 주는 편이 낫습니다. 파티션 수보다 일꾼을 많이 둘 수도 있습니다.

</details>

---

[← 03 복제·ISR](03-replication-isr.md) · [학습 순서](../learning-path.md) · [다음: 05 트랜잭션 →](05-transactions.md)
