# 00. Kafka 한눈에 보기와 첫 메시지

[학습 순서](../learning-path.md) · [다음: 01 Topic·Partition·로그 →](01-topic-partition-log.md)

주문 A부터 D까지 네 건이 들어왔습니다. 배송팀은 바로 처리했고, 매출을 집계하는 프로그램은 그동안 꺼져 있었습니다. 나중에 프로그램을 켰을 때 배송팀이 이미 읽은 주문도 다시 받을 수 있을까요?

Kafka는 주문이 들어왔다는 기록을 정해진 기간이나 용량까지 보관합니다. 누군가 읽어 갔다고 해서 바로 지우지 않으니 배송팀과 집계 프로그램이 같은 기록을 각자의 속도로 읽을 수 있습니다. 다만 **어디부터 읽을지**는 각자 정해야 합니다.

실습에서 주문을 한 번만 보내고 처음부터 읽는 명령을 두 번 실행해 보세요. 두 번 모두 주문 A 옆에 `Offset:0`이 붙습니다. 이 숫자는 해당 기록이 파티션이라는 저장 구역 안에서 몇 번째 위치에 있는지 알려 줍니다. 그다음에는 처음부터 읽으라는 옵션을 빼고 결과를 비교합니다.

[용어 사전](../glossary.md) · [공식 문서: Design](https://kafka.apache.org/43/design/design/)

이 강의를 마치면:

- broker, controller, topic, partition, 생산자, 소비자가 각각 무엇을 하는지 한 장의 그림으로 설명합니다.
- 3대짜리 Kafka 클러스터를 Docker로 띄우고 첫 메시지를 보내고 읽습니다.
- "메시지를 보냈다"부터 "소비자가 읽었다"까지 어떤 일이 일어나는지 순서대로 말합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Record | 장부의 한 줄 | key, value, timestamp, header를 가진 데이터 한 건 |
| Topic | 장부 이름 (`orders`, `payments`) | 같은 종류의 기록을 모으는 논리적 이름 |
| Partition | 장부를 여러 권으로 나눈 것 | 토픽을 나눈 단위. 각 권 안에서만 순서가 보장됨 |
| Offset | 각 권의 줄 번호 | 파티션 안의 위치. 0부터 증가하고 바뀌지 않음 |
| Broker | 장부를 보관하는 사서 | 기록을 디스크에 저장하고 읽기·쓰기 요청을 처리하는 서버 |
| Controller | 도서관 관리 사무소 | 토픽 목록, 파티션 리더, broker 상태 같은 메타데이터를 관리 |
| 생산자 | 기록을 적는 사람 | 레코드를 보내는 클라이언트 |
| 소비자 그룹(consumer group) | 같은 장부를 나눠 읽는 팀 | 팀 안에서 파티션 하나는 한 명만 읽음 |

## 2. 구조: 한 장으로 보기

**그림 0-1. 논리 구조: 생산자·파티션 리더·소비자 그룹 관계**

```mermaid
flowchart LR
    P["생산자<br/>(주문 서비스)"] -->|"orders 토픽에 쓰기"| B1
    P --> B2
    P --> B3
    subgraph Cluster["Kafka 클러스터 (이 강의: 3대)"]
        subgraph B1["kafka-1"]
            C1["controller"]
            L1["orders-2 리더"]
        end
        subgraph B2["kafka-2"]
            C2["controller"]
            L2["orders-0 리더"]
        end
        subgraph B3["kafka-3"]
            C3["controller"]
            L3["orders-1 리더"]
        end
        C1 <-. "Raft 합의<br/>(메타데이터)" .-> C2
        C2 <-.-> C3
    end
    B1 --> G1["소비자 그룹 A<br/>(정산 서비스)"]
    B2 --> G1
    B3 --> G2["소비자 그룹 B<br/>(알림 서비스)"]
    B1 --> G2
```

**그림 0-2. 물리 구조: 이 코스의 3노드 compose 배치**

```mermaid
flowchart TB
    HOST["내 PC (Docker)"]
    subgraph NET["compose 네트워크"]
        K1["컨테이너 kafka-1<br/>broker + controller · node.id 1"]
        K2["컨테이너 kafka-2<br/>node.id 2"]
        K3["컨테이너 kafka-3<br/>node.id 3"]
    end
    K1 --- V1[("볼륨 kafka-1-data")]
    K2 --- V2[("볼륨 kafka-2-data")]
    K3 --- V3[("볼륨 kafka-3-data")]
    HOST -- "docker exec로 CLI 실행" --> K1
    HOST -- "localhost:29092·39092·49092" --> NET
    K1 <-. "controller 9093 (Raft)" .-> K2
    K2 <-. "9093" .-> K3
    K1 <-- "broker 사이 복제 19092" --> K3
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class HOST ext
    class K1,K2,K3 proc
    class V1,V2,V3 store
```

| 구성 | 하는 일 | 이 강의 환경 |
| --- | --- | --- |
| Broker | 파티션 데이터를 디스크에 저장, produce/fetch 요청 처리 | `kafka-1`~`kafka-3` 컨테이너 |
| Controller | 메타데이터(토픽, 파티션 리더, ISR) 결정. 3대가 Raft로 합의 | 같은 컨테이너가 겸임 (combined mode) |
| 생산자 | 레코드를 어느 파티션에 보낼지 정하고 묶어서 전송 | `kafka-console-producer.sh`, `kafka-producer-perf-test.sh` |
| 소비자 | 파티션에서 레코드를 가져가고 어디까지 읽었는지 기록 | `kafka-console-consumer.sh` |

운영 환경에서는 controller 전용 노드 3대와 broker 여러 대를 따로 두는 경우가 많습니다. 학습용으로는 한 노드가 둘 다 맡는 combined mode로 충분합니다.

## 3. 동작 흐름: 메시지 하나의 여행

**그림 0-3. 동작 흐름: 메시지 하나의 여행**

```mermaid
sequenceDiagram
    autonumber
    participant P as 생산자
    participant L as 파티션 리더 broker
    participant F as 팔로워 broker들
    participant C as 소비자
    P->>L: (처음 한 번) 메타데이터 요청: orders 파티션별 리더는?
    P->>P: key를 해시해서 파티션 결정, 배치에 담기
    P->>L: Produce 요청 (배치)
    L->>L: 디스크(segment 파일) 끝에 추가, offset 부여
    F->>L: Fetch (복제)
    L-->>P: acks=all이면 ISR 복제 확인 후 성공 응답
    C->>L: Fetch: orders-2의 offset 0부터 주세요
    L-->>C: high watermark까지의 레코드
    C->>C: 처리 후 "offset 4까지 읽음" 커밋
```

- 생산자는 **리더 broker에게 직접** 보냅니다. 그래서 처음에 메타데이터(누가 리더인지)를 받아 옵니다.
- 레코드는 디스크 파일 끝에 덧붙여지고 번호(offset)를 받습니다. **중간 수정이나 삭제는 없습니다.**
- 소비자는 **복제가 끝난 범위(high watermark)까지만** 읽습니다. 리더에만 있고 아직 복제되지 않은 기록은 보이지 않습니다.
- 읽은 뒤 레코드는 지워지지 않습니다. 보존 기간(기본 7일)이 지나야 지워집니다.

## 4. 기능 한눈에

| 기능 | 대표 명령 | 자세히 |
| --- | --- | --- |
| 토픽 만들기·조회 | `kafka-topics.sh --create`, `--describe` | [01](01-topic-partition-log.md) |
| 메시지 보내기 | `kafka-console-producer.sh` | [02](02-producer.md) |
| 복제 상태 보기 | `kafka-topics.sh --describe` (Leader, Isr 칸) | [03](03-replication-isr.md) |
| 메시지 읽기·그룹 | `kafka-console-consumer.sh`, `kafka-consumer-groups.sh` | [04](04-consumer-group.md) |
| 트랜잭션 | `kafka-transactions.sh` | [05](05-transactions.md) |
| controller 상태 | `kafka-metadata-quorum.sh` | [06](06-kraft-controller.md) |

## 5. LAB

### 준비물

- Docker(Compose v2 포함)가 되는 Ubuntu·Amazon Linux 터미널. Windows는 WSL2 Ubuntu, macOS는 Docker Desktop. 메모리 4GB 이상 여유
- 이 저장소를 clone한 폴더

### LAB 0-1. 3대짜리 클러스터 띄우기

저장소 루트에서 bash로 실행합니다. `env.sh`는 클러스터를 다루는 함수(`lab_up`, `lab_check`, `lab_down`)와 Kafka 명령 함수를 불러옵니다.

```bash
source streaming/kafka/labs/env.sh
lab_up
$KC ps --format '{{.Service}} {{.Health}}'
```

<!-- lab: expect -->
```text
kafka-1 healthy
kafka-2 healthy
kafka-3 healthy
```

`kafka-1`, `kafka-2`, `kafka-3` 세 컨테이너가 `healthy`면 준비가 끝났습니다. 처음에는 이미지를 받느라 몇 분 걸립니다.

**이후 모든 강의의 LAB은 이 상태를 전제로 합니다.** 새 터미널을 열었다면 `source streaming/kafka/labs/env.sh`부터 다시 실행합니다. `env.sh`가 만들어 두는 것은 세 가지입니다.

| 이름 | 하는 일 |
| --- | --- |
| `kafka-topics.sh` 등 `kafka-*.sh` | 같은 이름의 셸 함수. 명령을 `kafka-1` 컨테이너 안에서 실행하므로 호스트에 Java가 없어도 됩니다 |
| `kx 노드번호 명령` | 지정한 컨테이너 안에서 아무 명령이나 실행 (예: `kx 1 ls /var/lib/kafka/data/logs`) |
| `B` | 컨테이너 안에서 쓰는 bootstrap 주소 `kafka-1:19092,kafka-2:19092,kafka-3:19092` |

함수들은 CLI 도구(JVM)의 메모리를 `-Xms32m -Xmx128m`로 작게 잡습니다. 컨테이너 환경변수의 broker용 힙(512MiB)을 CLI가 그대로 물려받으면 소비자를 여러 개 띄울 때 컨테이너 메모리 상한(1GiB)을 넘어 broker가 함께 강제 종료(exit 137)되기 때문입니다.

컨테이너 안에 직접 들어가서 같은 명령을 쳐 보고 싶다면 이렇게 합니다. 이 경우 들어간 뒤 `export PATH=/opt/kafka/bin:$PATH KAFKA_HEAP_OPTS="-Xms32m -Xmx128m"`와 `B=kafka-1:19092,kafka-2:19092,kafka-3:19092`를 먼저 실행합니다.

<!-- lab: skip reason="대화형 셸" -->
```bash
$KC exec kafka-1 bash
```

### LAB 0-2. 클러스터 상태 확인

```bash
kafka-topics.sh --version
kafka-metadata-quorum.sh --bootstrap-server $B describe --status
```

예상 출력:

<!-- lab: expect -->
```text
4.3.1
ClusterId:              5L6g3nShT-eMCtK--X86sw
LeaderId:               1
LeaderEpoch:            1
HighWatermark:          36
MaxFollowerLag:         0
MaxFollowerLagTimeMs:   0
CurrentVoters:          [{"id": 1, "endpoints": ["CONTROLLER://kafka-1:9093"]}, {"id": 2, "endpoints": ["CONTROLLER://kafka-2:9093"]}, {"id": 3, "endpoints": ["CONTROLLER://kafka-3:9093"]}]
CurrentObservers:       []
```

`CurrentVoters`에 3대가 있고 `LeaderId`가 그중 하나면 controller 3대가 정상적으로 합의하고 있습니다.

### LAB 0-3. 첫 토픽과 첫 메시지

```bash
kafka-topics.sh --bootstrap-server $B --create --topic orders --partitions 3 --replication-factor 3
kafka-topics.sh --bootstrap-server $B --describe --topic orders
```

예상 출력:

<!-- lab: expect -->
```text
Created topic orders.
Topic: orders	TopicId: J7ayeHFjQiCtca1QgqAxdw	PartitionCount: 3	ReplicationFactor: 3	Configs: min.insync.replicas=2
	Topic: orders	Partition: 0	Leader: 2	Replicas: 2,3,1	Isr: 2,3,1	Elr: 	LastKnownElr:
	Topic: orders	Partition: 1	Leader: 3	Replicas: 3,1,2	Isr: 3,1,2	Elr: 	LastKnownElr:
	Topic: orders	Partition: 2	Leader: 1	Replicas: 1,2,3	Isr: 1,2,3	Elr: 	LastKnownElr:
```

읽는 법: 파티션 3개가 각각 3벌씩 복제되고, 리더가 broker 세 대에 골고루 나뉘었습니다. (리더 번호는 환경마다 다를 수 있습니다.)

key를 붙여서 메시지 4개를 보냅니다. `|` 앞이 key, 뒤가 value입니다.

```bash
printf 'user-1|주문 A\nuser-2|주문 B\nuser-1|주문 C\nuser-3|주문 D\n' | \
  kafka-console-producer.sh --bootstrap-server $B --topic orders \
  --reader-property parse.key=true --reader-property key.separator='|'
```

읽어 봅니다. 파티션 번호와 offset도 함께 출력합니다.

```bash
kafka-console-consumer.sh --bootstrap-server $B --topic orders --from-beginning \
  --max-messages 4 --timeout-ms 10000 \
  --formatter-property print.key=true --formatter-property print.partition=true \
  --formatter-property print.offset=true
```

예상 출력:

<!-- lab: expect -->
```text
Partition:2	Offset:0	user-1	주문 A
Partition:2	Offset:1	user-2	주문 B
Partition:2	Offset:2	user-1	주문 C
Partition:2	Offset:3	user-3	주문 D
Processed a total of 4 messages
```

마지막으로 파티션별 마지막 번호를 확인합니다.

```bash
kafka-get-offsets.sh --bootstrap-server $B --topic orders
```

예상 출력:

<!-- lab: expect -->
```text
orders:0:0
orders:1:0
orders:2:4
```

세 key가 모두 2번 파티션에 들어갔습니다. 파티션은 key의 해시값으로 정해지므로, key가 몇 개 없으면 이렇게 한쪽으로 몰릴 수 있습니다. 이 현상은 [02 생산자](02-producer.md)에서 자세히 봅니다.

### LAB 0-4. "읽었는데 안 지워진다" 확인

같은 소비자 명령을 한 번 더 실행합니다.

```bash
kafka-console-consumer.sh --bootstrap-server $B --topic orders --from-beginning \
  --max-messages 4 --timeout-ms 10000 --formatter-property print.offset=true
```

예상 출력:

<!-- lab: expect -->
```text
Offset:0	주문 A
Offset:1	주문 B
Offset:2	주문 C
Offset:3	주문 D
Processed a total of 4 messages
```

같은 4개가 다시 나옵니다. Kafka는 큐처럼 꺼내 가면 사라지는 구조가 아니라 **장부**입니다. 누가 어디까지 읽었는지는 소비자 쪽 책갈피(offset)가 따로 기억합니다.

### LAB 0-5. `--from-beginning`을 빼면?

```bash
kafka-console-consumer.sh --bootstrap-server $B --topic orders --group first-group --timeout-ms 8000
```

예상 출력:

<!-- lab: expect -->
```text
[2026-12-06 08:18:41,238] ERROR Error processing message, terminating consumer process:  (org.apache.kafka.tools.consumer.ConsoleConsumer)
org.apache.kafka.common.errors.TimeoutException
Processed a total of 0 messages
```

메시지는 하나도 나오지 않고 8초 뒤 끝납니다. 새 소비자 그룹은 책갈피가 없으면 기본값(`auto.offset.reset=latest`)에 따라 **지금 이후에 들어오는 메시지부터** 읽기 때문입니다. "소비자를 붙였는데 데이터가 안 보인다"는 문의의 가장 흔한 원인입니다.

### 정리

이 강의에서 만든 `orders` 토픽은 다음 강의에서도 사용합니다. 실습을 완전히 끝낼 때는 다음 명령으로 컨테이너와 데이터를 모두 지웁니다.

<!-- lab: skip reason="다음 강의에서 클러스터를 계속 사용" -->
```bash
lab_down
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 순서는 파티션 안에서만 보장 | 다른 파티션에 들어간 두 메시지는 읽는 순서가 뒤바뀔 수 있음 | 순서가 중요한 기록은 같은 key(같은 파티션)로 보냄 |
| 레코드는 수정·개별 삭제 불가 | 잘못 보낸 메시지를 지울 수 없음 | 정정 이벤트를 새로 보냄. 보존 기간·compaction으로만 정리 |
| 새 group은 기본적으로 최신부터 읽음 | 이미 쌓인 데이터가 안 보임 | 처음부터 읽으려면 `auto.offset.reset=earliest` 또는 `--from-beginning` |
| 클라이언트는 advertised 주소로 재접속 | bootstrap 주소로 접속은 되는데 그다음 요청이 실패 | 클라이언트 위치에서 접근 가능한 주소를 advertised listener로 설정 (이 환경: 컨테이너 안 `kafka-N:19092`, 호스트 `localhost:29092/39092/49092`) |
| 파티션 수는 늘리기만 가능 | 줄일 수 없고, 늘리면 key → 파티션 매핑이 바뀜 | 처음에 여유 있게 정하고, 늘릴 때는 순서 영향 검토 |
| 이 환경은 학습용 | 노드 3대가 한 PC에 있어 실제 장애 격리는 없음 | 장애 실험은 "현상 관찰" 용도로만 해석 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `lab_up`이 끝나지 않음 | `$KC logs kafka-1` 마지막 50줄, Docker 메모리 설정 |
| `kafka-topics.sh: command not found` | 이 터미널에서 `source streaming/kafka/labs/env.sh`를 실행했는가 (새 터미널마다 필요) |
| 소비자가 아무것도 출력 안 함 | `--from-beginning` 여부, 토픽 이름 오타, `kafka-get-offsets.sh`로 데이터가 있는지 |
| `UNKNOWN_TOPIC_OR_PARTITION` | 이 환경은 토픽 자동 생성을 꺼 두었음. 먼저 `--create` |

## 확인 문제

1. `orders` 토픽에 파티션이 3개이고 replication factor가 3이면, 디스크에 저장된 파티션 복제본은 모두 몇 개인가요?
2. 소비자가 메시지를 읽은 뒤 다른 소비자 그룹이 같은 메시지를 다시 읽을 수 있나요? 이유는?
3. 같은 사용자의 주문 이벤트가 순서대로 처리돼야 합니다. 생산자에서 무엇을 해야 하나요?

<details><summary>답 보기</summary>

1. 3 × 3 = 9개. broker 세 대에 3개씩 나뉘어 있습니다.
2. 네. 읽어도 지워지지 않고, 책갈피(offset)는 group마다 따로 관리됩니다.
3. 사용자 ID를 key로 보내서 같은 파티션에 들어가게 합니다.

</details>

---

[학습 순서](../learning-path.md) · [다음: 01 Topic·Partition·로그 →](01-topic-partition-log.md)
