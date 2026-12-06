# PostgreSQL 쉬운 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의를 읽다 막히는 용어를 찾는 곳입니다. "어디서"는 그 용어를 직접 실험하는 강의입니다.

## 프로세스와 메모리

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| postmaster | — | 최초 프로세스. 접속을 받으면 backend를 새로 띄움 | [00](lessons/00-overview-first-query.md) |
| backend | — | 접속 하나를 맡는 전용 프로세스 | [00](lessons/00-overview-first-query.md) |
| shared buffers | — | 모든 backend가 같이 쓰는 8KB 페이지 캐시 | [00](lessons/00-overview-first-query.md), [01](lessons/01-storage-wal.md) |
| work_mem | — | 정렬·해시 한 번에 쓸 수 있는 메모리. 넘치면 디스크 임시 파일 | [04](lessons/04-planner-indexes.md) |
| checkpointer | — | 바뀐 페이지를 주기적으로 데이터 파일에 내려씀 | [01](lessons/01-storage-wal.md) |
| walwriter | — | WAL 버퍼를 디스크에 씀 | [00](lessons/00-overview-first-query.md) |
| autovacuum | — | 옛 버전 청소·통계 갱신을 자동으로 하는 프로세스 | [05](lessons/05-vacuum-hot.md) |
| io worker | — | PG18 비동기 읽기 담당 프로세스 (`io_method=worker`) | [00](lessons/00-overview-first-query.md) |
| connection pool | — | 접속을 미리 만들어 돌려 쓰는 장치 (PgBouncer 등) | [07](lessons/07-operations.md) |

## 저장과 내구성

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| page (block) | — | 8KB 고정 크기 저장 단위 | [01](lessons/01-storage-wal.md) |
| heap | — | 테이블 본체. 행이 정렬 없이 빈자리에 들어감 | [01](lessons/01-storage-wal.md) |
| tuple | — | 행의 한 버전 | [01](lessons/01-storage-wal.md) |
| ctid | — | tuple의 물리 위치 (페이지 번호, 칸 번호) | [01](lessons/01-storage-wal.md) |
| TOAST | The Oversized-Attribute Storage Technique | 큰 값을 압축하거나 별도 테이블로 빼는 장치 | [01](lessons/01-storage-wal.md) |
| FSM | Free Space Map | 페이지별 빈 공간 지도 | [01](lessons/01-storage-wal.md) |
| Visibility Map | — | "이 페이지는 모두에게 보임" 표시. Index Only Scan과 VACUUM이 사용 | [04](lessons/04-planner-indexes.md), [05](lessons/05-vacuum-hot.md) |
| WAL | Write-Ahead Log | 변경 내용을 먼저 순서대로 적는 로그 | [01](lessons/01-storage-wal.md) |
| LSN | Log Sequence Number | WAL 안의 위치 번호 (`0/8648740`) | [01](lessons/01-storage-wal.md) |
| checkpoint | — | 바뀐 페이지를 모두 내려쓰고 복구 시작점을 기록 | [01](lessons/01-storage-wal.md) |
| full page image | — | checkpoint 뒤 첫 변경 때 페이지 전체를 WAL에 적는 것 | [01](lessons/01-storage-wal.md) |
| crash recovery | — | 비정상 종료 후 마지막 checkpoint부터 WAL을 다시 적용 | [01](lessons/01-storage-wal.md) |
| data checksums | — | 페이지 손상 감지용 검사값. PG18은 새 클러스터에서 기본 켜짐 | [01](lessons/01-storage-wal.md) |

## 트랜잭션과 동시성

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| MVCC | Multi-Version Concurrency Control | 행마다 여러 버전을 두고 각자 자기 시점 버전을 읽는 방식 | [02](lessons/02-mvcc-isolation.md) |
| XID | transaction ID | 쓰기 트랜잭션 번호 (32비트) | [02](lessons/02-mvcc-isolation.md) |
| xmin / xmax | — | 버전을 만든 / 지운(또는 잠근) 트랜잭션 번호 | [01](lessons/01-storage-wal.md), [02](lessons/02-mvcc-isolation.md) |
| snapshot | — | 어느 트랜잭션까지 끝난 것으로 볼지 적은 목록 | [02](lessons/02-mvcc-isolation.md) |
| READ COMMITTED | — | 문장마다 새 스냅샷. 기본값 | [02](lessons/02-mvcc-isolation.md) |
| REPEATABLE READ | — | 첫 문장의 스냅샷을 트랜잭션 끝까지 유지 | [02](lessons/02-mvcc-isolation.md) |
| SERIALIZABLE (SSI) | Serializable Snapshot Isolation | 직렬 실행과 결과가 달라질 조합을 찾아 한쪽을 실패시킴 | [02](lessons/02-mvcc-isolation.md) |
| write skew | — | 같은 조건을 읽고 서로 다른 행을 고쳐 규칙이 깨지는 현상 | [02](lessons/02-mvcc-isolation.md) |
| lost update | — | 둘이 같은 값을 읽고 덮어써 한쪽 변경이 사라지는 현상 | [02](lessons/02-mvcc-isolation.md) |
| 40001 | — | 직렬화 실패. 트랜잭션 전체 재시도 | [02](lessons/02-mvcc-isolation.md) |
| 행 잠금 | row-level lock | UPDATE·DELETE·FOR UPDATE가 행에 거는 잠금 | [03](lessons/03-locks.md) |
| AccessExclusiveLock | — | 가장 강한 테이블 잠금. SELECT까지 막음 | [03](lessons/03-locks.md) |
| deadlock / 40P01 | — | 서로 기다리는 순환. 한쪽이 강제 취소됨 | [03](lessons/03-locks.md) |
| lock_timeout / 55P03 | — | 잠금 대기 한도와 그 초과 오류 | [03](lessons/03-locks.md) |
| SKIP LOCKED | — | 잠긴 행을 건너뛰고 읽기. 작업 큐에 사용 | [03](lessons/03-locks.md) |
| idle in transaction | — | BEGIN 후 아무것도 안 하는 세션 | [03](lessons/03-locks.md), [07](lessons/07-operations.md) |

## 쿼리 계획

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| planner | — | 비용이 가장 낮아 보이는 실행 방법을 고르는 부분 | [04](lessons/04-planner-indexes.md) |
| cost | — | 예상 작업량 점수 (시간 아님) | [04](lessons/04-planner-indexes.md) |
| selectivity | — | 조건을 만족하는 행 비율 | [04](lessons/04-planner-indexes.md) |
| Seq Scan | — | 테이블 전체를 순서대로 읽기 | [04](lessons/04-planner-indexes.md) |
| Index Scan / Bitmap Heap Scan | — | 인덱스로 찾아 테이블 읽기 / 페이지 목록을 모아 순서대로 읽기 | [04](lessons/04-planner-indexes.md) |
| Index Only Scan | — | 인덱스만 보고 답하기 (`Heap Fetches: 0`) | [04](lessons/04-planner-indexes.md) |
| skip scan | — | 복합 인덱스 앞 열 값마다 건너뛰며 찾기 (PG18) | [04](lessons/04-planner-indexes.md) |
| pg_stats | — | ANALYZE가 만든 열별 값 분포 | [04](lessons/04-planner-indexes.md) |
| 확장 통계 | extended statistics | 열 사이의 상관관계를 플래너에 알려 주는 통계 (`CREATE STATISTICS`) | [04](lessons/04-planner-indexes.md) |

## 청소

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| dead tuple | — | 지워졌지만 공간을 차지하는 옛 버전 | [05](lessons/05-vacuum-hot.md) |
| VACUUM | — | 옛 버전 자리를 재사용 가능하게 표시 (파일은 안 줄어듦) | [05](lessons/05-vacuum-hot.md) |
| VACUUM FULL | — | 테이블을 새로 써서 줄임. 모든 접근을 막음 | [05](lessons/05-vacuum-hot.md) |
| xmin horizon | — | 가장 오래된 스냅샷. 그 뒤에 죽은 버전은 못 치움 | [05](lessons/05-vacuum-hot.md) |
| HOT update | — | 인덱스를 안 고치고 같은 페이지 안에서 새 버전 만들기 | [05](lessons/05-vacuum-hot.md) |
| fillfactor | — | 페이지를 몇 %까지 채울지. 여백은 HOT 공간 | [05](lessons/05-vacuum-hot.md) |
| bloat | — | 테이블·인덱스가 필요 이상 큰 상태 | [05](lessons/05-vacuum-hot.md) |
| freeze / wraparound | — | 오래된 행에 영구 표시 / XID가 한 바퀴 돌아 쓰기가 멈추는 위험 | [05](lessons/05-vacuum-hot.md) |

## 백업과 복제

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| pg_dump / pg_restore | — | 논리 백업과 복원 | [06](lessons/06-backup-replication.md) |
| pg_basebackup | — | 데이터 디렉터리 전체 물리 백업 | [06](lessons/06-backup-replication.md) |
| primary / standby | — | 쓰기를 받는 주 서버 / WAL을 받아 재생하는 읽기 전용 사본 | [06](lessons/06-backup-replication.md) |
| replication slot | — | 복제본이 받아 갈 때까지 WAL을 보관하는 예약 | [06](lessons/06-backup-replication.md) |
| promote | — | 복제본을 주 서버로 승격 | [06](lessons/06-backup-replication.md) |
| timeline | — | promote로 역사가 갈라질 때 늘어나는 번호 | [06](lessons/06-backup-replication.md) |
| 특정 시점 복구(PITR) | Point-In-Time Recovery | 물리 백업 + WAL로 특정 시각까지 되감기 | [심화 06](advanced/06-recovery-and-replication.md) |
| split-brain | — | 두 서버가 각자 쓰기를 받아 데이터가 갈라진 상태 | [06](lessons/06-backup-replication.md) |
| RPO / RTO | Recovery Point / Time Objective | 잃어도 되는 데이터 양 / 복구에 걸리는 시간 | [06](lessons/06-backup-replication.md) |

## 운영

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| pg_stat_activity | — | 지금 접속별 상태·쿼리·대기 이유 | [03](lessons/03-locks.md), [07](lessons/07-operations.md) |
| pg_blocking_pids | — | 이 세션을 막고 있는 세션 목록 | [03](lessons/03-locks.md) |
| pg_stat_statements | — | 쿼리 모양별 누적 실행 통계 | [07](lessons/07-operations.md) |
| wait event | — | 세션이 지금 기다리는 것 (Lock, IO, Client 등) | [03](lessons/03-locks.md), [07](lessons/07-operations.md) |
| statement_timeout | — | 쿼리 시간 제한 (57014) | [07](lessons/07-operations.md) |
| idle_in_transaction_session_timeout | — | 트랜잭션 안에서 노는 세션 자동 종료 | [07](lessons/07-operations.md) |
| max_connections | — | 최대 접속 수. 바꾸려면 재시작 | [07](lessons/07-operations.md) |
