# 06. KRaft controller 딥다이브 — 클러스터의 "장부"를 누가, 어떻게 지키나

[← 05 트랜잭션](05-transactions.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·장애 훈련 →](07-operations.md)

[용어 사전](../glossary.md#운영) · [공식 문서: KRaft](https://kafka.apache.org/documentation/#kraft) · [KIP-500](https://cwiki.apache.org/confluence/display/KAFKA/KIP-500%3A+Replace+ZooKeeper+with+a+Self-Managed+Metadata+Quorum) · [KIP-595 Raft](https://cwiki.apache.org/confluence/display/KAFKA/KIP-595%3A+A+Raft+Protocol+for+the+Metadata+Quorum)

기존 메시지는 읽히는데 새 토픽은 만들어지지 않을 수 있습니다. 토픽과 파티션 정보를 관리하는 컨트롤러가 세 대라면 그중 두 대 이상이 변경에 동의해야 새 설정이 확정되기 때문입니다.

이 강의를 마치면:

- `kafka-metadata-quorum.sh`로 controller 리더, epoch, 복제 지연을 읽습니다.
- 토픽을 만들 때 메타데이터 로그에 어떤 레코드가 쓰이는지 직접 봅니다.
- controller 리더를 멈추고 새 리더가 뽑히는 것을 확인합니다.
- 과반수를 잃었을 때 무엇이 되고 무엇이 안 되는지 재현합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 메타데이터 | 도서관 목록 카드 | 어떤 토픽과 파티션이 있고 어느 브로커가 각 파티션의 리더인지 등 클러스터를 관리하는 데 필요한 정보 |
| `__cluster_metadata` | 목록 변경 일지 | 토픽 생성이나 리더 변경 같은 사건을 순서대로 기록한 전용 로그 |
| Controller | 일지 담당 사서 | 클러스터의 구성과 파티션 리더 등 메타데이터를 관리하는 역할. `process.roles`에서 `controller`로 지정합니다. |
| Voter | 투표권 있는 사서 | Raft 과반수 계산에 들어가는 controller. 이 환경은 3대 |
| Active controller (리더) | 일지 쓰는 사서 | voter 중 리더 하나만 일지를 씀 |
| Quorum (과반수) | 의결 정족수 | 3대 중 2대. 이만큼 받아 적어야 변경 확정 |
| Epoch | 임기 번호 | 리더가 바뀔 때마다 1씩 증가. 옛 리더의 요청을 구별 |
| High watermark | 확정선 | 과반수가 받아 적은 마지막 위치 |
| Snapshot | 목록 카드 사진 | 일지 전체를 다시 읽지 않도록 찍어 두는 상태 사진 (`.checkpoint` 파일) |
| Combined mode | 사서가 대출 창구도 겸함 | 한 프로세스가 broker와 controller를 같이 맡음 (이 실습 환경) |
| metadata.version | 일지 양식 버전 | 클러스터 전체가 쓰는 메타데이터 형식 버전. 업그레이드 마지막 단계에 올림 |

## 2. 구조

**그림 6-1. 논리 구조: controller quorum·메타데이터 로그·broker 역할**

```mermaid
flowchart TB
    subgraph Quorum["Controller quorum (voter 3대)"]
        C1["kafka-1<br/>controller<br/>리더 (epoch 10)"]
        C2["kafka-2<br/>controller<br/>팔로워"]
        C3["kafka-3<br/>controller<br/>팔로워"]
        C2 -- "Fetch" --> C1
        C3 -- "Fetch" --> C1
    end
    LOG[("__cluster_metadata<br/>TOPIC_RECORD, PARTITION_RECORD,<br/>PARTITION_CHANGE_RECORD, ...")]
    C1 --- LOG
    subgraph Brokers["Broker 역할"]
        B1["kafka-1 broker"]; B2["kafka-2 broker"]; B3["kafka-3 broker"]
    end
    B1 & B2 & B3 -- "메타데이터 Fetch +<br/>하트비트(2초)" --> C1
    ADMIN["kafka-topics.sh"] -- "CreateTopics<br/>(broker가 controller로 전달)" --> B2
```

**그림 6-2. 물리 구조: combined 모드 컨테이너 하나의 두 역할과 디렉터리**

```mermaid
flowchart TB
    subgraph K1["컨테이너 kafka-1 (JVM 하나)"]
        BR["broker 역할<br/>리스너 9092 · 19092"]
        CT["controller 역할<br/>리스너 9093"]
    end
    subgraph DISK["볼륨 kafka-1-data (/var/lib/kafka/data)"]
        ML[("metadata/__cluster_metadata-0<br/>메타데이터 로그 + 스냅샷 .checkpoint")]
        DL[("logs/orders-0 …<br/>데이터 로그")]
    end
    CT -- "Raft 로그 쓰기" --> ML
    BR -. "메타데이터 읽기" .-> ML
    BR --> DL
    CT <-. "9093으로 다른 voter와 Fetch" .-> OTHER["kafka-2 · kafka-3 controller"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class BR,CT proc
    class ML,DL store
    class OTHER ext
```

| 구성 요소 | 하는 일 |
| --- | --- |
| Active controller | 관리 요청(토픽 생성, ISR 변경, broker 등록)을 받아 레코드로 만들어 메타데이터 로그에 추가 |
| 팔로워 controller | 리더 로그를 복제. 리더가 2초(`controller.quorum.fetch.timeout.ms`) 동안 응답이 없으면 선거 시작 |
| Broker | 메타데이터 로그를 받아 자기 메모리의 목록을 갱신. 2초마다 하트비트, 9초(`broker.session.timeout.ms`) 끊기면 fenced(리더 자격 박탈) |
| `meta.properties` | 노드의 cluster.id, node.id, 디렉터리 ID. 포맷할 때 생성 |
| `quorum-state` | 이 노드가 아는 현재 리더와 epoch, 투표 기록 |

ZooKeeper 시절과 달리 메타데이터 저장소가 Kafka 자신의 로그입니다. Kafka 4.0부터 ZooKeeper 모드는 없어졌습니다.

## 3. 동작 흐름

### 3-1. 토픽 하나가 만들어지는 과정

**그림 6-3. 동작 흐름: 토픽 하나가 만들어지는 과정**

```mermaid
sequenceDiagram
    autonumber
    participant A as kafka-topics.sh
    participant B as 아무 broker
    participant L as Active controller
    participant F as 팔로워 controller
    participant BR as 모든 broker
    A->>B: CreateTopics(kraft-demo, 2 파티션, RF 3)
    B->>L: 요청 전달
    L->>L: 배치 계산, TOPIC_RECORD + PARTITION_RECORD×2 추가
    L->>F: 팔로워가 Fetch로 복제
    F-->>L: 받아 적음 (과반수 도달)
    L->>L: high watermark 전진 = 확정
    L-->>B: 성공
    B-->>A: Created topic kraft-demo.
    BR->>L: 메타데이터 Fetch → 새 파티션 생성, 리더는 쓰기 받기 시작
```

### 3-2. 리더 controller가 죽을 때

**그림 6-4. 동작 흐름: 리더 controller가 죽을 때**

```mermaid
sequenceDiagram
    autonumber
    participant C1 as kafka-1 (리더, epoch 10)
    participant C2 as kafka-2
    participant C3 as kafka-3
    Note over C1: 정지
    C2->>C2: 2초간 리더 응답 없음 → 후보(epoch 11)
    C2->>C3: Vote 요청 (내 로그가 최신인가?)
    C3-->>C2: 찬성
    C2->>C2: 2표 = 과반수 → 리더
    C2->>C3: 새 epoch로 복제 재개
    Note over C2,C3: 보통 2~3초 안에 끝남
```

투표는 **로그가 가장 최신인 후보**에게만 갑니다. 그래서 확정된 메타데이터는 새 리더에도 반드시 있습니다.

### 3-3. 과반수를 잃으면

| 남은 voter | 메타데이터 변경 | 기존 데이터 읽기·쓰기 |
| --- | --- | --- |
| 3대 | 정상 | 정상 |
| 2대 | 정상 (리더 재선출 후) | 정상. 단 그 broker에 있던 리더는 다른 broker로 이동 |
| 1대 | **멈춤**. 토픽 생성·리더 변경·ISR 변경이 확정되지 않음 | 살아 있는 리더 파티션은 읽기 가능. `acks=all`은 min ISR(2) 미달로 실패 |

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 명령·설정 |
| --- | --- | --- |
| quorum 상태 | 리더, epoch, HW, voter 목록 | `kafka-metadata-quorum.sh describe --status` |
| 복제 상태 | voter별 로그 끝과 지연 | `kafka-metadata-quorum.sh describe --replication` |
| 메타데이터 로그 읽기 | 레코드를 JSON으로 | `kafka-dump-log.sh --cluster-metadata-decoder --files ...` |
| 오프라인 탐색 | 스냅샷을 파일 시스템처럼 탐색 | `kafka-metadata-shell.sh --snapshot ...` (노드를 멈춘 뒤) |
| 기능 버전 | metadata.version 등 클러스터 기능 수준 | `kafka-features.sh describe / upgrade` |
| 스토리지 포맷 | 새 노드 디렉터리 초기화 | `kafka-storage.sh format --cluster-id ...` (컨테이너 이미지는 자동) |
| voter 추가·제거 | 동적 quorum (kraft.version 1) | `kafka-metadata-quorum.sh add-controller / remove-controller` |
| 스냅샷 주기 | 20MiB 또는 1시간마다 | `metadata.log.max.record.bytes.between.snapshots`, `metadata.log.max.snapshot.interval.ms` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　컨트롤러 구성과 메타데이터 변경 → 결정된 리더와 반영된 상태

1. **Skydive에 요청** “이 실습에서 ‘컨트롤러 구성과 메타데이터 변경’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. quorum 상태 읽기’입니다.
3. **결과 확인** **결정된 리더와 반영된 상태**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** voter 3대 클러스터에서 controller 2대가 동시에 죽었습니다. 기존 토픽에 acks=1로 쓰기, 새 토픽 만들기, 파티션 리더 변경은 각각 어떻게 되나요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

이 강의는 노드를 멈추므로 어느 노드에서 명령을 실행할지 매번 정합니다. `env.sh`의 `kx 노드번호 명령`을 씁니다. `kx 2 kafka-topics.sh ...`는 kafka-2 컨테이너 안에서 실행되므로, kafka-1이 멈춘 동안에도 다른 노드에 요청할 수 있습니다.

```bash
source streaming/kafka/labs/env.sh
lab_up
```

### LAB 6-1. quorum 상태 읽기

```bash
kx 1 kafka-metadata-quorum.sh --bootstrap-server kafka-1:19092 describe --status
kx 1 kafka-metadata-quorum.sh --bootstrap-server kafka-1:19092 describe --replication
kx 1 cat /var/lib/kafka/data/metadata/meta.properties
kx 1 cat /var/lib/kafka/data/metadata/__cluster_metadata-0/quorum-state; echo
```

예상 출력 (리더 번호, epoch, offset은 환경마다 다름):

<!-- lab: expect -->
```text
ClusterId:              5L6g3nShT-eMCtK--X86sw
LeaderId:               1
LeaderEpoch:            1
HighWatermark:          1523
MaxFollowerLag:         0
MaxFollowerLagTimeMs:   0
CurrentVoters:          [{"id": 1, "endpoints": ["CONTROLLER://kafka-1:9093"]}, {"id": 2, "endpoints": ["CONTROLLER://kafka-2:9093"]}, {"id": 3, "endpoints": ["CONTROLLER://kafka-3:9093"]}]
CurrentObservers:       []
NodeId	DirectoryId           	LogEndOffset	Lag	LastFetchTimestamp	LastCaughtUpTimestamp	Status
1     	AAAAAAAAAAAAAAAAAAAAAA	1528        	0  	1796545668084     	1796545668084        	Leader
2     	AAAAAAAAAAAAAAAAAAAAAA	1528        	0  	1796545667761     	1796545667761        	Follower
3     	AAAAAAAAAAAAAAAAAAAAAA	1528        	0  	1796545667761     	1796545667761        	Follower
cluster.id=5L6g3nShT-eMCtK--X86sw
node.id=1
version=1
{"clusterId":"","leaderId":1,"leaderEpoch":1,"votedId":-1,"appliedOffset":0,"currentVoters":[{"voterId":1},{"voterId":2},{"voterId":3}],"data_version":0}
```

| 칸 | 읽는 법 |
| --- | --- |
| LeaderId / LeaderEpoch | 지금 리더 controller와 임기 번호. epoch가 자주 오르면 리더가 자주 바뀌는 것 |
| HighWatermark | 과반수가 받아 적은 메타데이터 위치. 계속 올라감(0.5초마다 NO_OP 레코드) |
| Lag | 리더보다 뒤처진 레코드 수. 정상은 0 근처 |
| CurrentObservers | broker 전용 노드(투표권 없음). combined mode라 비어 있음 |

### LAB 6-2. 토픽 생성이 메타데이터 로그에 남는 모습

```bash
kx 1 kafka-topics.sh --bootstrap-server kafka-1:19092 --create --topic kraft-demo --partitions 2 --replication-factor 3
kx 1 kafka-dump-log.sh --cluster-metadata-decoder \
  --files /var/lib/kafka/data/metadata/__cluster_metadata-0/00000000000000000000.log \
  | grep -A2 '"name":"kraft-demo"' | sed 's/.*payload: //'
```

출력 예시(ID와 배치는 다름):

```text
Created topic kraft-demo.
{"type":"TOPIC_RECORD","version":0,"data":{"name":"kraft-demo","topicId":"PY-4YAvOTZaNaA218rBTKw"}}
{"type":"PARTITION_RECORD","version":2,"data":{"partitionId":0,"topicId":"PY-4YAvOTZaNaA218rBTKw","replicas":[2,3,1],"isr":[2,3,1],...,"leader":2,"leaderEpoch":0,...}}
{"type":"PARTITION_RECORD","version":2,"data":{"partitionId":1,"topicId":"PY-4YAvOTZaNaA218rBTKw","replicas":[3,1,2],"isr":[3,1,2],...,"leader":3,"leaderEpoch":0,...}}
```

`--describe`로 보던 Replicas·Isr·Leader가 바로 이 레코드에서 나옵니다. 어떤 종류의 레코드가 많은지도 셉니다.

```bash
kx 1 kafka-dump-log.sh --cluster-metadata-decoder \
  --files /var/lib/kafka/data/metadata/__cluster_metadata-0/00000000000000000000.log \
  | grep -oE '"type":"[A-Z_]+"' | sort | uniq -c | sort -rn | head -6
```

출력 예시(개수는 클러스터를 띄운 시간과 실습량에 따라 다름):

```text
   8119 "type":"NO_OP_RECORD"
   1943 "type":"PARTITION_CHANGE_RECORD"
    192 "type":"PARTITION_RECORD"
     34 "type":"BROKER_REGISTRATION_CHANGE_RECORD"
     25 "type":"TOPIC_RECORD"
     20 "type":"CONFIG_RECORD"
```

| 레코드 | 언제 쓰이나 |
| --- | --- |
| NO_OP_RECORD | 0.5초마다. 리더가 살아 있고 HW가 움직인다는 신호 |
| PARTITION_CHANGE_RECORD | ISR·리더 변경. 03 강의에서 broker를 멈출 때 대량 발생 |
| TOPIC_RECORD / PARTITION_RECORD | 토픽 생성 |
| BROKER_REGISTRATION_CHANGE_RECORD | broker fenced/unfenced 전환 |
| CONFIG_RECORD | `kafka-configs.sh --alter` |

### LAB 6-3. 리더 controller 멈추기

현재 리더를 찾아 그 노드를 멈춥니다. 남은 두 노드 번호를 `S1`, `S2`에 담아 둡니다.

```bash
LEADER=$(kx 1 kafka-metadata-quorum.sh --bootstrap-server kafka-1:19092 describe --status | awk '/^LeaderId/ {print $2}')
set -- $(echo 1 2 3 | tr ' ' '\n' | grep -vx "$LEADER"); S1=$1; S2=$2
echo "리더: kafka-$LEADER / 남는 노드: kafka-$S1, kafka-$S2"
$KC stop kafka-$LEADER
sleep 5
kx $S1 kafka-metadata-quorum.sh --bootstrap-server kafka-$S1:19092 describe --status | grep -E '^(LeaderId|LeaderEpoch)'
kx $S1 kafka-topics.sh --bootstrap-server kafka-$S1:19092 --create --topic after-failover --partitions 1 --replication-factor 2
```

예상 출력:

<!-- lab: expect -->
```text
리더: kafka-1 / 남는 노드: kafka-2, kafka-3
LeaderId:               2
LeaderEpoch:            2
Created topic after-failover.
```

epoch가 1 올랐고 새 리더에서 토픽 생성이 바로 됩니다. 남은 노드 로그에서 선거 과정을 볼 수 있습니다.

```bash
$KC logs kafka-$S1 --since 2m | grep RaftManager | grep -E 'Prospective|Candidate|Leader\(' | cut -c1-160
```

`Transitioning to Prospective state due to fetch timeout` → `CandidateState(... epoch=11 ...)` → `Leader(...)` 순서가 보이고, 첫 줄과 마지막 줄 시각 차이는 보통 수십 ms입니다. 리더가 멈춘 뒤 2초(fetch timeout)를 기다린 다음 선거가 시작됩니다.

### LAB 6-4. 과반수 잃기

남은 두 노드 중 하나를 더 멈춥니다. voter가 1대만 남습니다.

```bash
$KC stop kafka-$S2
timeout 30 $KC exec -T -e KAFKA_HEAP_OPTS="-Xms32m -Xmx128m" kafka-$S1 /opt/kafka/bin/kafka-topics.sh \
  --bootstrap-server kafka-$S1:19092 --create --topic no-quorum --partitions 1 --replication-factor 1
echo "exit=$?"
kx $S1 kafka-topics.sh --bootstrap-server kafka-$S1:19092 --list | grep -E 'kraft-demo|after-failover|no-quorum'
```

예상 출력:

<!-- lab: expect -->
```text

exit=124
after-failover
kraft-demo
```

토픽 생성은 30초 동안 응답이 없어 `timeout`이 끊었습니다(exit 124). 과반수가 없어 확정할 수 없기 때문입니다. 반면 `--list`는 broker가 이미 가진 목록으로 답하므로 됩니다. 이 상태에서 `acks=all` 쓰기는 ISR이 1이라 `NotEnoughReplicasException`으로 실패합니다([03 강의](03-replication-isr.md)).

### LAB 6-5. 복구와 "시간 초과 ≠ 실패"

멈춘 노드를 하나 다시 켜서 과반수를 되찾습니다.

```bash
$KC start kafka-$S2
sleep 15
kx $S1 kafka-metadata-quorum.sh --bootstrap-server kafka-$S1:19092 describe --replication > /tmp/kq.txt
cat /tmp/kq.txt
# 행 순서는 실행마다 다르므로 "로그 끝(LogEndOffset)이 -1이면 멈춤"으로 요약해 정렬
awk 'NR>1 {print "node", ($3 == -1 ? "멈춤" : "따라잡음"), $NF}' /tmp/kq.txt | LC_ALL=C sort
kx $S1 kafka-topics.sh --bootstrap-server kafka-$S1:19092 --list | grep -E 'kraft-demo|after-failover|no-quorum'
```

예상 출력(요약 3줄과 토픽 목록):

<!-- lab: expect -->
```text
node 따라잡음 Follower
node 따라잡음 Leader
node 멈춤 Follower
after-failover
kraft-demo
```

출력 예시(`describe --replication` 원문, 노드 번호와 행 순서는 실행마다 다름):

```text
NodeId	DirectoryId           	LogEndOffset	Lag 	LastFetchTimestamp	LastCaughtUpTimestamp	Status
2     	AAAAAAAAAAAAAAAAAAAAAA	2113        	0   	1796545743178     	1796545743178        	Leader
1     	AAAAAAAAAAAAAAAAAAAAAA	-1          	2114	-1                	-1                   	Follower
3     	AAAAAAAAAAAAAAAAAAAAAA	2113        	0   	1796545742922     	1796545742922        	Follower
after-failover
kraft-demo
no-quorum
```

다시 켠 노드는 로그 끝이 리더와 같아져(따라잡음) Follower가 되고, 아직 꺼진 노드는 로그 끝을 모르므로 `-1`입니다.

**`no-quorum` 토픽이 생겨 있습니다.** 클라이언트는 시간 초과로 포기했지만 요청은 controller에 남아 있다가 과반수가 돌아오자 확정됐습니다. 운영에서 관리 명령이 시간 초과로 끝나면 "실패했다"고 단정하지 말고 상태를 다시 조회한 뒤 재시도합니다. (요청이 언제 버려지는지는 타이밍에 따라 달라서, 실행에 따라 `no-quorum`이 없을 수도 있습니다.)

마지막 노드도 켜고 따라잡는지 봅니다.

```bash
$KC start kafka-$LEADER
sleep 20
kx 1 kafka-metadata-quorum.sh --bootstrap-server kafka-1:19092 describe --replication
kx 1 kafka-features.sh --bootstrap-server kafka-1:19092 describe | awk '{print $2, $8}'
```

예상 출력:

<!-- lab: expect -->
```text
NodeId	DirectoryId           	LogEndOffset	Lag	LastFetchTimestamp	LastCaughtUpTimestamp	Status
2     	AAAAAAAAAAAAAAAAAAAAAA	2328        	0  	1796545767969     	1796545767969        	Leader
1     	AAAAAAAAAAAAAAAAAAAAAA	2328        	0  	1796545767947     	1796545767947        	Follower
3     	AAAAAAAAAAAAAAAAAAAAAA	2328        	0  	1796545767947     	1796545767947        	Follower
eligible.leader.replicas.version 1
group.version 1
kraft.version 0
metadata.version 4.3-IV0
share.version 1
streams.version 1
transaction.version 2
```

세 voter의 Lag이 0이면 복구 완료입니다. 리더는 원래 노드로 돌아가지 않아도 정상입니다. `kraft.version 0`은 voter 목록을 설정 파일(`controller.quorum.voters`)로 고정한 방식이라는 뜻이며, 이 방식에서는 `add-controller`로 voter를 바꿀 수 없습니다.

### 정리

```bash
kx 1 kafka-topics.sh --bootstrap-server kafka-1:19092 --delete --topic kraft-demo
kx 1 kafka-topics.sh --bootstrap-server kafka-1:19092 --delete --topic after-failover
kx 1 kafka-topics.sh --bootstrap-server kafka-1:19092 --delete --topic no-quorum
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| voter 3대는 1대 장애까지만 | 2대가 동시에 죽으면 메타데이터 변경 정지 | 큰 클러스터는 voter 5대(2대 장애 허용). voter는 홀수로 |
| combined mode는 실습·소규모용 | broker 부하가 controller 응답을 늦춰 선거가 흔들릴 수 있음 | 운영은 controller 전용 노드 3대 + broker 노드 분리 |
| 시간 초과는 실패가 아님 | LAB 6-5처럼 나중에 반영될 수 있음 | 재시도 전에 상태 조회. 생성 명령은 이미 있으면 무시하는 방식으로 |
| 리더 이동 중 수 초 공백 | 그동안 관리 요청과 ISR 변경이 대기 | 클라이언트 재시도 기본값 유지 |
| `kraft.version 0`은 voter 고정 | voter 교체 시 전체 설정 변경과 순차 재시작 필요 | 새 클러스터는 `kafka-storage.sh format --standalone` / `--initial-controllers`로 동적 quorum(kraft.version 1) 구성 |
| metadata.version은 되돌리기 어려움 | 올린 뒤 낮추면 메타데이터 손실 가능 | 모든 노드 업그레이드와 안정화 확인 후 마지막에 `kafka-features.sh upgrade` |
| 메타데이터 디렉터리를 잃으면 노드 재구성 | 과반수가 동시에 잃으면 클러스터 복구가 매우 어려움 | `metadata.log.dir`를 안정적인 디스크에, 노드 간 디스크 장애 분리 |
| `kafka-metadata-shell.sh`는 실행 중 사용 불가 | 디렉터리 잠금 오류 | 실행 중에는 `kafka-dump-log.sh --cluster-metadata-decoder` 사용 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 토픽 생성·설정 변경이 멈춤 | `describe --replication`에서 살아 있는 voter 수, Lag이 큰 voter |
| LeaderEpoch가 계속 오름 | controller 간 네트워크 지연, GC 정지, 디스크 지연 (fetch timeout 2초를 넘는지) |
| broker가 `isFenced: true` | `kafka-broker-api-versions.sh`로 확인. broker 하트비트가 controller에 닿는지, 9초 세션 초과 |
| 새 노드가 시작하자마자 종료 | `meta.properties`의 cluster.id가 다른 클러스터 것인지 |
| voter 하나의 Lag이 줄지 않음 | 그 노드 디스크·로그 오류. 너무 뒤처졌으면 스냅샷을 받아 따라잡는 중인지 로그 확인 |

## 확인 문제

1. voter 3대 클러스터에서 controller 2대가 동시에 죽었습니다. 기존 토픽에 `acks=1`로 쓰기, 새 토픽 만들기, 파티션 리더 변경은 각각 어떻게 되나요?
2. LAB 6-4에서 `--list`는 되는데 `--create`는 안 된 이유는 무엇인가요?
3. 관리 스크립트가 토픽 생성 중 시간 초과로 실패했습니다. 바로 같은 명령을 재시도해도 될까요?
4. voter를 4대로 늘리면 3대보다 장애에 강해지나요?

<details><summary>답 보기</summary>

1. `acks=1`은 살아 있는 리더 파티션에 한해 됩니다. 새 토픽 생성과 리더 변경은 메타데이터 변경이라 과반수가 돌아올 때까지 확정되지 않습니다. 죽은 노드가 리더였던 파티션은 새 리더를 뽑지 못해 쓸 수 없습니다.
2. `--list`는 broker가 이미 받아 둔 메타데이터로 답합니다. `--create`는 새 레코드를 과반수가 받아 적어야 확정되는데 voter가 1대뿐이었습니다.
3. 먼저 `--describe`로 토픽이 생겼는지 확인합니다. 요청이 나중에 반영됐을 수 있습니다(LAB 6-5). 재시도할 때는 `--if-not-exists`를 붙여 이미 있으면 무시하게 합니다.
4. 아닙니다. 4대의 과반수는 3대라 여전히 1대 장애만 견딥니다. 2대 장애를 견디려면 5대가 필요합니다.

</details>

---

[← 05 트랜잭션](05-transactions.md) · [학습 순서](../learning-path.md) · [다음: 07 운영·장애 훈련 →](07-operations.md)
