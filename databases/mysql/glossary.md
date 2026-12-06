# MySQL 쉬운 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의를 읽다 막히는 용어를 찾는 곳입니다. "강의"는 그 용어를 직접 실험하는 강의입니다. 표기는 [용어 표준](../../foundations/terminology.md)을 따릅니다.

## 서버와 계층

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| mysqld | mysqld | MySQL 서버 프로세스 하나. 접속마다 스레드를 붙임 | [00](lessons/00-overview-first-query.md) |
| 커넥션 스레드 | connection thread | 접속 하나를 맡아 인증·쿼리 실행을 하는 스레드 | [00](lessons/00-overview-first-query.md) |
| 서버 계층 | server layer | 파서·옵티마이저·실행기·binlog를 맡는 위층 | [00](lessons/00-overview-first-query.md) |
| 핸들러 API | handler API | 서버 계층이 스토리지 엔진에 행 읽기·쓰기를 요청하는 공통 인터페이스 | [00](lessons/00-overview-first-query.md) |
| 스토리지 엔진 | storage engine | 데이터를 실제로 저장하는 부품. 기본은 InnoDB | [00](lessons/00-overview-first-query.md) |
| 스키마 | schema | 테이블 묶음. MySQL에서는 `DATABASE`와 같은 말 | [00](lessons/00-overview-first-query.md) |
| 콜레이션 | collation | 문자열이 같은지·어떤 순서인지 정하는 규칙. `_ci`는 대소문자 무시 | [00](lessons/00-overview-first-query.md) |
| stage | stage | 문장 하나가 지나는 서버 단계(권한 확인, 테이블 열기, 커밋 대기 등) | [00](lessons/00-overview-first-query.md) |
| 데이터 사전 | data dictionary | 스키마·표·열·인덱스·권한 정의를 담은 `mysql.ibd` 안의 숨은 표 | [00](lessons/00-overview-first-query.md), [01](lessons/01-foundations-storage.md) |
| 공간 ID | space ID | 테이블스페이스 파일마다 붙는 번호. 페이지 머리에도 적힘 | [00](lessons/00-overview-first-query.md), [01](lessons/01-foundations-storage.md) |

## 저장 구조

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 테이블스페이스 | tablespace | 페이지를 담은 파일. 테이블마다 `.ibd` 하나 | [00](lessons/00-overview-first-query.md), [01](lessons/01-foundations-storage.md) |
| 페이지 | page | 16KB 고정 크기의 저장·이동 단위 | [01](lessons/01-foundations-storage.md) |
| 익스텐트 | extent | 연속 페이지 64개(1MB) | [01](lessons/01-foundations-storage.md) |
| 세그먼트 | segment | 인덱스 하나의 리프용·비리프용 공간 묶음 | [01](lessons/01-foundations-storage.md) |
| 클러스터형 인덱스 | clustered index | PK B+트리. 리프에 행 전체가 있음. 테이블 = 이 인덱스 | [01](lessons/01-foundations-storage.md) |
| 보조 인덱스 | secondary index | (보조 키, PK) 쌍을 담은 B+트리 | [01](lessons/01-foundations-storage.md) |
| 커버링 인덱스 | covering index | 필요한 열이 인덱스에 다 있어 행을 읽지 않는 조회 | [01](lessons/01-foundations-storage.md), [04](lessons/04-optimizer-execution.md) |
| `GEN_CLUST_INDEX` | GEN_CLUST_INDEX | PK가 없을 때 숨은 `DB_ROW_ID`로 만드는 클러스터형 인덱스 | [01](lessons/01-foundations-storage.md) |
| 페이지 분할 | page split | 찬 페이지에 끼워 넣을 자리가 없어 둘로 나눔 | [01](lessons/01-foundations-storage.md) |
| 오버플로 페이지 | overflow (LOB) page | 행에 다 못 넣는 긴 값을 담는 별도 페이지 | [01](lessons/01-foundations-storage.md) |
| doublewrite 버퍼 | doublewrite buffer | 페이지를 데이터 파일에 쓰기 전에 남기는 사본. 반쪽 페이지 방지 | [00](lessons/00-overview-first-query.md), [02](lessons/02-buffer-redo-mvcc.md) |
| FIL 머리 | FIL header | 모든 페이지 앞 38바이트. 체크섬·페이지 번호·이웃 페이지·LSN·유형·공간 ID | [01](lessons/01-foundations-storage.md) |
| infimum·supremum | infimum, supremum | 페이지마다 있는 가짜 최소·최대 레코드. 레코드 사슬의 시작과 끝 | [01](lessons/01-foundations-storage.md), [03](lessons/03-locking-transactions.md) |
| heap 번호 | heap_no | 페이지 안에서 레코드가 들어온 순서 번호. 잠금 비트맵의 비트 번호 | [01](lessons/01-foundations-storage.md), [03](lessons/03-locking-transactions.md) |
| 페이지 디렉터리 | page directory | 페이지 끝에서 앞으로 자라는 대표 레코드 위치 목록. 페이지 안 이진 탐색용 | [01](lessons/01-foundations-storage.md) |
| 삭제 표시 | delete mark | DELETE가 레코드 머리에 켜는 비트. 실제 제거는 purge | [01](lessons/01-foundations-storage.md), [02](lessons/02-buffer-redo-mvcc.md) |
| 행 형식 | row format | 레코드를 바이트로 적는 방식. 기본 `DYNAMIC` | [01](lessons/01-foundations-storage.md) |
| SDI | Serialized Dictionary Information | `.ibd` 안에 zlib으로 압축해 둔 표 정의 JSON | [01](lessons/01-foundations-storage.md), [05](lessons/05-maintenance-recovery.md) |

## 메모리·로그·MVCC

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 버퍼 풀 | buffer pool | InnoDB 페이지 캐시 | [02](lessons/02-buffer-redo-mvcc.md) |
| 더티 페이지 | dirty page | 메모리에서 바뀌었고 데이터 파일에는 아직 옛 내용인 페이지 | [02](lessons/02-buffer-redo-mvcc.md) |
| redo 로그 | redo log | 페이지 변경 기록. 커밋 보장과 크래시 복구에 사용 | [02](lessons/02-buffer-redo-mvcc.md) |
| WAL | write-ahead logging | 페이지를 쓰기 전에 그 변경의 로그를 먼저 디스크에 남기는 규칙 | [02](lessons/02-buffer-redo-mvcc.md) |
| LSN | log sequence number | redo에 쓴 바이트 누적 위치 | [02](lessons/02-buffer-redo-mvcc.md) |
| 체크포인트 | checkpoint | 이 LSN 이전 변경은 데이터 파일에 반영됐다는 표시 | [02](lessons/02-buffer-redo-mvcc.md) |
| undo 로그 | undo log | 고치기 전 값. 롤백과 옛 버전 읽기에 사용 | [02](lessons/02-buffer-redo-mvcc.md) |
| MVCC | multi-version concurrency control | 읽기가 잠금 없이 자기 시점의 버전을 보는 방식 | [02](lessons/02-buffer-redo-mvcc.md) |
| 읽기 뷰 | read view | 만든 순간의 활성 트랜잭션 목록. 어떤 버전을 볼지 정함 | [02](lessons/02-buffer-redo-mvcc.md) |
| 일관된 읽기 | consistent read | 잠금 없는 일반 SELECT. 읽기 뷰 시점 버전을 읽음 | [02](lessons/02-buffer-redo-mvcc.md) |
| 현재 읽기 | current read | `FOR UPDATE`·UPDATE·DELETE. 최신 커밋 버전을 읽고 잠금 | [02](lessons/02-buffer-redo-mvcc.md), [03](lessons/03-locking-transactions.md) |
| purge | purge | 어떤 뷰도 필요 없는 undo·삭제 표시 행을 지우는 백그라운드 작업 | [02](lessons/02-buffer-redo-mvcc.md) |
| history list | history list | purge를 기다리는 커밋된 트랜잭션 undo 수 | [02](lessons/02-buffer-redo-mvcc.md) |
| change buffer | change buffer | 버퍼 풀에 없는 보조 인덱스 페이지의 변경을 모아 두는 B-트리. 8.4 기본 꺼짐 | [02](lessons/02-buffer-redo-mvcc.md) |
| 적응형 해시 인덱스 | adaptive hash index | 자주 반복되는 B-트리 탐색을 메모리 해시 표로 건너뜀. 8.4 기본 꺼짐 | [02](lessons/02-buffer-redo-mvcc.md) |
| 페이지 클리너 | page cleaner | 더티 페이지를 데이터 파일로 내려 쓰는 백그라운드 스레드 | [02](lessons/02-buffer-redo-mvcc.md) |
| 롤백 세그먼트 | rollback segment | undo 로그 슬롯 1,024개를 관리하는 단위. undo 파일마다 128개 | [02](lessons/02-buffer-redo-mvcc.md) |
| redo 블록 | redo log block | redo 파일의 512바이트 단위. 머리 12 + 레코드 + CRC-32C 4 | [02](lessons/02-buffer-redo-mvcc.md) |

## 잠금과 트랜잭션

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 레코드 잠금 | record lock | 인덱스 레코드 하나에 거는 잠금(`X,REC_NOT_GAP`) | [03](lessons/03-locking-transactions.md) |
| 갭 잠금 | gap lock | 두 레코드 사이 간격에 거는 잠금. 그 사이 INSERT를 막음(`X,GAP`) | [03](lessons/03-locking-transactions.md) |
| 넥스트키 잠금 | next-key lock | 레코드 + 앞 갭(`X`). RR 범위 검색의 기본 | [03](lessons/03-locking-transactions.md) |
| 삽입 의도 잠금 | insert intention lock | INSERT가 갭에 거는 잠금. 갭 잠금과 충돌 | [03](lessons/03-locking-transactions.md) |
| 교착 | deadlock | 서로의 잠금을 기다리는 순환. 한쪽 롤백(1213) | [03](lessons/03-locking-transactions.md) |
| 잠금 대기 시간 초과 | lock wait timeout | 대기 한도 초과(1205). 기본으로 문장만 롤백 | [03](lessons/03-locking-transactions.md), [05](lessons/05-maintenance-recovery.md) |
| write skew | write skew | 같은 사실을 읽고 서로 다른 행을 고쳐 규칙이 깨지는 이상 | [03](lessons/03-locking-transactions.md) |
| 팬텀 읽기 | phantom read | 같은 범위를 다시 읽으면 새 행이 보이는 현상 | [03](lessons/03-locking-transactions.md) |
| 메타데이터 잠금 | metadata lock (MDL) | 테이블 정의를 보호하는 서버 계층 잠금 | [05](lessons/05-maintenance-recovery.md) |
| 암묵적 커밋 | implicit commit | DDL이 실행 전에 열린 트랜잭션을 커밋하는 것 | [05](lessons/05-maintenance-recovery.md) |
| 트랜잭션 시스템 | transaction system | 트랜잭션 ID 배정과 진행 중 목록을 맡는 InnoDB 부품 | [03](lessons/03-locking-transactions.md) |
| 교착 감지기 | deadlock detector | 대기 그래프에서 순환을 찾아 희생자를 고르는 부품 | [03](lessons/03-locking-transactions.md) |

## 옵티마이저

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 실행 계획 | execution plan | 어떤 인덱스로 읽고 어떤 순서로 조인할지 | [04](lessons/04-optimizer-execution.md) |
| 카디널리티 | cardinality | 조건을 통과할 것으로 추정한 행 수 | [04](lessons/04-optimizer-execution.md) |
| index dive | index dive | 범위 양 끝을 인덱스에서 실제로 찾아 행 수를 추정 | [04](lessons/04-optimizer-execution.md) |
| 히스토그램 | histogram | 인덱스 없는 열의 값 분포 통계 | [04](lessons/04-optimizer-execution.md) |
| 이터레이터 | iterator | 실행기의 단위(스캔, 조회, 필터, 정렬, 조인) | [04](lessons/04-optimizer-execution.md) |
| 해시 조인 | hash join | 작은 쪽으로 해시 테이블을 만들어 짝을 찾는 조인 | [04](lessons/04-optimizer-execution.md) |
| 키셋 페이지네이션 | keyset pagination | `OFFSET` 대신 마지막 키 다음부터 읽는 방식 | [04](lessons/04-optimizer-execution.md) |
| 영구 통계 | persistent statistics | `mysql.innodb_table_stats`·`innodb_index_stats`에 저장한 행 수·키 종류 수 | [04](lessons/04-optimizer-execution.md) |
| 비용 모델 | cost model | `mysql.server_cost`·`engine_cost`의 상수로 계획 비용을 셈 | [04](lessons/04-optimizer-execution.md) |
| 쿼리 변환기 | query transformer | 서브쿼리를 조인으로 바꾸는 등 같은 결과의 싼 모양으로 고치는 단계 | [04](lessons/04-optimizer-execution.md) |

## DDL·백업·복제

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| INSTANT·INPLACE·COPY | ALTER algorithm | 딕셔너리만 / 제자리 재구성 / 새 테이블로 복사 | [05](lessons/05-maintenance-recovery.md) |
| 논리 백업 | logical backup | SQL 문으로 내보낸 백업(`mysqldump`) | [05](lessons/05-maintenance-recovery.md) |
| 스냅샷 | snapshot | 한 시점의 일관된 상태. `--single-transaction` 덤프는 RR 읽기 뷰 하나로 받음 | [05](lessons/05-maintenance-recovery.md) |
| 시점 복구 | point-in-time recovery (PITR) | 백업 복원 + binlog 재적용으로 원하는 순간까지 되돌림 | [05](lessons/05-maintenance-recovery.md) |
| RPO / RTO | recovery point / time objective | 잃어도 되는 데이터 양 / 걸려도 되는 복구 시간 | [05](lessons/05-maintenance-recovery.md) |
| binlog | binary log | 커밋된 변경을 순서대로 쓴 서버 계층 로그 | [05](lessons/05-maintenance-recovery.md), [06](lessons/06-binlog-replication.md) |
| GTID | global transaction identifier | `서버UUID:번호`. 트랜잭션 고유 번호 | [05](lessons/05-maintenance-recovery.md), [06](lessons/06-binlog-replication.md) |
| 원본 | source | 쓰기를 받고 binlog를 보내는 서버(옛 이름 master) | [06](lessons/06-binlog-replication.md) |
| 복제본 | replica | binlog를 받아 다시 실행하는 서버(옛 이름 slave) | [06](lessons/06-binlog-replication.md) |
| relay log | relay log | 복제본이 받아 둔 binlog 사본 | [06](lessons/06-binlog-replication.md) |
| 복제 지연 | replication lag | 원본 커밋과 복제본 적용 사이 시간 | [06](lessons/06-binlog-replication.md) |
| 반동기 복제 | semisynchronous replication | 커밋 응답 전에 복제본의 수신 확인을 기다림. 타임아웃이면 비동기 | [06](lessons/06-binlog-replication.md) |
| errant GTID | errant GTID | 복제본에서만 실행된 트랜잭션 | [06](lessons/06-binlog-replication.md) |
| 펜싱 | fencing | 승격 후 옛 원본이 다시 쓰지 못하게 막는 것 | [06](lessons/06-binlog-replication.md) |
| 행 버전 | row version | INSTANT 열 변경 횟수. 이후 넣은 레코드 머리에 버전 표시 | [05](lessons/05-maintenance-recovery.md) |
| 온라인 변경 로그 | online alter log | INPLACE DDL 동안 들어온 DML을 모아 두었다 끝에 적용하는 임시 로그 | [05](lessons/05-maintenance-recovery.md) |
| 그룹 커밋 | group commit | flush·sync·commit 세 단계로 여러 트랜잭션의 fsync를 합치는 순서 있는 커밋 | [06](lessons/06-binlog-replication.md) |
| 덤프 스레드 | binlog dump thread | 원본에서 복제본마다 binlog를 읽어 보내는 스레드 | [06](lessons/06-binlog-replication.md) |
| 수신 스레드 | receiver (I/O) thread | 복제본에서 이벤트를 받아 relay log에 쓰는 스레드 | [06](lessons/06-binlog-replication.md) |
| 적용 워커 | applier worker | relay log의 트랜잭션을 병렬로 다시 실행하는 스레드 | [06](lessons/06-binlog-replication.md) |
| 이벤트 | binlog event | binlog의 기록 단위. 머리 19바이트 + 본문 + CRC32 | [06](lessons/06-binlog-replication.md) |

## 운영·보안

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Performance Schema | Performance Schema | 서버 안 계측. 문장·대기·잠금을 메모리 테이블로 보여 줌 | [00](lessons/00-overview-first-query.md), [07](lessons/07-production-research.md) |
| sys 스키마 | sys schema | Performance Schema를 읽기 좋게 묶은 뷰 | [07](lessons/07-production-research.md) |
| 다이제스트 | statement digest | 리터럴을 `?`로 바꿔 같은 모양 쿼리를 묶은 것 | [07](lessons/07-production-research.md) |
| 슬로 쿼리 로그 | slow query log | `long_query_time`보다 오래 걸린 문장 기록 | [07](lessons/07-production-research.md) |
| 역할 | role | 권한 묶음에 붙인 이름 | [07](lessons/07-production-research.md) |
| 최소 권한 | least privilege | 필요한 객체·동작만 허용 | [07](lessons/07-production-research.md) |
| 권한 표 | grant tables | `mysql.user`·`db`·`tables_priv`·`role_edges` 등 계정·권한 저장 표 | [07](lessons/07-production-research.md) |
| 에러 로그 | error log | 시작·종료·복구·경고 기록. 이 실습은 stderr | [07](lessons/07-production-research.md) |
