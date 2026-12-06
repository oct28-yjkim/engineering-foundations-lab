# Kafka 용어 사전 — 쉬운 말로

[전체 지도](../../STUDY_GUIDE.md) › [이벤트 스트리밍](../README.md) › [Apache Kafka](README.md) › 용어 사전

강의를 읽다 막히는 용어를 여기서 찾습니다. "쉬운 말" 칸은 감을 잡기 위한 비유이고, 정확한 동작은 오른쪽 강의에서 LAB으로 확인합니다.

## 전체 구조

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Event / Record / Message | — | 일어난 일 한 줄 기록. key, value, timestamp, header로 구성 | [00](lessons/00-overview-first-message.md) |
| Broker | — | 기록을 받아 디스크에 쌓고 나눠 주는 서버 한 대 | [00](lessons/00-overview-first-message.md) |
| Cluster | — | broker 여러 대의 묶음 | [00](lessons/00-overview-first-message.md) |
| Controller | — | 클러스터의 "관리 사무소". 어떤 토픽이 있고 누가 리더인지 정함 | [06](lessons/06-kraft-controller.md) |
| KRaft | — | ZooKeeper 없이 controller들이 Raft 합의로 메타데이터를 관리하는 방식 | [06](lessons/06-kraft-controller.md) |
| Bootstrap server | — | 처음 접속할 broker 주소. 접속 후 전체 broker 목록을 받아 옴 | [00](lessons/00-overview-first-message.md) |
| Listener / Advertised listener | — | broker가 듣는 주소 / 클라이언트에게 "여기로 접속하라"고 알려 주는 주소 | [00](lessons/00-overview-first-message.md) |

## 토픽과 저장

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Topic | — | 기록을 모으는 게시판 이름 (`orders`) | [01](lessons/01-topic-partition-log.md) |
| Partition | — | 게시판을 나눈 줄. 줄 안에서만 순서가 보장됨 | [01](lessons/01-topic-partition-log.md) |
| Offset | — | 줄 안에서의 번호표. 0부터 1씩 증가, 바뀌지 않음 | [01](lessons/01-topic-partition-log.md) |
| Segment | — | 파티션을 나눠 저장한 파일 조각 (`.log` + `.index` + `.timeindex`) | [01](lessons/01-topic-partition-log.md) |
| Retention | — | 오래된 segment를 지우는 규칙 (기본 7일) | [01](lessons/01-topic-partition-log.md) |
| Compaction | — | key마다 마지막 값만 남기고 예전 값은 지우는 정리 방식 | [01](lessons/01-topic-partition-log.md) |
| Log start offset / Log end offset | — | 지금 남아 있는 가장 오래된 번호 / 다음에 쓸 번호 | [01](lessons/01-topic-partition-log.md) |

## Producer

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Producer | — | 기록을 보내는 클라이언트 | [02](lessons/02-producer.md) |
| Partitioner | — | "이 기록을 몇 번 줄에 넣을지" 정하는 규칙. 같은 key → 같은 파티션 | [02](lessons/02-producer.md) |
| Batch | — | 같은 파티션으로 갈 기록을 모아 한 번에 보내는 묶음 | [02](lessons/02-producer.md) |
| linger.ms | — | 묶음을 더 채우려고 기다리는 시간 (기본 5ms) | [02](lessons/02-producer.md) |
| acks | — | "몇 곳에 저장되면 성공이라고 할까" (`0`, `1`, `all`; 기본 `all`) | [02](lessons/02-producer.md) |
| Idempotent producer | — | 재시도해도 같은 기록이 두 번 저장되지 않게 번호를 붙이는 producer (기본 켜짐) | [02](lessons/02-producer.md) |

## 복제

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Replica | — | 같은 파티션의 복제본. replication factor 3이면 3벌 | [03](lessons/03-replication-isr.md) |
| Leader / Follower | — | 읽기·쓰기를 받는 원본 담당 / 원본을 따라 복사하는 담당 | [03](lessons/03-replication-isr.md) |
| ISR (In-Sync Replicas) | — | 리더를 제때 따라오고 있는 복제본 목록 | [03](lessons/03-replication-isr.md) |
| min.insync.replicas | — | `acks=all` 쓰기가 성공하려면 ISR에 최소 몇 개가 있어야 하나 | [03](lessons/03-replication-isr.md) |
| High watermark | — | 모든 ISR에 복사가 끝나 consumer에게 보여 줄 수 있는 경계 번호 | [03](lessons/03-replication-isr.md) |
| Preferred leader | — | 복제 목록의 첫 번째 broker. 평소 리더를 맡을 담당 | [03](lessons/03-replication-isr.md) |
| ELR (Eligible Leader Replicas) | — | ISR에서 빠졌지만 데이터 손실 없이 리더가 될 수 있는 복제본 목록 | [03](lessons/03-replication-isr.md) |

## Consumer

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Consumer | — | 기록을 읽어 가는 클라이언트 | [04](lessons/04-consumer-group.md) |
| Consumer group | — | 일을 나눠 맡는 consumer 팀. 파티션 하나는 팀 안에서 한 명만 읽음 | [04](lessons/04-consumer-group.md) |
| Committed offset | — | "여기까지 처리했다"는 책갈피. 재시작하면 여기서부터 읽음 | [04](lessons/04-consumer-group.md) |
| Lag | — | 아직 읽지 않은 기록 수 = log end offset − committed offset | [04](lessons/04-consumer-group.md) |
| Rebalance | — | 팀원이 늘거나 줄 때 파티션 담당을 다시 나누는 과정 | [04](lessons/04-consumer-group.md) |
| Group coordinator | — | 팀 명단과 책갈피를 관리하는 broker | [04](lessons/04-consumer-group.md) |
| auto.offset.reset | — | 책갈피가 없을 때 어디서 시작할지 (기본 `latest` = 새로 오는 것부터) | [04](lessons/04-consumer-group.md) |
| group.protocol | — | 그룹 방식. `classic`(4.3 클라이언트 기본)은 리밸런스 때 다 같이 멈춤, `consumer`(KIP-848)는 broker가 바뀌는 파티션만 옮김 | [04](lessons/04-consumer-group.md) |
| Share group | — | 파티션을 나누지 않고 레코드 단위로 일을 나누는 그룹. 큐처럼 동작, 순서 보장 없음 (4.2부터 정식) | [04](lessons/04-consumer-group.md) |

## 트랜잭션

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Transaction | — | 여러 파티션 쓰기를 "모두 반영 또는 모두 취소"로 묶는 것 | [05](lessons/05-transactions.md) |
| transactional.id | — | 트랜잭션 producer의 고정 이름. 재시작해도 같은 이름이면 이전 작업을 정리 | [05](lessons/05-transactions.md) |
| Transaction coordinator | — | 트랜잭션 상태를 기록하는 broker | [05](lessons/05-transactions.md) |
| Commit / Abort marker | — | 파티션에 남기는 "여기까지 확정" / "여기까지 취소" 표시 | [05](lessons/05-transactions.md) |
| isolation.level | — | consumer가 확정 전 기록도 볼지 (`read_uncommitted` 기본) 확정된 것만 볼지 (`read_committed`) | [05](lessons/05-transactions.md) |
| LSO (Last Stable Offset) | — | 열린 트랜잭션이 없는 마지막 경계. `read_committed` consumer는 여기까지만 읽음 | [05](lessons/05-transactions.md) |

## 운영

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Under-replicated partition | — | 복제본 중 일부가 ISR에서 빠진 파티션 | [07](lessons/07-operations.md) |
| Under-min-ISR partition | — | ISR 수가 `min.insync.replicas`보다 적어 `acks=all` 쓰기가 실패하는 파티션 | [07](lessons/07-operations.md) |
| Quorum | — | controller 과반수. 3대 중 2대가 살아 있어야 메타데이터를 바꿀 수 있음 | [06](lessons/06-kraft-controller.md) |
| `__cluster_metadata` | — | 토픽·파티션·리더·ISR 변경을 순서대로 쌓는 메타데이터 로그 | [06](lessons/06-kraft-controller.md) |
| Rolling restart | — | broker를 하나씩 재시작. 복제가 다 돌아온 뒤 다음 broker로 | [07](lessons/07-operations.md) |
| Partition reassignment | — | 파티션 복제본을 다른 broker로 옮기기. `--throttle`로 속도 제한 | [07](lessons/07-operations.md) |
