# 02. 생산자(producer) 딥다이브 — 어디로, 얼마나 모아서, 몇 곳에 저장되면 성공인가

[← 01 Topic·Partition·로그](01-topic-partition-log.md) · [학습 순서](../learning-path.md) · [다음: 03 복제·ISR →](03-replication-isr.md)

[용어 사전](../glossary.md#생산자) · [공식 문서: Producer Configs](https://kafka.apache.org/43/configuration/producer-configs/)

생산자가 `send()`를 호출한 시각과 브로커가 저장을 확인해 주는 시각은 다릅니다. 생산자는 같은 파티션으로 보낼 메시지를 모아 전송합니다. 한 번에 얼마나 모을지, 어떤 응답까지 기다릴지에 따라 전송 시간이 달라집니다.

이 강의를 마치면:

- key가 파티션을 정하는 방식과, key가 적을 때 생기는 쏠림을 직접 확인합니다.
- `linger.ms`와 압축이 배치 크기와 전송량을 어떻게 바꾸는지 숫자로 비교합니다.
- `acks`, 멱등성(idempotence)이 각각 어떤 실패를 막는지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Partitioner | 우편물 분류기 | 메시지를 보낼 파티션을 고르는 기능. 기본 설정에서는 키가 있으면 그 키의 해시값을 이용합니다. |
| RecordAccumulator | 파티션별 우편 자루 | 전송하기 전 메시지를 파티션별로 모아 두는 메모리 공간. `buffer.memory`의 기본값은 32MB입니다. |
| batch.size | 자루 크기 | 같은 파티션으로 보낼 메시지를 한 묶음에 모으는 크기 기준. 기본값은 16KB입니다. |
| linger.ms | 자루를 더 채우려고 기다리는 시간 | 기본 5ms. 늘리면 배치가 커지고 지연이 조금 늘어남 |
| Sender thread | 집배원 | 배치를 꺼내 리더 broker로 보내는 백그라운드 스레드 |
| acks | 수령 확인 방식 | `0`: 확인 안 함, `1`: 리더만 저장, `all`(기본): ISR 전체 저장 |
| Idempotence | 중복 등기 방지 번호 | 생산자 ID + 파티션별 순번으로 재전송 중복을 broker가 걸러 냄 (기본 켜짐) |
| delivery.timeout.ms | 배달 포기 시한 | 재시도를 포함해 이 시간(기본 2분) 안에 성공 못 하면 실패 처리 |

## 2. 구조

**그림 2-1. 논리 구조: 생산자 안 직렬화·파티션·배치 단계**

```mermaid
flowchart LR
    APP["애플리케이션<br/>producer.send(record)"] --> SER["Serializer<br/>key·value → 바이트"]
    SER --> PART["Partitioner<br/>파티션 결정"]
    PART --> ACC["RecordAccumulator<br/>파티션별 배치"]
    ACC -->|"배치가 차거나<br/>linger.ms 경과"| SND["Sender 스레드<br/>(압축, 리더별 요청 묶기)"]
    SND -->|"Produce 요청"| LDR["리더 broker"]
    LDR -->|"acks 조건 충족 후 응답"| SND
    SND -->|"성공/실패 콜백"| APP
```

**그림 2-2. 물리 구조: 생산자 프로세스의 스레드·메모리와 broker 연결**

```mermaid
flowchart TB
    subgraph APP["애플리케이션 프로세스 (JVM)"]
        MT["호출 스레드<br/>send()"]
        BUF[("RecordAccumulator<br/>buffer.memory 기본 32MiB")]
        SND["Sender I/O 스레드 1개"]
        MT --> BUF --> SND
    end
    SND -- "리더 broker마다 TCP 연결" --> B1["kafka-1"]
    SND --> B2["kafka-2"]
    SND --> B3["kafka-3"]
    SND -. "metadata 요청: 파티션 리더 위치" .-> B1
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class MT,SND proc
    class BUF store
    class B1,B2,B3 ext
```

| 단계 | 핵심 설정 | 기본값 (4.3) |
| --- | --- | --- |
| 직렬화 | `key.serializer`, `value.serializer` | (필수) |
| 파티션 결정 | `partitioner.ignore.keys` | `false` (key가 있으면 key로 결정) |
| 모으기 | `batch.size`, `linger.ms`, `buffer.memory` | 16384, 5, 33554432 |
| 압축 | `compression.type` | `none` |
| 전송·재시도 | `max.in.flight.requests.per.connection`, `retries`, `delivery.timeout.ms` | 5, 사실상 무한, 120000 |
| 확인 | `acks` | `all` |
| 중복 방지 | `enable.idempotence` | `true` |

## 3. 동작 흐름

### 3-1. 정상 전송

**그림 2-3. 동작 흐름: 정상 전송**

```mermaid
sequenceDiagram
    autonumber
    participant A as 애플리케이션
    participant R as Accumulator
    participant S as Sender
    participant L as 리더 broker
    participant F as 팔로워
    A->>R: send(key=user-1)
    Note over R: hash(user-1) % 3 = 2 → 파티션 2 배치에 추가
    A->>R: send(...) 여러 번
    R->>S: 배치 준비 (batch.size 도달 또는 linger.ms 경과)
    S->>L: Produce(파티션 2 배치, producerId=7, seq=0..9)
    L->>L: 순번 확인 후 로그에 추가
    F->>L: Fetch로 복제
    L-->>S: 성공 (acks=all: ISR 모두 복제 후)
    S-->>A: 콜백: offset 정보
```

### 3-2. 재전송과 중복 방지

응답이 네트워크에서 사라지면 생산자는 같은 배치를 다시 보냅니다. 이때 broker는 이미 저장한 배치일 수 있습니다.

| 상황 | 멱등성 끔 | 멱등성 켬 (기본) |
| --- | --- | --- |
| 저장은 됐는데 응답 유실 → 재전송 | **같은 레코드가 두 번 저장** | broker가 (producerId, 순번)을 보고 중복으로 판단, 저장 없이 성공 응답 |
| 배치 1 실패, 배치 2 성공 후 배치 1 재전송 | 순서가 2 → 1로 뒤바뀔 수 있음 | 순번이 맞지 않으면 거절하고 순서대로 다시 보냄 |

멱등성이 막는 것은 **한 생산자 세션 안의 재전송 중복**입니다. 애플리케이션이 재시작해서 같은 데이터를 처음부터 다시 보내는 경우는 막지 못합니다(그건 [05 트랜잭션](05-transactions.md)이나 업무 키 기반 중복 제거의 몫입니다).

## 4. 기능 한눈에

| 하고 싶은 것 | 설정·명령 |
| --- | --- |
| 같은 고객 이벤트를 순서대로 | 고객 ID를 key로 보냄 |
| 처리량 올리기 | `linger.ms` 10~50, `batch.size` 64KB~, `compression.type=lz4` 또는 `zstd` |
| 지연 최소화 | `linger.ms=0` (배치가 작아지고 요청 수가 늘어남) |
| 데이터 유실 최소화 | `acks=all` + 토픽 `min.insync.replicas=2` + replication factor 3 |
| 성능 측정 | `kafka-producer-perf-test.sh ... --print-metrics` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　메시지 키와 전송 대기 설정 → 파티션 쏠림과 배치 크기

1. **Skydive에 요청** “이 실습에서 ‘메시지 키와 전송 대기 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. key가 파티션을 정한다 — 그리고 쏠린다’입니다.
3. **결과 확인** **파티션 쏠림과 배치 크기**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** linger.ms=0에서 100으로 바꾸면 처리량, 지연, 압축률이 각각 어떻게 변하나요?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-message.md#lab-0-1-3대짜리-클러스터-띄우기)처럼 `source streaming/kafka/labs/env.sh`와 `lab_up`을 실행한 터미널에서 시작합니다.

### LAB 2-1. key가 파티션을 정한다 — 그리고 쏠린다

```bash
kafka-topics.sh --bootstrap-server $B --create --topic keytest --partitions 3 --replication-factor 3
for i in 1 2 3 4 5 6 7 8 9; do echo "user-$i|v$i"; done | \
  kafka-console-producer.sh --bootstrap-server $B --topic keytest \
  --reader-property parse.key=true --reader-property key.separator='|'
kafka-console-consumer.sh --bootstrap-server $B --topic keytest --from-beginning \
  --max-messages 9 --timeout-ms 10000 \
  --formatter-property print.key=true --formatter-property print.partition=true | sort
```

예상 출력:

<!-- lab: expect -->
```text
Created topic keytest.
Processed a total of 9 messages
Partition:0	user-8	v8
Partition:1	user-4	v4
Partition:1	user-5	v5
Partition:2	user-1	v1
Partition:2	user-2	v2
Partition:2	user-3	v3
Partition:2	user-6	v6
Partition:2	user-7	v7
Partition:2	user-9	v9
```

- 같은 key는 몇 번을 보내도 같은 파티션에 들어갑니다(해시가 같으므로). 다시 보내서 확인해 봅니다.
- key 9개 중 6개가 2번 파티션에 몰렸습니다. key 종류가 적거나 특정 key에 트래픽이 몰리면 **한 파티션만 바빠지는(hot partition)** 문제가 생깁니다.

### LAB 2-2. linger.ms가 배치를 키운다

같은 속도(초당 5,000건)로 보내면서 `linger.ms`만 바꿔 봅니다.

```bash
for l in 0 100; do
  echo "== linger.ms=$l"
  kafka-producer-perf-test.sh --topic keytest --num-records 20000 --record-size 200 \
    --throughput 5000 --bootstrap-server $B --command-property linger.ms=$l --print-metrics 2>&1 | \
    grep -E 'records sent|batch-size-avg|records-per-request-avg'
done
```

출력 예시(숫자는 환경마다 다름):

```text
== linger.ms=0
20000 records sent, 4996 records/sec, 3.69 ms avg latency ...
producer-metrics:batch-size-avg      : 2545
producer-metrics:records-per-request-avg : 11.8
== linger.ms=100
20000 records sent, 4998 records/sec, 14.35 ms avg latency ...
producer-metrics:batch-size-avg      : 15145
producer-metrics:records-per-request-avg : 72.5
```

기다리는 시간을 늘리니 **배치가 6배 커지고 요청 수가 그만큼 줄었습니다**. 대가로 평균 지연이 수 ms에서 십여 ms로 늘었습니다. 요청 수가 줄면 broker CPU와 네트워크 부담이 줄어듭니다.

> 옵션을 여러 개 줄 때는 `--command-property a=1 b=2`처럼 **한 번에** 적습니다. `--command-property`를 여러 번 쓰면 마지막 것만 적용되는 것을 이 환경에서 확인했습니다.

### LAB 2-3. 압축은 배치 단위로 일어난다

JSON처럼 반복이 많은 데이터를 압축 방식별로 보내 봅니다.

```bash
for i in $(seq 1 200); do
  echo "{\"order_id\":$i,\"user\":\"user-$((i%10))\",\"status\":\"CREATED\",\"amount\":1000}"
done | kx 1 sh -c 'cat > /tmp/orders.json'    # perf-test가 읽을 파일은 컨테이너 안에 만듭니다

for c in none lz4 zstd; do
  echo "== $c"
  kafka-producer-perf-test.sh --topic keytest --num-records 20000 --payload-file /tmp/orders.json \
    --throughput -1 --bootstrap-server $B --command-property linger.ms=20 compression.type=$c \
    --print-metrics 2>&1 | grep -E 'records sent|batch-size-avg|compression-rate-avg'
done
```

출력 예시(실행 결과를 세 줄로 정리, 숫자는 환경마다 다름):

```text
== none   batch-size-avg: 16350   compression-rate-avg: 1.000
== lz4    batch-size-avg:  2625   compression-rate-avg: 0.146
== zstd   batch-size-avg:  1845   compression-rate-avg: 0.098
```

`compression-rate-avg`는 압축 후 크기 / 압축 전 크기입니다. lz4는 약 1/7, zstd는 약 1/10로 줄었습니다. 압축은 **배치 전체를 한 덩어리로** 압축하므로, 배치가 클수록(=`linger.ms`가 클수록) 압축률이 좋아집니다. broker는 압축된 배치를 그대로 저장하고 소비자(consumer)가 풉니다.

### LAB 2-4. acks별 지연 비교

```bash
kafka-topics.sh --bootstrap-server $B --create --topic acks-lab --partitions 1 --replication-factor 3
for a in 0 1 all; do
  echo "acks=$a"
  kafka-producer-perf-test.sh --topic acks-lab --num-records 15000 --record-size 200 \
    --throughput 3000 --bootstrap-server $B \
    --command-property acks=$a linger.ms=0 enable.idempotence=false 2>&1 | tail -1
done
```

한 PC 안의 컨테이너끼리는 네트워크 왕복이 거의 0이라 `acks=1`과 `acks=all`의 차이가 작게 나옵니다(이 환경에서 평균 2~3ms로 비슷했습니다). 실제 서버 사이에서는 `acks=all`이 **팔로워 복제 왕복 시간만큼** 느려집니다. 숫자보다 다음 차이를 기억합니다.

| acks | 성공 응답 시점 | 리더가 응답 직후 죽으면 |
| --- | --- | --- |
| `0` | 보내자마자 (응답 안 기다림) | 저장됐는지조차 모름 |
| `1` | 리더 디스크(페이지 캐시)에 쓴 직후 | 팔로워에 복제 안 된 레코드는 **유실 가능** |
| `all` | ISR 전체가 복제한 후 | ISR 중 하나가 새 리더가 되므로 유실 없음 |

`acks=all`에 `min.insync.replicas`가 더해졌을 때 일어나는 일은 [03 복제·ISR](03-replication-isr.md)에서 broker를 직접 멈춰 가며 봅니다.

### LAB 2-5. 멱등성의 흔적 보기

멱등성을 켠 생산자(기본)와 끈 생산자가 남긴 배치를 비교합니다.

```bash
echo "a|idem-on"  | kafka-console-producer.sh --bootstrap-server $B --topic acks-lab \
  --reader-property parse.key=true --reader-property key.separator='|'
echo "b|idem-off" | kafka-console-producer.sh --bootstrap-server $B --topic acks-lab \
  --reader-property parse.key=true --reader-property key.separator='|' \
  --command-property enable.idempotence=false acks=1
f=$(kx 1 sh -c 'ls /var/lib/kafka/data/logs/acks-lab-0/*.log' | tail -1)
kafka-dump-log.sh --files "$f" | tail -2
```

예상 출력:

<!-- lab: expect -->
```text
count: 1 baseSequence: 0 lastSequence: 0 producerId: 1002 producerEpoch: 0
count: 1 baseSequence: -1 lastSequence: -1 producerId: -1 producerEpoch: -1
```

(앞뒤 칸은 줄였습니다.) 멱등성을 켠 배치는 `producerId: 1002 baseSequence: 0`처럼 번호가 있고, 끈 배치는 `producerId: -1 baseSequence: -1`입니다. broker는 이 번호로 재전송 중복을 걸러 냅니다. 번호가 없으면 걸러 낼 방법이 없습니다.

### 정리

```bash
kafka-topics.sh --bootstrap-server $B --delete --topic keytest
kafka-topics.sh --bootstrap-server $B --delete --topic acks-lab
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 순서는 같은 파티션 안에서만 | key가 다르면 다른 파티션 → 처리 순서 보장 없음 | 순서가 필요한 단위(주문 ID, 고객 ID)를 key로 |
| 파티션 수를 바꾸면 key 매핑이 바뀜 | 같은 key가 예전과 다른 파티션으로 감 → 과도기에 순서 꼬임 | 파티션 증설 전 순서 영향 검토, 필요하면 새 토픽으로 이전 |
| key 쏠림 | 특정 파티션·broker만 과부하, 그 파티션 소비자만 lag 증가 | key 설계 재검토(세분화), 파티션별 처리량 모니터링 |
| `send()` 성공 ≠ 저장 성공 | `send()`는 버퍼에 넣었다는 뜻. 실제 실패는 콜백/Future로 옴 | 콜백에서 오류 처리. `flush()`/`close()` 없이 종료하면 버퍼 속 레코드 유실 |
| 버퍼가 가득 차면 send가 막힘 | `buffer.memory` 초과 시 `max.block.ms`(기본 60초) 동안 대기 후 예외 | broker 장애·느림 감지, 버퍼·타임아웃 조정 |
| 멱등성은 세션 안에서만 | 앱 재시작 후 같은 데이터를 다시 보내면 중복 | 트랜잭션 또는 소비자 쪽 업무 키 중복 제거 |
| 메시지 최대 크기 | 기본 약 1MB(`max.request.size`, broker `message.max.bytes`) 초과 시 거절 | 큰 데이터는 외부 저장소에 두고 주소만 전송 |
| `acks=1`은 유실 가능 | 리더가 복제 전에 죽으면 성공 응답을 받은 레코드가 사라짐 | 유실이 안 되는 데이터는 `acks=all` + `min.insync.replicas=2` |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `TimeoutException: Expiring N record(s)` | broker 도달 가능 여부, 리더 존재 여부(`--describe`), `delivery.timeout.ms` |
| `NotEnoughReplicasException` | ISR 수 < `min.insync.replicas` ([03](03-replication-isr.md)) |
| `RecordTooLargeException` | 메시지 크기, `max.request.size`, `message.max.bytes` |
| 처리량이 안 나옴 | `batch-size-avg`(너무 작으면 linger 늘리기), `records-per-request-avg`, 압축 |
| 특정 파티션만 lag | key 분포 확인 (LAB 2-1 방법) |

## 확인 문제

1. `linger.ms=0`에서 `100`으로 바꾸면 처리량, 지연, 압축률이 각각 어떻게 변하나요?
2. 결제 이벤트를 `acks=1`로 보내고 있습니다. 어떤 상황에서 "성공 응답을 받았는데 데이터가 사라질" 수 있나요?
3. 멱등성 생산자를 쓰는데도 소비자에서 같은 주문이 두 번 보였습니다. 가능한 원인은?

<details><summary>답 보기</summary>

1. 배치가 커져 요청 수가 줄고 처리량·압축률이 좋아집니다. 대신 레코드당 지연이 최대 100ms까지 늘 수 있습니다.
2. 리더가 저장하고 응답한 직후, 팔로워가 복제하기 전에 리더 broker가 죽어서 다른 복제본이 리더가 될 때.
3. 애플리케이션이 재시작하면서 같은 주문을 다시 보냈거나(멱등성 범위 밖), 소비자가 처리 후 offset 커밋 전에 죽어서 다시 읽었을 때([04](04-consumer-group.md)).

</details>

---

[← 01 Topic·Partition·로그](01-topic-partition-log.md) · [학습 순서](../learning-path.md) · [다음: 03 복제·ISR →](03-replication-isr.md)
