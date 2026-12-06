# PostgreSQL·MySQL 대응표 — 강의 개념이 실제 엔진 어디에 있나

[코스 개요](README.md) · [학습 순서](learning-path.md) · [PostgreSQL 코스](../postgresql/README.md) · [MySQL 코스](../mysql/README.md)

15-445에서 배운 개념이 PostgreSQL(18 기준)과 MySQL InnoDB(8.4 기준)에서 어떤 이름과 설정으로 구현되어 있는지 정리했습니다. "어디서 실제로 확인하나" 칸은 이 저장소 코스의 강의로 연결됩니다. 표의 설정 기본값은 각 공식 문서([PostgreSQL](https://www.postgresql.org/docs/current/), [MySQL 8.4](https://dev.mysql.com/doc/refman/8.4/en/)) 기준입니다.

## 한 줄 요약

| 관점 | PostgreSQL | MySQL InnoDB |
| --- | --- | --- |
| 테이블 저장 | 힙 + 별도 인덱스(인덱스는 ctid를 가리킴) | 기본 키 클러스터드 B+트리(인덱스 조직 테이블) |
| MVCC 버전 | 추가 전용(새 튜플을 힙에), 오래된→새것 | 델타(undo 로그), 새것→오래된 |
| 동시성 기본 | MVCC 스냅숏 + 행 잠금, SERIALIZABLE은 SSI | MVCC read view + 2PL(record·gap·next-key 잠금) |
| 기본 격리 수준 | READ COMMITTED | REPEATABLE READ |
| 복구 | WAL redo만(undo 없음, 중단된 튜플은 커밋 로그로 안 보이게) | redo 후 미완료 트랜잭션 undo(ARIES 계열) |

## 저장(02~04강)

| 개념(강의) | PostgreSQL | MySQL InnoDB | 어디서 확인하나 |
| --- | --- | --- | --- |
| 페이지 크기([02](lessons/02-storage.md)) | 8KB(컴파일 시 BLCKSZ) | 16KB(`innodb_page_size`) | [PG 01](../postgresql/lessons/01-storage-wal.md), [MySQL 01](../mysql/lessons/01-foundations-storage.md) |
| record ID | ctid (블록, 오프셋) | 기본 키 값 자체가 위치를 결정 | [PG 01](../postgresql/lessons/01-storage-wal.md) |
| 큰 값 | TOAST(약 2KB 초과 시 압축·분리) | off-page 저장(DYNAMIC 행 형식, 20바이트 포인터) | [PG 01](../postgresql/lessons/01-storage-wal.md) |
| 찢어진 쓰기 대비 | `full_page_writes`(체크포인트 후 첫 수정 시 페이지 전체를 WAL에) | doublewrite buffer | [PG 01](../postgresql/lessons/01-storage-wal.md), [MySQL 02](../mysql/lessons/02-buffer-redo-mvcc.md) |
| 버퍼 풀([03](lessons/03-buffer-pool.md)) | `shared_buffers` + OS 페이지 캐시 이중 사용 | `innodb_buffer_pool_size`, 보통 O_DIRECT로 OS 캐시 우회 | [PG 00](../postgresql/lessons/00-overview-first-query.md), [MySQL 02](../mysql/lessons/02-buffer-redo-mvcc.md) |
| 교체 정책 | clock-sweep(사용 횟수 카운터) | midpoint 삽입 LRU(old 구역 37%, `innodb_old_blocks_time`) = LRU-K 근사 | [PG 07](../postgresql/lessons/07-operations.md) |
| 순차 범람 대책 | 순차 스캔·VACUUM은 작은 링 버퍼 사용 | 새 페이지는 old 구역에 넣고 일정 시간 뒤 재접근해야 young으로 | [03 LAB](lessons/03-buffer-pool.md) |
| 저장 모델([04](lessons/04-storage-models.md)) | 행 저장(NSM). 컬럼 저장은 확장으로 | 행 저장(NSM) | [DuckDB](../duckdb/README.md), [ClickHouse](../clickhouse/README.md) |
| 압축 | TOAST 값 압축(pglz, lz4) | 테이블·페이지 압축(zlib) | |
| LSM | 없음 | 없음(MyRocks는 RocksDB 기반 별도 엔진) | [02 LAB](lessons/02-storage.md) |

## 접근 방법(05~07강)

| 개념(강의) | PostgreSQL | MySQL InnoDB | 어디서 확인하나 |
| --- | --- | --- | --- |
| 해시 인덱스([05](lessons/05-hash-tables.md)) | `CREATE INDEX ... USING hash`(등호만) | 사용자 해시 인덱스 없음, 자동 adaptive hash index | |
| 내부 해시 테이블 | dynahash(선형 해싱), 해시 조인·집계 | 해시 조인, 임시 테이블 | |
| B+트리([06](lessons/06-indexes.md)) | nbtree: Lehman·Yao B-link, 중복 제거(13+), skip scan(18+) | 클러스터드 + 보조 인덱스(리프에 기본 키), skip scan(8.0.13+) | [PG 04](../postgresql/lessons/04-planner-indexes.md), [MySQL 01](../mysql/lessons/01-foundations-storage.md) |
| 커버링 | `INCLUDE` 컬럼, index-only scan(가시성 맵 필요) | 보조 인덱스에 필요한 컬럼이 모두 있으면 커버링(INCLUDE 문법 없음) | [PG 04](../postgresql/lessons/04-planner-indexes.md) |
| zone map | BRIN 인덱스(블록 범위 요약) | 없음 | [10](lessons/10-query-execution.md) |
| 역색인 | GIN, pg_trgm | FULLTEXT 인덱스 | |
| 벡터 | pgvector(IVFFlat, HNSW) 확장 | (HeatWave 등 별도) | |
| 인덱스 동시성([07](lessons/07-index-concurrency.md)) | B-link 오른쪽 링크로 분할 중에도 읽기 진행, LWLock | 인덱스 latch(SX) + 페이지 latch | [PG 03](../postgresql/lessons/03-locks.md) |

## 실행과 최적화(08~11강)

| 개념(강의) | PostgreSQL | MySQL | 어디서 확인하나 |
| --- | --- | --- | --- |
| 정렬 메모리([08](lessons/08-sorting-aggregation.md)) | `work_mem`, external merge, top-N heapsort, incremental sort | `sort_buffer_size`, filesort | [PG 04](../postgresql/lessons/04-planner-indexes.md) |
| 해시 집계 | HashAggregate(13+부터 디스크로 넘침 가능) | 임시 테이블(TempTable 엔진) | |
| 조인([09](lessons/09-joins.md)) | 중첩 루프, 해시(하이브리드), 병합 | 중첩 루프, 해시(8.0.18+, BNL 대체), BKA. 병합 조인 없음 | [PG 04](../postgresql/lessons/04-planner-indexes.md), [MySQL 04](../mysql/lessons/04-optimizer-execution.md) |
| 처리 모델([10](lessons/10-query-execution.md)) | 반복자(Volcano), LLVM JIT | 반복자 실행기(8.0.18+) | [MySQL 04](../mysql/lessons/04-optimizer-execution.md) |
| 병렬 쿼리 | Gather·Gather Merge, 병렬 스캔·조인·집계 | 쿼리 내 병렬은 거의 없음(일부 클러스터드 인덱스 읽기만) | |
| 프로세스 모델 | 연결당 프로세스 | 연결당 스레드 | [PG 00](../postgresql/lessons/00-overview-first-query.md) |
| 옵티마이저([11](lessons/11-query-optimization.md)) | 상향식 동적 계획법 + GEQO(`geqo_threshold` 12) | 비용 기반 탐욕 탐색(`optimizer_search_depth`) | [PG 04](../postgresql/lessons/04-planner-indexes.md), [MySQL 04](../mysql/lessons/04-optimizer-execution.md) |
| 통계 | `pg_statistic`(MCV, 히스토그램, n_distinct), `ANALYZE`, autovacuum의 자동 analyze | `innodb_stats_persistent`, index dive, `ANALYZE TABLE ... UPDATE HISTOGRAM`(8.0+) | 같은 강의 |
| 상관관계 통계 | `CREATE STATISTICS`(dependencies, ndistinct, mcv) | 없음 | [11 LAB](lessons/11-query-optimization.md) |
| 힌트 | 기본 없음(pg_hint_plan 확장) | 옵티마이저 힌트 주석 `/*+ ... */` | |

## 트랜잭션과 복구(12~14강)

| 개념(강의) | PostgreSQL | MySQL InnoDB | 어디서 확인하나 |
| --- | --- | --- | --- |
| 잠금([12](lessons/12-concurrency-2pl.md)) | 행 잠금은 튜플 헤더(xmax)에, 테이블 잠금 8종 | 행 잠금 테이블(record, gap, next-key, insert intention), 의도 잠금 IS·IX | [PG 03](../postgresql/lessons/03-locks.md), [MySQL 03](../mysql/lessons/03-locking-transactions.md) |
| 교착 | `deadlock_timeout`(1초) 뒤 탐지 | 즉시 탐지(`innodb_deadlock_detect`), `innodb_lock_wait_timeout` 50초 | 같은 강의 |
| 팬텀 대책([13](lessons/13-occ-mvcc.md)) | 스냅숏(읽기) + SSI 술어 잠금(SERIALIZABLE) | next-key·gap 잠금(인덱스 잠금) | [MySQL 03](../mysql/lessons/03-locking-transactions.md) |
| SERIALIZABLE | SSI(쓰기 치우침 감지, 직렬화 실패 오류) | 일반 SELECT를 공유 잠금 읽기로 바꾼 2PL | [PG 02](../postgresql/lessons/02-mvcc-isolation.md) |
| 버전 저장 | 힙에 새 튜플, HOT(같은 페이지·인덱스 컬럼 불변이면 인덱스 갱신 생략) | undo 로그(롤백 세그먼트), roll pointer | [PG 02](../postgresql/lessons/02-mvcc-isolation.md), [MySQL 02](../mysql/lessons/02-buffer-redo-mvcc.md) |
| GC | VACUUM·autovacuum, freeze(32비트 xid wraparound 방지) | purge 스레드, history list length | [PG 05](../postgresql/lessons/05-vacuum-hot.md) |
| 로그([14](lessons/14-logging-recovery.md)) | WAL(페이지 단위 기록 + 전체 페이지 이미지) | redo 로그(물리논리) + binlog(논리, 복제용) | [PG 01](../postgresql/lessons/01-storage-wal.md), [MySQL 02](../mysql/lessons/02-buffer-redo-mvcc.md) |
| 커밋 내구성 | `synchronous_commit` 기본 on, `commit_delay`로 그룹 커밋 | `innodb_flush_log_at_trx_commit` 기본 1, `sync_binlog` 기본 1, binlog 그룹 커밋 | 같은 강의 |
| 체크포인트 | `checkpoint_timeout` 5분, `max_wal_size`, 분산 기록 | fuzzy 체크포인트(LSN 기반, 연속적) | [PG 07](../postgresql/lessons/07-operations.md) |
| 내부 2PC | 없음(WAL 하나) | redo와 binlog 사이 내부 XA로 원자성 | [MySQL 06](../mysql/lessons/06-binlog-replication.md) |

## 분산(15강)

| 개념(강의) | PostgreSQL | MySQL | 어디서 확인하나 |
| --- | --- | --- | --- |
| 복제([15](lessons/15-distributed.md)) | 스트리밍 복제(물리 WAL), 논리 복제 | binlog 복제(비동기·반동기), Group Replication(Paxos 계열 XCom) | [PG 06](../postgresql/lessons/06-backup-replication.md), [MySQL 06](../mysql/lessons/06-binlog-replication.md) |
| 동기 복제·과반 | `synchronous_standby_names = 'ANY 2 (...)'` | 반동기 복제 ACK 수, Group Replication 과반 | 같은 강의 |
| 2PC | `PREPARE TRANSACTION`(`max_prepared_transactions` 기본 0이라 켜야 함) | XA 트랜잭션 | |
| 분할 | 선언적 파티셔닝(단일 노드), 분산은 Citus 확장 | 파티셔닝(단일 노드), 분산은 Vitess | |
| 연합 | postgres_fdw 등 FDW | FEDERATED 엔진(거의 안 씀) | |

## 이 표를 쓰는 법

1. 15-445 강의를 읽다가 "실제 엔진은?"이 궁금하면 이 표에서 행을 찾습니다.
2. 오른쪽 링크의 코스 LAB을 실행해 설정·시스템 뷰로 확인합니다.
3. 두 엔진의 선택이 다른 이유를 강의의 "제약사항"과 연결해 말해 봅니다. 예: PostgreSQL이 undo 없이 복구할 수 있는 이유는 추가 전용 MVCC 덕분이고, 그 대가가 VACUUM입니다.
