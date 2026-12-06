# 00. MySQL 개요 딥다이브 — 쿼리 한 줄이 디스크에 닿기까지

[학습 순서](../learning-path.md) · [다음: 01 저장 구조 →](01-foundations-storage.md)

[용어 사전](../glossary.md) · [공식 문서: MySQL 8.4 매뉴얼](https://dev.mysql.com/doc/refman/8.4/en/) · [InnoDB 아키텍처](https://dev.mysql.com/doc/refman/8.4/en/innodb-architecture.html) · [스토리지 엔진 구조](https://dev.mysql.com/doc/refman/8.4/en/pluggable-storage-overview.html)

**한 줄 요약:** MySQL은 **SQL을 이해하는 서버 계층**과 **데이터를 저장하는 스토리지 엔진(InnoDB)** 두 층으로 나뉩니다. 서버 계층이 쿼리를 해석하고 실행 계획을 세우면, 핸들러 API를 거쳐 InnoDB가 메모리(버퍼 풀)의 페이지를 읽고 고치며 redo 로그로 내구성을 지킵니다. 복제와 시점 복구에 쓰는 binlog는 서버 계층이 따로 씁니다.

이 강의를 마치면:

- 실습 서버를 띄우고 버전·설정·데이터 디렉터리를 직접 확인합니다.
- `/var/lib/mysql`의 파일(`ibdata1`, `*.ibd`, `#innodb_redo`, `undo_001`, `mysql-bin.*`)이 각각 무엇인지 말합니다.
- UPDATE 한 줄이 서버 계층의 어떤 단계(stage)를 지나는지 Performance Schema로 봅니다.
- NULL·콜레이션이 결과를 바꾸는 예를 실행하고 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| `mysqld` | 가게 건물 | MySQL 서버 프로세스 하나. 접속마다 스레드 하나를 붙임 |
| 커넥션 스레드 | 손님 담당 직원 | 접속 하나를 맡아 인증·쿼리 실행을 하는 스레드. 기본 한도 `max_connections=151` |
| 서버 계층 | 주문 접수·요리 계획 | 파서(문법 해석), 옵티마이저(실행 계획), 실행기(계획 실행), binlog 기록 |
| 핸들러 API | 주방 주문서 양식 | 서버 계층이 스토리지 엔진에 "행 하나 읽어 줘/써 줘"를 요청하는 공통 인터페이스 |
| 스토리지 엔진 | 주방 | 데이터를 실제로 저장하는 부품. 기본이자 사실상 표준은 InnoDB |
| 스키마(schema) | 서랍장 하나 | 테이블 묶음. MySQL에서는 `DATABASE`와 같은 말 |
| 버퍼 풀 | 작업대 | InnoDB가 디스크 페이지를 올려 두는 메모리. 이 실습은 128MiB |
| 페이지 | 장부 한 장 | InnoDB가 디스크와 메모리 사이에서 옮기는 단위. 기본 16KB |
| redo 로그 | 작업 일지 | "어느 페이지를 어떻게 고쳤나" 기록. 장애 후 고친 내용을 다시 적용 |
| undo 로그 | 수정 전 사본 | 롤백과 MVCC(옛 버전 읽기)에 쓰는 변경 전 값 |
| binlog | 거래 원장 | 서버 계층이 쓰는 변경 기록. 복제와 시점 복구(PITR)에 사용 |
| 테이블스페이스 | 장부철 | 페이지를 담은 파일. 테이블마다 `<스키마>/<테이블>.ibd` 하나 |
| 콜레이션(collation) | 정렬·비교 규칙표 | 문자열이 같은지, 어떤 순서인지 정하는 규칙. `_ci`는 대소문자 무시 |
| NULL | 빈칸(모름) | 0도 빈 문자열도 아닌 "값 없음". `=`로 비교하면 참도 거짓도 아님 |

## 2. 구조

**그림 0-1. 물리 구조: 실습 서버 한 대의 프로세스와 파일**

```mermaid
flowchart TB
    subgraph HOST["호스트 (학습자 PC·VM)"]
        CLI["mysql 클라이언트<br/>docker compose exec"]
        subgraph CTR["컨테이너 efl-mysql-lab (mysql:8.4.11)"]
            SOCK["Unix 소켓<br/>/var/run/mysqld/mysqld.sock"]
            subgraph PROC["프로세스 mysqld"]
                CT["커넥션 스레드<br/>접속마다 1개"]
                BG["백그라운드 스레드<br/>log_writer · page_flush · purge"]
                BP["버퍼 풀 128MiB<br/>16KB 페이지 8192장"]
            end
            subgraph DATA["볼륨 /var/lib/mysql"]
                IBD[("efl_lab/*.ibd<br/>테이블스페이스")]
                SYS[("ibdata1 · mysql.ibd<br/>시스템·딕셔너리")]
                REDO[("#35;innodb_redo/<br/>redo 파일 32개")]
                UNDO[("undo_001 · undo_002")]
                BIN[("mysql-bin.00000N<br/>binlog")]
            end
        end
    end
    CLI -->|"소켓 접속(호스트 포트 없음)"| SOCK
    SOCK -->|"인증 후 배정"| CT
    CT -->|"페이지 읽기·쓰기"| BP
    BG -.->|"더티 페이지 내려 쓰기"| IBD
    BG -.->|"redo 기록·fsync"| REDO
    CT -->|"커밋 시 기록"| BIN
    BP -.->|"옛 버전 기록"| UNDO
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CT,BG,BP,SOCK proc
    class IBD,SYS,REDO,UNDO,BIN store
    class CLI ext
```

이 실습의 [compose.yaml](../compose.yaml)은 호스트 포트를 열지 않습니다. 모든 접속은 `docker compose exec`로 컨테이너 안에 들어가 Unix 소켓으로 붙습니다. 내구성 설정은 운영 기본값과 같은 `innodb_flush_log_at_trx_commit=1`, `sync_binlog=1`이고 GTID를 켰습니다.

**그림 0-2. 논리 구조: 서버 계층과 InnoDB 계층**

```mermaid
flowchart LR
    APP["클라이언트<br/>SQL 문자열"] -->|"COM_QUERY"| CONN["접속·인증<br/>계정·권한"]
    subgraph SRV["서버 계층"]
        CONN -->|"문장"| PARSE["파서<br/>문법·이름 해석"]
        PARSE -->|"구문 트리"| OPT["옵티마이저<br/>통계·비용으로 계획"]
        OPT -->|"실행 계획"| EXEC["실행기<br/>이터레이터"]
        EXEC -.->|"커밋 시"| BINLOG["binlog 기록"]
    end
    EXEC -->|"핸들러 API<br/>행 읽기·쓰기"| INNO["InnoDB<br/>잠금 · MVCC · 버퍼 풀"]
    INNO -->|"페이지"| TS[("테이블스페이스<br/>.ibd")]
    INNO -.->|"변경 기록"| RL[("redo · undo")]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CONN,PARSE,OPT,EXEC,BINLOG,INNO proc
    class TS,RL store
    class APP ext
```

| 구성 요소 | 계층 | 하는 일 | 이 코스에서 깊게 보는 강의 |
| --- | --- | --- | --- |
| 접속·인증 | 서버 | 사용자@호스트 매칭, 권한 확인, 커넥션 스레드 배정 | [07](07-production-research.md) |
| 파서·옵티마이저 | 서버 | SQL을 트리로 만들고 통계·비용으로 접근 경로·조인 순서 선택 | [04](04-optimizer-execution.md) |
| 실행기 | 서버 | 계획을 이터레이터로 실행, 정렬·조인·집계 | [04](04-optimizer-execution.md) |
| binlog | 서버 | 커밋된 변경을 순서대로 기록. 복제·PITR의 원천 | [05](05-maintenance-recovery.md), [06](06-binlog-replication.md) |
| 클러스터형 인덱스 | InnoDB | 테이블 자체가 PK 순서의 B+트리 | [01](01-foundations-storage.md) |
| 버퍼 풀·redo·undo | InnoDB | 메모리 캐시, 내구성, 옛 버전 | [02](02-buffer-redo-mvcc.md) |
| 잠금 | InnoDB·서버 | 행 잠금은 InnoDB, 메타데이터 잠금(MDL)은 서버 계층 | [03](03-locking-transactions.md), [05](05-maintenance-recovery.md) |

객체는 **인스턴스(mysqld 하나) › 스키마 › 테이블 › 인덱스 › 행** 순서로 들어 있습니다. 계정(`'user'@'host'`)과 권한은 인스턴스 단위이고, `mysql` 스키마의 데이터 딕셔너리(`mysql.ibd`)에 저장됩니다.

### 2-1. 코스 지도

| 강의 | 주제 | 실측 LAB |
| --- | --- | --- |
| 00 | 개요와 첫 쿼리 | 파일·스레드·stage·NULL·콜레이션 |
| [01](01-foundations-storage.md) | 테이블스페이스·페이지·인덱스 | 순차 PK vs 무작위 PK 페이지 수, 커버링 인덱스 |
| [02](02-buffer-redo-mvcc.md) | 버퍼 풀·redo·undo·MVCC | LSN 증가, RR 읽기 뷰 시간표, history list |
| [03](03-locking-transactions.md) | 잠금·교착·재시도 | 갭 잠금 대기, deadlock 1213, write skew |
| [04](04-optimizer-execution.md) | 옵티마이저와 실행 | 편중 데이터 추정, 히스토그램, 키셋 페이지네이션 |
| [05](05-maintenance-recovery.md) | DDL·백업·복구 | MDL 줄서기, INSTANT DDL, 덤프 + binlog PITR |
| [06](06-binlog-replication.md) | binlog·GTID·복제 | 실제 복제본 구성, 지연 읽기, errant GTID |
| [07](07-production-research.md) | 운영·관측·보안 | 다이제스트, 슬로 쿼리 로그, KILL, 역할 권한 |

## 3. 동작 흐름

<a id="my01"></a>

autocommit 상태에서 `UPDATE t SET n=n+1 WHERE id=1` 한 줄이 실행되는 순서입니다. 괄호 안은 LAB 0-5에서 실제로 보이는 Performance Schema stage 이름입니다.

**그림 0-3. 동작 흐름: autocommit UPDATE 한 줄**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트 (mysql)
    participant S as 서버 계층 (커넥션 스레드)
    participant I as InnoDB
    participant R as redo 로그
    participant B as binlog
    C->>S: UPDATE t SET n=n+1 WHERE id=1
    Note over S: 권한 확인 (checking permissions)<br/>테이블 열기 (Opening tables)
    S->>I: 핸들러로 id=1 행 요청 (System lock, updating)
    I->>I: 버퍼 풀에 페이지 없으면 .ibd에서 읽기
    I->>I: 행 잠금(X) → undo에 옛 값 → 페이지 수정(더티)
    I->>R: redo 레코드를 로그 버퍼에
    S->>I: 커밋 준비 (waiting for handler commit)
    I->>R: redo prepare 기록·fsync
    S->>B: binlog에 트랜잭션 기록·fsync
    I->>R: 커밋 표시
    S-->>C: Query OK, 1 row affected
    Note over I: 더티 페이지는 나중에 백그라운드가 .ibd로 내려 씀
```

핵심은 **커밋 응답 시점에 데이터 파일(.ibd)은 아직 옛 페이지일 수 있다**는 점입니다. 장애가 나면 redo가 페이지 변경을 다시 적용하고, binlog와 redo가 같은 트랜잭션을 커밋으로 기록했는지 맞춰 봅니다(자세히는 [02](02-buffer-redo-mvcc.md)와 [06](06-binlog-replication.md)).

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 접속(이 실습) | `source databases/mysql/labs/env.sh` 후 `my -e "..."`, 표 형식은 `myl <<< "..."` |
| 버전·설정 확인 | `SELECT VERSION(), @@innodb_buffer_pool_size;`, `SHOW VARIABLES LIKE 'innodb%';` |
| 설정 바꾸기 | `SET SESSION x=...`(내 접속만), `SET GLOBAL x=...`(재시작하면 사라짐), `SET PERSIST x=...`(재시작 후에도 유지) |
| 접속 목록 | `SHOW PROCESSLIST;`, `SELECT * FROM performance_schema.processlist;` |
| 스키마·테이블 | `SHOW DATABASES;`, `SHOW TABLES;`, `SHOW CREATE TABLE t\G` |
| 상태 카운터 | `SHOW GLOBAL STATUS LIKE 'Innodb_buffer_pool%';` |
| 엔진 상세 | `SHOW ENGINE INNODB STATUS\G` |
| 메타데이터 조회 | `information_schema.TABLES`·`INNODB_TABLESPACES`·`INNODB_INDEXES` |
| 계측 | `performance_schema`(원자료), `sys` 스키마(사람이 읽기 좋은 뷰) |

## 5. LAB

저장소 루트에서 시작합니다. 첫 기동은 이미지 내려받기(약 250MB)와 초기화로 1~2분 걸립니다. 비용은 들지 않습니다.

```bash
source databases/mysql/labs/env.sh
lab_up
my_lab_schema
```

### LAB 0-1. 서버 신분증

```sql
SELECT VERSION(), @@version_comment, @@hostname, @@server_id;
SELECT @@datadir, @@innodb_page_size, @@innodb_buffer_pool_size / 1024 / 1024 AS buffer_pool_mib;
SELECT @@transaction_isolation, @@autocommit, @@character_set_server, @@collation_server;
SELECT @@innodb_flush_log_at_trx_commit, @@sync_binlog, @@log_bin, @@gtid_mode;
```

예상 출력:

<!-- lab: expect -->
```text
+-----------+------------------------------+---------------+-------------+
| VERSION() | @@version_comment            | @@hostname    | @@server_id |
+-----------+------------------------------+---------------+-------------+
| 8.4.11    | MySQL Community Server - GPL | efl-mysql-lab |        8411 |
+-----------+------------------------------+---------------+-------------+
+-----------------+--------------------+-----------------+
| @@datadir       | @@innodb_page_size | buffer_pool_mib |
+-----------------+--------------------+-----------------+
| /var/lib/mysql/ |              16384 |    128.00000000 |
+-----------------+--------------------+-----------------+
+-------------------------+--------------+------------------------+--------------------+
| @@transaction_isolation | @@autocommit | @@character_set_server | @@collation_server |
+-------------------------+--------------+------------------------+--------------------+
| REPEATABLE-READ         |            1 | utf8mb4                | utf8mb4_0900_ai_ci |
+-------------------------+--------------+------------------------+--------------------+
+----------------------------------+---------------+-----------+-------------+
| @@innodb_flush_log_at_trx_commit | @@sync_binlog | @@log_bin | @@gtid_mode |
+----------------------------------+---------------+-----------+-------------+
|                                1 |             1 |         1 | ON          |
+----------------------------------+---------------+-----------+-------------+
```

격리 수준 기본값은 `REPEATABLE-READ`, 문자셋 기본값은 `utf8mb4`입니다. 내구성 설정 두 개가 모두 1이므로 커밋 응답을 받은 트랜잭션은 redo와 binlog가 디스크에 동기화된 뒤입니다.

### LAB 0-2. 데이터 디렉터리의 파일

```bash
mysh 'cd /var/lib/mysql && ls -1d ibdata1 mysql.ibd undo_00* "#innodb_redo" "#innodb_temp" "#ib_16384_0.dblwr" mysql-bin.index'
mysh 'ls /var/lib/mysql/#innodb_redo | wc -l'
my -N -e "SELECT @@innodb_redo_log_capacity DIV 1024 DIV 1024 AS redo_mib"
```

예상 출력:

<!-- lab: expect -->
```text
#ib_16384_0.dblwr
#innodb_redo
#innodb_temp
ibdata1
mysql-bin.index
mysql.ibd
undo_001
undo_002
32
100
```

| 파일 | 하는 일 |
| --- | --- |
| `ibdata1` | 시스템 테이블스페이스. 변경 버퍼 등. 테이블 데이터는 기본적으로 여기 두지 않음(`innodb_file_per_table=ON`) |
| `mysql.ibd` | 데이터 딕셔너리(테이블·열·인덱스 정의)와 계정·권한 |
| `undo_001`, `undo_002` | undo 테이블스페이스 2개(기본값) |
| `#innodb_redo/` | redo 파일 32개. 합계 용량은 `innodb_redo_log_capacity`(기본 100MiB) |
| `#ib_16384_0.dblwr` | doublewrite 버퍼. 페이지를 쓰다 끊겨 반쪽만 쓰인 페이지(torn page)를 복구하는 사본 |
| `mysql-bin.00000N` | binlog. `mysql-bin.index`가 목록 |

이제 테이블을 하나 만들고 테이블스페이스 파일이 생기는 것을 봅니다.

```bash
myl <<'SQL'
CREATE TABLE first_table (id BIGINT PRIMARY KEY, label VARCHAR(40) NOT NULL) ENGINE=InnoDB;
SELECT NAME, SPACE_TYPE, PAGE_SIZE FROM information_schema.INNODB_TABLESPACES WHERE NAME LIKE 'efl_lab/%';
SQL
mysh 'ls -l /var/lib/mysql/efl_lab/ | awk "NR>1 {print \$5, \$9}"'
```

예상 출력:

<!-- lab: expect -->
```text
+---------------------+------------+-----------+
| NAME                | SPACE_TYPE | PAGE_SIZE |
+---------------------+------------+-----------+
| efl_lab/first_table | Single     |     16384 |
+---------------------+------------+-----------+
114688 first_table.ibd
```

빈 테이블도 파일이 0바이트가 아닙니다. 파일 헤더·인덱스 루트 페이지 같은 관리용 페이지를 처음부터 잡아 두기 때문입니다.

### LAB 0-3. 백그라운드 스레드

그림 0-1의 백그라운드 스레드가 실제로 있는지 봅니다.

```sql
SELECT NAME FROM performance_schema.threads
WHERE NAME IN ('thread/innodb/log_writer_thread', 'thread/innodb/log_flusher_thread',
               'thread/innodb/page_flush_coordinator_thread', 'thread/innodb/srv_purge_thread',
               'thread/innodb/srv_master_thread', 'thread/sql/signal_handler')
ORDER BY NAME;
```

예상 출력:

<!-- lab: expect -->
```text
+---------------------------------------------+
| NAME                                        |
+---------------------------------------------+
| thread/innodb/log_flusher_thread            |
| thread/innodb/log_writer_thread             |
| thread/innodb/page_flush_coordinator_thread |
| thread/innodb/srv_master_thread             |
| thread/innodb/srv_purge_thread              |
| thread/sql/signal_handler                   |
+---------------------------------------------+
```

`log_writer`·`log_flusher`는 redo를 파일에 쓰고 fsync하는 스레드, `page_flush_coordinator`는 더티 페이지를 데이터 파일로 내려 쓰는 스레드, `srv_purge`는 더 이상 필요 없는 undo를 지우는 스레드입니다.

### LAB 0-4. 첫 쿼리와 SQL의 의미: NULL과 콜레이션

```sql
CREATE TABLE semantics (
  id BIGINT PRIMARY KEY,
  label VARCHAR(40) NOT NULL,
  amount DECIMAL(10,2) NULL
) ENGINE=InnoDB;
INSERT INTO semantics VALUES (1,'Alice',10.00), (2,'alice',NULL), (3,'Bob',0.00), (4,'ALICE',20.00);

SELECT COUNT(*), COUNT(amount), SUM(amount), AVG(amount) FROM semantics;
SELECT GROUP_CONCAT(id ORDER BY id) AS label_eq_alice FROM semantics WHERE label = 'alice';
SELECT GROUP_CONCAT(id ORDER BY id) AS label_binary FROM semantics WHERE label = 'alice' COLLATE utf8mb4_0900_as_cs;
SELECT COUNT(*) AS eq_null FROM semantics WHERE amount = NULL;
SELECT GROUP_CONCAT(id ORDER BY id) AS is_null FROM semantics WHERE amount IS NULL;
SELECT GROUP_CONCAT(id ORDER BY id) AS zero FROM semantics WHERE amount = 0;
```

예상 출력:

<!-- lab: expect -->
```text
+----------+---------------+-------------+-------------+
| COUNT(*) | COUNT(amount) | SUM(amount) | AVG(amount) |
+----------+---------------+-------------+-------------+
|        4 |             3 |       30.00 |   10.000000 |
+----------+---------------+-------------+-------------+
+----------------+
| label_eq_alice |
+----------------+
| 1,2,4          |
+----------------+
+--------------+
| label_binary |
+--------------+
| 2            |
+--------------+
+---------+
| eq_null |
+---------+
|       0 |
+---------+
+---------+
| is_null |
+---------+
| 2       |
+---------+
+------+
| zero |
+------+
| 3    |
+------+
```

읽는 법:

- `COUNT(*)`는 행 수 4, `COUNT(amount)`는 NULL을 뺀 3입니다. `AVG`도 NULL을 빼고 3개로 나눠 10입니다. NULL을 0으로 여기면 7.5라고 잘못 계산합니다.
- 기본 콜레이션 `utf8mb4_0900_ai_ci`는 대소문자를 무시하므로(`ci`) `'alice'`가 1·2·4번과 모두 같습니다. 대소문자를 구분하는 `as_cs`로 비교하면 2번만 남습니다. UNIQUE 인덱스도 같은 규칙을 따르므로 `ci` 열에는 `Alice`와 `alice`를 동시에 넣을 수 없습니다.
- `amount = NULL`은 참이 아니라 NULL(모름)이 되어 0행입니다. NULL은 `IS NULL`로만 찾습니다.

### LAB 0-5. UPDATE 한 줄이 지나는 단계

Performance Schema의 stage 계측을 켜고(재시작 전까지 유지) UPDATE 한 줄의 단계를 봅니다. 그림 0-3과 비교합니다.

```sql
UPDATE performance_schema.setup_instruments SET ENABLED='YES', TIMED='YES' WHERE NAME LIKE 'stage/sql/%';
UPDATE performance_schema.setup_consumers SET ENABLED='YES' WHERE NAME LIKE 'events_stages%';
UPDATE semantics SET amount = amount + 1 WHERE id = 1;
SELECT SUBSTRING_INDEX(s.EVENT_NAME, '/', -1) AS stage
FROM performance_schema.events_stages_history_long s
JOIN performance_schema.events_statements_history st
  ON s.THREAD_ID = st.THREAD_ID AND s.NESTING_EVENT_ID = st.EVENT_ID
WHERE st.THREAD_ID = PS_CURRENT_THREAD_ID() AND st.SQL_TEXT LIKE 'UPDATE semantics%'
ORDER BY s.EVENT_ID;
```

예상 출력:

<!-- lab: expect -->
```text
+--------------------------------------+
| stage                                |
+--------------------------------------+
| starting                             |
| Executing hook on transaction begin. |
| starting                             |
| checking permissions                 |
| Opening tables                       |
| init                                 |
| System lock                          |
| updating                             |
| end                                  |
| query end                            |
| waiting for handler commit           |
| closing tables                       |
| freeing items                        |
| cleaning up                          |
+--------------------------------------+
```

`checking permissions`(권한) → `Opening tables`(테이블 정의 열기) → `System lock`(테이블 잠금·핸들러 준비) → `updating`(InnoDB에서 행을 찾아 수정) → `waiting for handler commit`(redo·binlog 커밋) 순서입니다. 느린 쿼리가 어느 단계에 오래 머무는지 보는 것이 [07](07-production-research.md)의 진단 출발점입니다.

### 정리

```bash
myl <<< "DROP TABLE first_table, semantics;"
```

환경은 다음 강의에서 계속 씁니다. 완전히 지우려면 `lab_down`을 실행합니다(컨테이너와 볼륨 삭제).

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| `innodb_page_size`(기본 16KB)는 초기화 때만 정함 | 모든 테이블스페이스 파일 형식이 페이지 크기에 묶임 | 바꾸려면 새 인스턴스를 만들고 데이터를 옮김 |
| `lower_case_table_names`도 초기화 때만 정함 | 데이터 딕셔너리의 이름 비교 규칙이 고정됨 | 리눅스 기본 0(대소문자 구분). 윈도우에서 옮겨 올 때 미리 확인 |
| `max_connections` 기본 151(이 실습 30) | 접속마다 스레드·메모리를 씀 | 커넥션 풀을 쓰고, 넘치면 `ERROR 1040 Too many connections` |
| `SET GLOBAL`은 재시작하면 사라짐 | 런타임 값만 바꿈 | 유지하려면 `SET PERSIST`(`mysqld-auto.cnf`에 저장) 또는 설정 파일 |
| `utf8`은 `utf8mb3`의 옛 별칭 | 한 글자 3바이트까지라 이모지 등 4바이트 문자를 못 넣음 | 항상 `utf8mb4` |
| 많은 DDL은 암묵적 커밋 | `CREATE`/`ALTER`/`DROP` 전에 열린 트랜잭션을 커밋함 | DDL과 DML을 한 트랜잭션으로 묶었다고 가정하지 않음([05](05-maintenance-recovery.md)) |
| 공식 Docker 이미지는 서버 최소 패키지 | `mysql-community-server-minimal`이라 `mysqlbinlog`가 없음(LAB 5-6에서 확인) | binlog는 `SHOW BINLOG EVENTS`나 복제 기능으로 다룸 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `lab_up`이 `FAIL: mysql 기동 실패` | Docker 데몬이 꺼졌거나 메모리 부족 | `docker info`, `docker compose -f databases/mysql/compose.yaml logs --tail=50 mysql` |
| 첫 기동 직후 접속은 되는데 바로 끊김 | 초기화용 임시 서버(`--skip-networking`)가 내려가는 중 | `my -N -e "SELECT @@skip_networking"`가 0이 될 때까지 대기(`lab_up`이 함) |
| `ERROR 1049 Unknown database 'efl_lab'` | 개인 스키마가 없음 | `my_lab_schema` |
| 한글이 `?`나 깨진 글자로 저장됨 | 접속 문자셋이 `latin1` | `SELECT @@character_set_connection;` → `utf8mb4`가 아니면 클라이언트에 `--default-character-set=utf8mb4` |
| `ERROR 1040 Too many connections` | `max_connections` 초과 | `SHOW GLOBAL STATUS LIKE 'Threads_connected';`, `SHOW PROCESSLIST;` |

## 확인 문제

1. 커밋 응답을 받은 직후 `.ibd` 파일에는 바뀐 값이 들어 있나요? 장애가 나면 바뀐 값은 어떻게 살아남나요?
2. MySQL에서 행 잠금과 메타데이터 잠금(MDL)은 각각 어느 계층이 관리하나요?
3. `SELECT AVG(amount)`가 7.5가 아니라 10인 이유는?
4. `label` 열에 UNIQUE 인덱스를 걸면 `'Alice'`와 `'alice'`를 함께 넣을 수 있나요?

<details><summary>답 보기</summary>

1. 아닐 수 있습니다. 커밋 시점에 보장되는 것은 redo(와 binlog)의 디스크 동기화입니다. 페이지는 버퍼 풀에서 더티 상태로 남아 있다가 나중에 내려 쓰입니다. 장애 후 재시작하면 InnoDB가 redo를 다시 적용해 바뀐 값을 복구합니다.
2. 행 잠금은 InnoDB, MDL은 서버 계층입니다. 그래서 `performance_schema.data_locks`(InnoDB)와 `performance_schema.metadata_locks`(서버)를 따로 봅니다.
3. 집계 함수는 NULL을 건너뜁니다. 값이 있는 3행(10.00, 0.00, 20.00)의 평균이라 10입니다.
4. 기본 콜레이션(`utf8mb4_0900_ai_ci`)에서는 둘이 같은 값이므로 두 번째 INSERT가 `ERROR 1062 Duplicate entry`로 실패합니다. 구분하려면 열을 `_as_cs`나 `_bin` 콜레이션으로 만듭니다.

</details>

---

[학습 순서](../learning-path.md) · [다음: 01 저장 구조 →](01-foundations-storage.md)
