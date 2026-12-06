# Qdrant 3노드 복제와 가용성 LAB (강의 07로 옮김)

[← LAB 안내](README.md)

| 칸 | 내용 |
| --- | --- |
| 목적 | 예전 이 페이지에 있던 3노드 절차가 [07강 분산](../lessons/07-distributed.md)으로 옮겨졌음을 안내합니다. |
| 관련 강의 | [07 분산: 샤드·복제본·일관성](../lessons/07-distributed.md), 운영 신호는 [operations.md](../operations.md) |
| 구조 | [강의 07 그림 7-1](../lessons/07-distributed.md#2-구조) — `compose.cluster.yaml` 3노드, 호스트 포트 16343~16345 |
| 제약 | 노트북 한 대의 3컨테이너(합계 3GiB·3CPU)라 네트워크 분할·AZ 장애는 재현하지 않습니다. 비용 $0, 약 1분 30초. |

## 옛 절차 → 새 위치

| 옛 절차 | 새 LAB |
| --- | --- |
| 준비와 정상 상태(피어 3개, Raft 리더) | [LAB 7-1](../lessons/07-distributed.md) |
| 샤드 3 × 복제본 3 컬렉션, copy 9개 Active | [LAB 7-2](../lessons/07-distributed.md) |
| qdrant3 정지 + 쓰기 일관성 3, 읽기 all·majority·quorum | [LAB 7-3](../lessons/07-distributed.md) |
| 쓰기 일관성 2로 낮춘 뒤 쓰기, Dead copy | [LAB 7-4](../lessons/07-distributed.md) |
| qdrant3 재시작, 9개 Active 복귀, count 검산 | [LAB 7-5](../lessons/07-distributed.md) |

핵심 실측: 노드 하나가 꺼지면 `majority`와 `all` 읽기는 실패하고 `quorum`만 성공합니다. Qdrant 1.19.1 구현에서 `majority`는 모든 복제본의 응답을 요구하기 때문입니다([execute_read_operation.rs L89-95](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/lib/collection/src/shards/replica_set/execute_read_operation.rs#L89-L95)). 자세한 설명은 07강 `2. 구조`의 표에 있습니다.
