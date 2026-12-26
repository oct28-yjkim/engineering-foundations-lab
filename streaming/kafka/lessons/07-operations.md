# 07. 운영·장애 훈련 — 매일 보는 점검표와 자주 하는 작업 네 가지

[← 06 KRaft controller](06-kraft-controller.md) · [학습 순서](../learning-path.md) · [심화 과정 →](../advanced/README.md)

[용어 사전](../glossary.md#운영) · [공식 문서: Operations](https://kafka.apache.org/documentation/#operations) · [Monitoring](https://kafka.apache.org/documentation/#monitoring)

메시지 처리가 밀렸을 때는 먼저 해당 파티션에 새 메시지를 쓸 수 있는지 확인합니다. 리더와 복제본 상태를 살핀 뒤 소비자가 어디까지 읽었는지 비교하면 지연이 생긴 구간을 좁힐 수 있습니다.

이 강의를 마치면:

- 클러스터 건강 점검을 한 번에 실행하고 결과를 읽습니다.
- 소비자 lag이 쌓인 그룹에서 어느 파티션이 문제인지 찾습니다.
- broker를 하나씩 재시작하면서 복제가 다 돌아온 뒤에 다음 broker로 넘어갑니다.
- 파티션 복제본을 다른 broker로 옮기고(재배치) 복제 속도를 제한합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Under-replicated partition (URP) | 사본이 모자란 장부 | 동기화된 복제본 수가 설정한 복제본 수보다 적은 파티션 |
| Under-min-ISR | 쓰기 금지된 장부 | 동기화된 복제본 수가 `min.insync.replicas`보다 적어 `acks=all` 쓰기가 실패하는 상태 |
| Unavailable / offline partition | 담당자 없는 장부 | 리더가 없어 정상적으로 읽거나 쓸 수 없는 파티션 |
| Rolling restart | 한 명씩 교대 | broker를 하나씩 재시작해 서비스 중단 없이 설정·버전 변경 |
| Controlled shutdown | 인수인계 후 퇴근 | 정상 종료 시 자기 리더 파티션을 미리 다른 broker로 넘김 |
| Preferred leader election | 원래 담당자에게 돌려주기 | Replicas 목록 첫 broker를 다시 리더로 |
| Partition reassignment | 장부 보관 위치 이동 | 파티션 복제본을 다른 broker로 옮김 |
| Throttle | 이삿짐 차 속도 제한 | 재배치 복제 트래픽 상한(바이트/초) |
| Runbook | 장애 대응 순서표 | 증상별로 무엇을 어떤 순서로 볼지 적어 둔 문서 |

## 2. 구조 — 무엇을 지켜보나

**그림 7-1. 논리 구조: 건강 신호와 판단**

```mermaid
flowchart LR
    subgraph Signals["건강 신호"]
        Q["controller quorum<br/>voter lag"]
        F["broker 등록<br/>isFenced"]
        U["URP · under-min-ISR<br/>· unavailable"]
        L["소비자 lag<br/>(그룹·파티션별)"]
        D["디스크 사용량<br/>(파티션별 크기)"]
    end
    Q & F & U --> H{"health 함수"}
    L --> H
    D --> H
    H -->|"모두 0·정상"| OK["정상"]
    H -->|"하나라도 이상"| RB["Runbook (7절)"]
```

**그림 7-2. 물리 구조: 순차 재시작 대상과 관측 위치**

```mermaid
flowchart TB
    OP["운영자 셸<br/>health 함수"] -- "docker exec + CLI" --> K1
    subgraph CL["3노드 클러스터"]
        K1["kafka-1"]
        K2["kafka-2"]
        K3["kafka-3"]
    end
    K1 --- V1[("kafka-1-data<br/>디스크 사용량")]
    K2 --- V2[("kafka-2-data")]
    K3 --- V3[("kafka-3-data")]
    OP -. "한 대씩 restart<br/>URP 0 확인 후 다음 대" .-> K2
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class OP ext
    class K1,K2,K3 proc
    class V1,V2,V3 store
```

| 신호 | 확인 명령 | 정상 |
| --- | --- | --- |
| controller 복제 | `kafka-metadata-quorum.sh describe --replication` | voter 3대, Lag 0 근처 |
| broker 상태 | `kafka-broker-api-versions.sh` | 모든 broker `isFenced: false` |
| 복제 부족 | `kafka-topics.sh --describe --under-replicated-partitions` | 출력 없음 |
| 쓰기 거절 위험 | `--under-min-isr-partitions` | 출력 없음 |
| 리더 없음 | `--unavailable-partitions` | 출력 없음 |
| 소비자 지연 | `kafka-consumer-groups.sh --describe --group G` | LAG이 늘어나지 않음 |
| 디스크 | `kafka-log-dirs.sh --describe` | 파티션 크기 증가가 보존 정책 안에서 멈춤 |

운영에서는 같은 값을 JMX 지표(`UnderReplicatedPartitions`, `UnderMinIsrPartitionCount`, `OfflinePartitionsCount`, `ActiveControllerCount` 등)로 모니터링 시스템에 모읍니다. 이 강의는 CLI로 같은 값을 직접 봅니다.

## 3. 동작 흐름 — 순차 재시작

**그림 7-3. 동작 흐름: 순차 재시작**

```mermaid
sequenceDiagram
    autonumber
    participant Op as 운영자
    participant B3 as kafka-3
    participant C as Controller
    participant B12 as kafka-1, kafka-2
    Op->>B3: 정지 (SIGTERM)
    B3->>C: Controlled shutdown 요청
    C->>B12: kafka-3가 리더인 파티션의 리더를 이동
    C->>C: kafka-3를 ISR에서 제외
    B3-->>Op: 종료
    Op->>B3: 시작
    B3->>B12: 리더에게서 빠진 데이터 복제 (Fetch)
    B12->>C: kafka-3가 따라잡음 → ISR 복귀
    Op->>Op: URP = 0 확인 후 다음 broker
```

**URP가 0이 되기 전에 다음 broker를 내리면** 복제본이 2개 빠진 파티션이 생겨 `acks=all` 쓰기가 멈춥니다. 순차 재시작의 핵심 규칙은 이것 하나입니다.

## 4. 기능 한눈에

| 작업 | 명령 | 언제 |
| --- | --- | --- |
| 건강 점검 | 아래 `health` 함수 | 매일, 변경 전후, 장애 의심 시 |
| lag 진단 | `kafka-consumer-groups.sh --describe` | 처리 지연 알림 |
| 파티션 크기 | `kafka-log-dirs.sh --describe --topic-list T` | 디스크 경보, 보존 정책 점검 |
| 순차 재시작 | `docker compose restart` 또는 서비스 재시작 + URP 대기 | 설정 변경, 버전 업그레이드, OS 패치 |
| 리더 되돌리기 | `kafka-leader-election.sh --election-type preferred` | 재시작 후 리더 쏠림 |
| 파티션 이동 | `kafka-reassign-partitions.sh --generate / --execute / --verify` | broker 추가·제거, 디스크 불균형 |
| 설정 변경 | `kafka-configs.sh --alter` | 보존 기간, 토픽 설정 (재시작 없이) |
| 클라이언트 쿼터 | `kafka-configs.sh --alter --entity-type clients --add-config producer_byte_rate=...` | 특정 클라이언트가 대역폭 독점 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　장애가 시작된 시점의 처리 속도 → 복구 뒤 지연량과 누락·중복 여부

1. **Skydive에 요청** “이 실습에서 ‘장애가 시작된 시점의 처리 속도’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. 건강 점검 함수’입니다.
3. **결과 확인** **복구 뒤 지연량과 누락·중복 여부**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 순차 재시작 중 kafka-2를 재시작하고 10초 뒤 URP가 아직 5개 남아 있습니다. kafka-1을 바로 재시작하면 무슨 일이 생기나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 10 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

06 강의처럼 `env.sh`의 `kx 노드번호 명령`으로 노드를 골라 실행합니다. broker를 하나씩 재시작하므로, 재시작하지 않는 노드에 요청해야 합니다.

```bash
source streaming/kafka/labs/env.sh
lab_up
```

### LAB 7-1. 건강 점검 함수

```bash
health() {  # 사용법: health [요청할 노드번호, 기본 1]
  local n=${1:-1}
  echo "[quorum]";  kx $n kafka-metadata-quorum.sh --bootstrap-server $B describe --replication | awk 'NR>1 {print "  node", $1, $NF, "lag="$4}'
  echo "[brokers]"; kx $n kafka-broker-api-versions.sh --bootstrap-server $B 2>/dev/null | grep -oE '^kafka-[0-9]:19092 \(id: [0-9]+ rack: [^ ]+ isFenced: [a-z]+\)' | sed 's/^/  /'
  echo "[under-replicated]"; kx $n kafka-topics.sh --bootstrap-server $B --describe --under-replicated-partitions | sed 's/^/  /' | head -5
  echo "[under-min-isr]";    kx $n kafka-topics.sh --bootstrap-server $B --describe --under-min-isr-partitions | sed 's/^/  /' | head -5
  echo "[unavailable]";      kx $n kafka-topics.sh --bootstrap-server $B --describe --unavailable-partitions | sed 's/^/  /' | head -5
}
health
```

예상 출력 (건강한 상태):

<!-- lab: expect -->
```text
[quorum]
  node 2 Leader lag=0
  node 1 Follower lag=0
  node 3 Follower lag=0
[brokers]
  kafka-2:19092 (id: 2 rack: null isFenced: false)
  kafka-1:19092 (id: 1 rack: null isFenced: false)
  kafka-3:19092 (id: 3 rack: null isFenced: false)
[under-replicated]
[under-min-isr]
[unavailable]
```

아래 세 칸이 비어 있으면 정상입니다. broker 하나를 멈춘 채(`$KC stop kafka-3`) 다시 `health 1`을 실행하면 `[under-replicated]`에 파티션이 나오고 quorum에서 node 3의 lag이 커집니다. 확인했으면 `$KC start kafka-3`로 되돌립니다.

### LAB 7-2. lag이 쌓인 그룹 진단

초당 3,000건으로 3만 건을 쓰고, 소비자는 3,000건만 처리하고 멈춘 상황을 만듭니다.

```bash
kx 1 kafka-topics.sh --bootstrap-server $B --create --topic clicks --partitions 3 --replication-factor 3
kx 1 kafka-producer-perf-test.sh --topic clicks --num-records 30000 --throughput 3000 --record-size 200 --bootstrap-server $B | tail -1
kx 1 kafka-console-consumer.sh --bootstrap-server $B --topic clicks --group dashboard --from-beginning --max-messages 3000 > /dev/null 2>&1
kx 1 kafka-consumer-groups.sh --bootstrap-server $B --describe --group dashboard | awk 'NR>1 && NF {print $3, $4, $5, $6}'
```

출력 예시(파티션별 개수는 조금 다름):

```text
30000 records sent, 2996.404315 records/sec (0.57 MB/sec), 15.45 ms avg latency, ...
PARTITION CURRENT-OFFSET LOG-END-OFFSET LAG
0 0 9703 9703
1 3000 10295 7295
2 0 10002 10002
```

lag 합계는 27,000입니다. 진단 순서는 다음과 같습니다.

1. **활성 멤버가 있나?** `--describe --state`의 `#MEMBERS`. 0이면 소비자가 죽어 있음 → 애플리케이션부터.
2. **한 파티션만 큰가, 전부 큰가?** 하나만 크면 그 파티션의 뜨거운 key 또는 그 담당 소비자 문제. 전부 크면 처리 속도 부족.
3. **lag이 늘고 있나, 줄고 있나?** 1분 간격으로 두 번 보고 비교. 줄고 있으면 따라잡는 중.
4. **늘고 있다면**: 소비자 수 < 파티션 수면 소비자 추가, 이미 같으면 처리 로직 최적화 또는 파티션 증가.

디스크에서 얼마나 차지하는지도 봅니다.

```bash
kx 1 kafka-log-dirs.sh --bootstrap-server $B --describe --topic-list clicks | grep '^{' \
  | jq -r '.brokers[] | .broker as $b | .logDirs[].partitions[] | "broker \($b) \(.partition) size=\(.size)"'
```

출력 예시:

```text
broker 1 clicks-2 size=2120772
broker 1 clicks-1 size=2183370
broker 1 clicks-0 size=2057136
broker 2 clicks-2 size=2120772
...
```

RF=3이라 같은 파티션이 세 broker에 같은 크기로 있습니다. 쓰기 1바이트가 디스크 3바이트를 쓴다는 뜻입니다. 호스트에 `jq`가 없으면 Ubuntu `sudo apt-get install -y jq`, Amazon Linux `sudo dnf install -y jq`.

### LAB 7-3. 순차 재시작과 리더 되돌리기

broker를 3 → 2 → 1 순서로 재시작합니다. 각 재시작 뒤 URP가 0이 될 때까지 기다리고 다음으로 넘어갑니다.

```bash
wait_urp_zero() {  # 사용법: wait_urp_zero 요청할노드
  local start=$(date +%s)
  until [ -z "$(kx $1 kafka-topics.sh --bootstrap-server $B --describe --under-replicated-partitions 2>/dev/null)" ]; do sleep 3; done
  echo "  under-replicated 0 (기다린 시간 $(( $(date +%s) - start ))초)"
}
for n in 3 2 1; do
  q=$(( n == 1 ? 2 : 1 ))   # 재시작하지 않는 노드에 요청
  echo "kafka-$n 재시작"
  $KC restart kafka-$n > /dev/null 2>&1
  wait_urp_zero $q
done
kx 1 kafka-topics.sh --bootstrap-server $B --describe --topic clicks | awk '/Partition:/ {print $4, $6, $8, $10}'
```

출력 예시:

```text
kafka-3 재시작
  under-replicated 0 (기다린 시간 12초)
kafka-2 재시작
  under-replicated 0 (기다린 시간 12초)
kafka-1 재시작
  under-replicated 0 (기다린 시간 7초)
0 3 2,3,1 1,2,3
1 3 3,1,2 1,2,3
2 2 1,2,3 1,2,3
```

마지막 표는 `파티션 리더 Replicas Isr`입니다. 파티션 0은 Replicas 첫 번째가 2인데 리더가 3입니다. 마지막에 재시작한 broker가 리더를 넘겨준 뒤 되찾지 못했기 때문입니다. 자동 복귀(`auto.leader.rebalance.enable`)는 최대 5분 뒤에 일어나므로 바로 되돌립니다.

```bash
kx 1 kafka-leader-election.sh --bootstrap-server $B --election-type preferred --all-topic-partitions | cut -c1-110
kx 1 kafka-topics.sh --bootstrap-server $B --describe --topic clicks | awk '/Partition:/ {print $4, $6, $8}'
```

출력 예시:

```text
Successfully completed leader election (PREFERRED) for partitions keytest-2, __share_group_state-44, __con
0 2 2,3,1
1 3 3,1,2
2 1 1,2,3
```

이제 모든 파티션의 리더가 Replicas 첫 번째와 같습니다. `--all-topic-partitions`는 리더가 쏠린 모든 파티션을 한 번에 되돌리고, 이미 제자리인 파티션은 건드리지 않습니다. 한 파티션만 하려면 `--topic clicks --partition 0`처럼 둘 다 지정합니다(`--topic`만 주면 오류). 출력의 파티션 목록은 환경마다 다릅니다.

### LAB 7-4. 파티션 이동 — broker 하나를 비우기

broker 3을 장비 교체로 빼야 한다고 가정합니다. RF=2 토픽을 만들고 데이터를 넣은 뒤, 모든 복제본을 broker 1, 2로 옮깁니다.

```bash
kx 1 kafka-topics.sh --bootstrap-server $B --create --topic moves --partitions 3 --replication-factor 2
kx 1 kafka-producer-perf-test.sh --topic moves --num-records 20000 --throughput -1 --record-size 500 --bootstrap-server $B | tail -1
kx 1 kafka-topics.sh --bootstrap-server $B --describe --topic moves | awk '/Partition:/ {print $4, $8}'
```

출력 예시(`파티션 Replicas`):

```text
0 1,2
1 2,3
2 3,1
```

1단계, 이동 계획 만들기. 옮길 토픽 목록을 컨테이너에 넣고 `--generate`로 broker 1, 2만 쓰는 배치를 제안받습니다.

```bash
echo '{"topics":[{"topic":"moves"}],"version":1}' | kx 1 bash -c 'cat > /tmp/moves-topics.json'
kx 1 kafka-reassign-partitions.sh --bootstrap-server $B --topics-to-move-json-file /tmp/moves-topics.json \
  --broker-list 1,2 --generate | tee /tmp/moves-generate.txt
sed -n '/Proposed/{n;p}' /tmp/moves-generate.txt > /tmp/moves-plan.json
sed -n '/Current/{n;p}' /tmp/moves-generate.txt > /tmp/moves-rollback.json
```

출력 예시:

```text
Current partition replica assignment
{"version":1,"partitions":[{"topic":"moves","partition":0,"replicas":[1,2],...},{"topic":"moves","partition":1,"replicas":[2,3],...},{"topic":"moves","partition":2,"replicas":[3,1],...}]}
Proposed partition reassignment configuration
{"version":1,"partitions":[{"topic":"moves","partition":0,"replicas":[2,1],"log_dirs":["any","any"]},{"topic":"moves","partition":1,"replicas":[1,2],...},{"topic":"moves","partition":2,"replicas":[2,1],...}]}
```

`Current`는 되돌릴 때 쓰므로 `/tmp/moves-rollback.json`에 저장했습니다.

2단계, 속도 제한(초당 1MB)을 걸고 실행합니다.

```bash
kx 1 bash -c 'cat > /tmp/moves-plan.json' < /tmp/moves-plan.json
kx 1 kafka-reassign-partitions.sh --bootstrap-server $B --reassignment-json-file /tmp/moves-plan.json --execute --throttle 1000000
kx 1 kafka-reassign-partitions.sh --bootstrap-server $B --reassignment-json-file /tmp/moves-plan.json --verify
```

출력 예시:

```text
...
The inter-broker throttle limit was set to 1000000 B/s
Successfully started partition reassignments for moves-0,moves-1,moves-2
Status of partition reassignment:
Reassignment of partition moves-0 is completed.
Reassignment of partition moves-1 is still in progress.
Reassignment of partition moves-2 is still in progress.
```

파티션 0은 이미 broker 1, 2에 있었으므로 바로 끝났고, 1과 2는 데이터를 복사하는 중입니다.

3단계, 끝날 때까지 `--verify`를 반복합니다. **완료 후 `--verify`가 속도 제한을 해제**하므로 반드시 마지막에 한 번 더 실행합니다.

```bash
sleep 15
kx 1 kafka-reassign-partitions.sh --bootstrap-server $B --reassignment-json-file /tmp/moves-plan.json --verify
kx 1 kafka-topics.sh --bootstrap-server $B --describe --topic moves | awk '/Partition:/ {print $4, $6, $8, $10}'
```

출력 예시:

```text
Status of partition reassignment:
Reassignment of partition moves-0 is completed.
Reassignment of partition moves-1 is completed.
Reassignment of partition moves-2 is completed.
Clearing broker-level throttles on brokers 1,2,3
Clearing topic-level throttles on topic moves
0 1 2,1 1,2
1 2 1,2 1,2
2 2 2,1 1,2
```

broker 3에는 `moves`의 복제본이 하나도 없습니다. 실제 broker 제거 때는 모든 토픽에 같은 작업을 한 뒤 broker를 내리고, `kafka-cluster.sh unregister --id 3`으로 등록을 지웁니다.

### 정리

```bash
kx 1 kafka-topics.sh --bootstrap-server $B --delete --topic clicks
kx 1 kafka-topics.sh --bootstrap-server $B --delete --topic moves
kx 1 kafka-consumer-groups.sh --bootstrap-server $B --delete --group dashboard
```

실습을 모두 마쳤다면 클러스터와 데이터를 지웁니다. `lab_down`은 컨테이너와 볼륨(저장된 모든 토픽)까지 지우고 남은 개수를 출력합니다.

<!-- lab: skip reason="러너는 lab_check 다음에 lab_down을 따로 실행" -->
```bash
lab_down
```

마지막 줄이 `남은 Kafka LAB 컨테이너·볼륨: 0`이면 모두 지워진 것입니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| URP 0 전에 다음 재시작 | 복제본 2개가 빠진 파티션에서 `acks=all` 실패 | 재시작마다 URP 0 대기 (LAB 7-3 함수) |
| 강제 종료(`kill -9`)는 controlled shutdown 없음 | 리더 이동이 세션 만료(9초)까지 늦어지고 재시작 시 로그 복구 시간 증가 | 정상 종료 신호와 충분한 `stop_grace_period` |
| 재배치는 복사 트래픽을 만든다 | 제한 없이 하면 서비스 트래픽과 디스크를 잡아먹음 | `--throttle`로 상한, 한 번에 몇 토픽씩 |
| `--verify`를 안 하면 throttle이 남음 | 이후 정상 복제까지 느려짐 | 완료 후 `--verify` 한 번 더 |
| 파티션 수는 늘리기만 가능 | 늘리면 key → 파티션 매핑이 바뀌어 순서 보장 깨짐 | 처음부터 여유 있게, 늘릴 땐 소비자 영향 검토 |
| lag 숫자만으로는 원인 불명 | 멈춤·느림·쏠림이 같은 숫자로 보임 | 멤버 수, 파티션별 분포, 시간에 따른 추세를 함께 |
| CLI 점검은 순간값 | 짧은 장애를 놓침 | JMX 지표를 모니터링 시스템에 수집하고 알림 |
| `down -v`는 되돌릴 수 없음 | 실습 데이터 전부 삭제 | 실습 환경에서만 사용 |

## 7. 문제 해결 (Runbook)

| 증상 | 1차 확인 | 다음 조치 |
| --- | --- | --- |
| URP가 생김 | `health`에서 어느 broker의 복제본이 빠졌는지 (`--describe`의 Isr) | 그 broker가 살아 있나 → 디스크·네트워크·GC 로그. 살아 있고 따라잡는 중이면 대기 |
| under-min-ISR | 같은 파티션이 URP에도 있는지 | broker 복구가 최우선. 급하면 영향 클라이언트에 알림 ([03](03-replication-isr.md)) |
| unavailable 파티션 | 복제본을 가진 broker가 모두 죽었나 | 그 broker들 복구. unclean 선출은 데이터 유실을 감수할 때만 |
| controller voter lag 증가 | 그 노드의 디스크·CPU | 06 강의 문제 해결 표 |
| broker `isFenced: true` | 하트비트 실패(네트워크, 장기 GC) | broker 로그, controller 접속 확인 |
| 소비자 lag 증가 | LAB 7-2 진단 순서 | 소비자 추가·최적화·파티션 증가 |
| 특정 broker만 바쁨 | 리더 분포 (`--describe`), 파티션 크기 분포 | preferred 선출, 재배치 |
| 디스크 거의 참 | `kafka-log-dirs.sh`로 큰 파티션 | 보존 기간(`retention.ms`)·크기(`retention.bytes`) 조정, 재배치, 디스크 증설 |
| 재배치가 안 끝남 | `--verify`, throttle 값, 대상 broker 상태 | throttle 상향, 필요하면 `--cancel` 후 `moves-rollback.json`으로 원복 |

## 확인 문제

1. 순차 재시작 중 kafka-2를 재시작하고 10초 뒤 URP가 아직 5개 남아 있습니다. kafka-1을 바로 재시작하면 무슨 일이 생기나요?
2. 그룹 lag이 파티션 0에서만 50만이고 나머지는 0입니다. 소비자를 2배로 늘리면 해결될까요?
3. 재배치 작업을 시작하고 `--verify`를 한 번도 실행하지 않았습니다. 무슨 문제가 남나요?
4. 건강 점검의 `[under-replicated]`는 비어 있는데 사용자가 쓰기가 느리다고 합니다. 다음으로 무엇을 보나요?

<details><summary>답 보기</summary>

1. kafka-2 복제본이 아직 ISR에 없는 파티션에서 kafka-1까지 빠지면 ISR이 1개가 됩니다. min ISR 2 미만이라 그 파티션의 `acks=all` 쓰기가 실패합니다.
2. 아닙니다. 파티션 0은 그룹 안에서 한 소비자만 읽습니다. 그 파티션에 데이터가 몰리는 key가 있는지, 그 소비자가 느린지를 봐야 합니다.
3. 재배치는 끝나도 broker·토픽에 걸린 복제 속도 제한이 남아, 이후 broker 복구나 정상 복제가 느려집니다.
4. 리더 분포(특정 broker 쏠림), 생산자(producer) 쪽 지연 지표(`request-latency`), 디스크·네트워크 사용률, 클라이언트 쿼터에 걸렸는지(throttle-time 지표)를 봅니다.

</details>

---

[← 06 KRaft controller](06-kraft-controller.md) · [학습 순서](../learning-path.md) · [심화 과정 →](../advanced/README.md)
