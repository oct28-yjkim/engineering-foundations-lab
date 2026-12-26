# Kafka 벤치마크 재현 LAB — 처리량-지연 곡선과 OpenMessaging Benchmark

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 메시지 크기와 제공 부하 → 처리량이 늘 때의 지연 시간

1. **Skydive에 요청** “이 문서에서 ‘메시지 크기와 제공 부하’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 작은 데이터로 정답을 먼저 확인하세요. 같은 환경에서 조건 하나만 바꿔 여러 번 측정하고 단위와 반복 범위를 적으세요.
3. **결과 확인** **처리량이 늘 때의 지연 시간**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[Kafka 코스](../README.md) · [벤치마크 지도](../../../databases/benchmarks/README.md) · [결과 읽는 법과 함정](../../../databases/benchmarks/reading-results.md) · [OpenMessaging Benchmark](https://openmessaging.cloud/docs/benchmarks/)

**한 줄 요약:** 메시징 시스템 비교의 표준 프레임워크는 **OpenMessaging Benchmark(OMB)**입니다. 정해진 속도로 메시지를 보내면서 발행 지연과 종단 간 지연의 분위수를 기록합니다. OMB는 클라우드에 워커 서버를 따로 띄우는 구조라, 이 LAB은 Kafka에 들어 있는 `kafka-producer-perf-test`·`kafka-consumer-perf-test`로 **같은 개념(목표 속도별 지연 곡선, 포화점, acks의 비용)**을 3노드 로컬 클러스터에서 잽니다.

이 LAB을 마치면:

- 목표 처리량을 단계적으로 올려 지연이 꺾이는 **포화점**을 찾습니다.
- "최대 처리량"(`--throughput -1`) 측정의 지연이 왜 의미가 없는지 설명합니다.
- `acks=all`과 `acks=1`의 처리량 차이를 재고, 그 대가를 말합니다.
- OMB 워크로드 YAML을 읽고 로컬 측정과 무엇이 다른지 압니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 목표 처리량(`--throughput`) | 컨베이어 벨트 속도 | 초당 보낼 메시지 수. 도구가 이 속도를 넘지 않게 조절 (open loop에 가까움) |
| `--throughput -1` | 벨트 최고 속도 | 제한 없이 최대한 빨리 보냄 |
| 포화점 | 벨트가 밀리기 시작하는 속도 | 목표 속도를 더 올려도 실제 처리량이 안 늘고 지연만 느는 지점 |
| 발행 지연 | 택배 접수 확인까지 | `send()`부터 broker 응답(acks)까지 |
| 종단 간(e2e) 지연 | 택배 도착까지 | 발행부터 소비자(consumer)가 받기까지. OMB가 따로 기록 |
| `acks=all` | 모든 창고에 도착 확인 | ISR 전체 복제 후 응답 |

## 2. 구조

**그림 0-1. 물리 구조: perf-test 클라이언트와 3노드 클러스터**

```mermaid
flowchart TB
    PT["kafka-producer-perf-test<br/>(kafka-1 컨테이너 안)"] -- "1KB × N, 목표 속도" --> T["토픽 bench<br/>파티션 6 · RF 3 · min.insync 2"]
    T --> B1["kafka-1"] & B2["kafka-2"] & B3["kafka-3"]
    CT["kafka-consumer-perf-test"] --> T
```

[3노드 Compose](../compose.cluster.yaml)(Kafka 4.3.1, KRaft)를 씁니다. 세 broker가 같은 PC에 있어 복제 왕복이 거의 0이고, 디스크·CPU를 공유합니다.

## 3. LAB

### LAB 1. 준비

```bash
docker compose -f streaming/kafka/compose.cluster.yaml up -d --wait
kx() { docker compose -f streaming/kafka/compose.cluster.yaml exec -T kafka-1 bash -c \
  'export PATH=/opt/kafka/bin:$PATH KAFKA_HEAP_OPTS="-Xms32m -Xmx256m"; B=kafka-1:19092,kafka-2:19092,kafka-3:19092; '"$*"; }
kx 'kafka-topics.sh --bootstrap-server $B --create --topic bench --partitions 6 --replication-factor 3 --config min.insync.replicas=2'
```

`kx`는 kafka-1 컨테이너 안에서 명령을 실행하는 함수입니다. CLI가 broker 힙 설정을 물려받아 컨테이너가 OOM되는 것을 막으려고 `KAFKA_HEAP_OPTS`를 작게 줍니다([00 강의](../lessons/00-overview-first-message.md)와 같은 설정).

### LAB 2. 목표 처리량별 지연 (acks=all)

각 단계를 20초씩 보냅니다(메시지 1KB).

```bash
for r in 5000 10000 20000 35000; do
  echo "== target=$r msg/s"
  kx "kafka-producer-perf-test.sh --topic bench --num-records $((r*20)) --record-size 1024 --throughput $r \
      --bootstrap-server \$B --command-property acks=all linger.ms=5 2>&1 | tail -1"
done
```

예상 출력(4 vCPU, 요약):

| 목표 | 실제 처리량 | 평균 | p50 | p95 | p99 | p99.9 |
| --- | --- | --- | --- | --- | --- | --- |
| 5,000 | 4,995 | 2.96ms | 3 | 6 | 11 | 19 |
| 10,000 | 9,982 | 4.36ms | 2 | 16 | 56 | 74 |
| 20,000 | 19,985 | 5.58ms | 1 | 24 | 75 | 149 |
| 35,000 | 34,976 | 20.15ms | 2 | 159 | 263 | 318 |

p50은 1~3ms로 거의 그대로인데 **p95·p99가 먼저 커집니다.** 3.5만 msg/s(약 34MB/s)에서 p95가 159ms로 뛰었습니다. 이 환경의 실용 한계는 2만~3.5만 사이입니다. 평균만 보면 2만까지 "5ms대로 괜찮다"고 착각합니다.

### LAB 3. 포화점 넘기기와 "최대 처리량"의 함정

```bash
for r in 50000 100000 -1; do
  echo "== target=$r"
  kx "kafka-producer-perf-test.sh --topic bench --num-records 300000 --record-size 1024 --throughput $r \
      --bootstrap-server \$B --command-property acks=all linger.ms=5 2>&1 | tail -1"
done
```

```text
== target=50000
300000 records sent, 47619.047619 records/sec (46.50 MB/sec), 498.22 ms avg latency, 795.00 ms max latency, 467 ms 50th, 679 ms 95th, 761 ms 99th, 784 ms 99.9th.
== target=100000
300000 records sent, 62539.086929 records/sec (61.07 MB/sec), 408.55 ms avg latency, 870.00 ms max latency, 396 ms 50th, 661 ms 95th, 845 ms 99th, 864 ms 99.9th.
== target=-1
300000 records sent, 51715.221514 records/sec (50.50 MB/sec), 528.27 ms avg latency, 1620.00 ms max latency, 402 ms 50th, 1375 ms 95th, 1567 ms 99th, 1606 ms 99.9th.
```

목표 10만에서도 실제는 5~6만에서 멈췄고, **p50이 400ms대**가 됐습니다. 포화 상태에서 생산자(producer) 안의 버퍼(`buffer.memory`)에 메시지가 줄을 서고, 그 대기 시간이 지연에 들어간 것입니다. 벤더 자료의 "최대 처리량 X MB/s"는 이런 지연을 같이 적지 않으면 운영에 쓸 수 없는 숫자입니다. OMB가 **고정 속도**로 돌리고 그 속도에서의 지연을 보고하는 이유입니다. [결과 읽는 법 4절](../../../databases/benchmarks/reading-results.md#4-closed-loop와-coordinated-omission)

### LAB 4. acks=1과 비교

```bash
kx "kafka-producer-perf-test.sh --topic bench --num-records 300000 --record-size 1024 --throughput -1 \
    --bootstrap-server \$B --command-property acks=1 linger.ms=5 2>&1 | tail -1"
```

```text
300000 records sent, 84293.340826 records/sec (82.32 MB/sec), 303.69 ms avg latency, 473.00 ms max latency, 299 ms 50th, 419 ms 95th, 452 ms 99th, 469 ms 99.9th.
```

`acks=all` 최대 51,715 → `acks=1` 84,293 msg/s(+63%). 팔로워 2개의 복제를 기다리지 않기 때문입니다. 대가는 리더가 응답 직후 죽으면 팔로워에 없는 메시지를 잃는 것입니다([03 복제·ISR](../lessons/03-replication-isr.md)). 같은 PC 안이라 네트워크 왕복은 거의 0인데도 차이가 컸던 것은, 복제가 broker의 CPU·디스크 쓰기를 3배로 늘리기 때문입니다(세 broker가 같은 호스트를 공유).

### LAB 5. 소비 처리량

```bash
kx 'kafka-consumer-perf-test.sh --bootstrap-server $B --topic bench --messages 1000000 --group perf-$RANDOM 2>&1 | tail -2'
```

```text
start.time, end.time, data.consumed.in.MB, MB.sec, data.consumed.in.nMsg, nMsg.sec, rebalance.time.ms, fetch.time.ms, fetch.MB.sec, fetch.nMsg.sec
2026-12-06 07:28:36:875, 2026-12-06 07:28:40:477, 976.8799, 271.2049, 1000325, 277713.7701, 1081, 2521, 387.4970, 396796.9060
```

소비는 27.8만 msg/s(271MB/s)로 생산보다 몇 배 빠릅니다. 이미 쓰여 OS 페이지 캐시에 있는 로그를 순차로 읽기 때문입니다. `rebalance.time.ms` 1,081ms는 그룹 합류 시간으로, 짧은 측정에서는 처리량을 낮게 보이게 합니다(`fetch.MB.sec` 387이 실제 읽기 속도).

### LAB 6. 워밍업 확인 (선택)

토픽을 새로 만든 직후 첫 측정과 두 번째 측정을 비교합니다. 이 저장소 작성 환경에서 목표 1만 msg/s의 p95가 **첫 측정 191ms → 두 번째 16ms**였습니다. 첫 측정에는 메타데이터 조회, 커넥션 수립, 배치 크기 적응이 들어갑니다. OMB 워크로드도 `warmupDurationMinutes`를 둡니다.

### LAB 7. 정리

```bash
docker compose -f streaming/kafka/compose.cluster.yaml down -v
```

## 4. 공식 경로: OpenMessaging Benchmark

이 저장소 작성 환경에서는 Maven 빌드와 워커 배포가 필요해 **실행하지 않았습니다.** [OMB 문서](https://openmessaging.cloud/docs/benchmarks/)와 [저장소](https://github.com/openmessaging/benchmark) 기준 순서입니다.

1. 빌드: `git clone https://github.com/openmessaging/benchmark && cd benchmark && mvn clean install -DskipTests` (Java 17+, Maven).
2. 배포: `driver-kafka/deploy/`의 Terraform + Ansible로 AWS에 broker·워커 인스턴스를 만듭니다(비용 발생, 인스턴스 유형·시간에 따라 수~수십 달러). 로컬에서는 워커를 `bin/benchmark-worker`로 띄우고 `driver-kafka/kafka.yaml`의 bootstrap 주소를 로컬 클러스터로 바꿔 작은 규모로 돌릴 수 있습니다.
3. 실행: `bin/benchmark --drivers driver-kafka/kafka.yaml workloads/1-topic-16-partitions-1kb.yaml`
4. 결과 JSON의 `publishLatency*`·`endToEndLatency*` 분위수와 `publishRate`를 봅니다.

워크로드 YAML의 핵심 필드:

| 필드 | 의미 | 이 LAB의 대응 |
| --- | --- | --- |
| `topics`, `partitionsPerTopic` | 토픽·파티션 수 | 토픽 1, 파티션 6 |
| `messageSize` | 메시지 크기 | `--record-size 1024` |
| `producerRate` | 고정 발행 속도 | `--throughput` |
| `subscriptionsPerTopic`, `consumerPerSubscription` | 소비 그룹 구성 | LAB 5 |
| `testDurationMinutes`, `warmupDurationMinutes` | 측정·워밍업 시간 | 20초, 수동 워밍업 |

**OMB 결과를 읽을 때:** 벤더(Confluent, StreamNative, Redpanda 등)가 각자 OMB로 낸 비교 글이 많습니다. 드라이버 설정(`acks`, `linger.ms`, fsync 여부), 인스턴스·디스크 종류, 메시지 크기와 파티션 수가 글마다 다르므로 [결과 읽는 법 2절](../../../databases/benchmarks/reading-results.md#2-공식-결과를-읽는-순서)의 순서로 확인합니다.

## 5. 제약사항

| 제약 | 영향 |
| --- | --- |
| 3 broker가 한 호스트 | 복제 네트워크 비용 없음, CPU·디스크 공유. 실제 클러스터와 병목 위치가 다름 |
| 생산자가 broker 컨테이너 안 | 클라이언트 CPU가 broker와 경쟁 |
| 종단 간 지연 미측정 | perf-test는 발행 지연만. e2e는 OMB나 `kafka-e2e-latency.sh` (`org.apache.kafka.tools.EndToEndLatency`) |
| 측정 20초 | 로그 세그먼트 롤·정리 같은 장기 효과는 안 보임 |

## 6. 문제 해결

| 증상 | 원인·조치 |
| --- | --- |
| perf-test 도중 컨테이너 재시작(OOM) | `KAFKA_HEAP_OPTS`가 빠짐 → `kx` 함수 사용 |
| `NOT_ENOUGH_REPLICAS` | broker 하나가 내려가 ISR이 `min.insync.replicas`(2)보다 적음. `docker compose ... ps` |
| `TopicExistsException` | 이전 LAB의 토픽이 남음. 무시하거나 `kafka-topics.sh --delete --topic bench` |
| 처리량이 측정마다 크게 다름 | 측정 시간을 늘리고 3회 반복해 중앙값, 다른 컨테이너 부하 확인 |

## 7. 확인 문제

1. LAB 2에서 2만과 3.5만의 평균 지연은 5.6ms와 20ms인데 p95는 24ms와 159ms입니다. 용량 계획에 어느 값을 써야 하나요?
2. `--throughput -1`로 잰 51,715 msg/s를 "이 클러스터의 처리 능력"이라고 보고하면 무엇이 빠졌나요?
3. 같은 PC 안이라 네트워크 지연이 없는데도 `acks=1`이 63% 빨랐습니다. 이유는?

<details>
<summary>답</summary>

1. 서비스의 지연 목표(SLO)가 정한 분위수. 보통 p99 기준이며 평균은 꼬리를 숨깁니다.
2. 그 속도에서의 지연(p50 402ms, p99 1,567ms). 포화 상태라 대기열이 쌓인 숫자이며, 지연 목표를 지키는 처리량은 훨씬 낮습니다.
3. 복제가 세 broker의 쓰기·CPU 일을 3배로 늘리고, 세 broker가 같은 호스트 자원을 나눠 쓰기 때문입니다.

</details>
