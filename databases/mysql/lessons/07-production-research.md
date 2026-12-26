# 07. 운영·관측·보안 딥다이브 — 느린 원인을 찾고 권한을 좁히기

[← 06 binlog·GTID·복제](06-binlog-replication.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)

[용어 사전](../glossary.md) · [공식 문서: Performance Schema](https://dev.mysql.com/doc/refman/8.4/en/performance-schema.html) · [sys 스키마](https://dev.mysql.com/doc/refman/8.4/en/sys-schema.html) · [슬로 쿼리 로그](https://dev.mysql.com/doc/refman/8.4/en/slow-query-log.html) · [KILL](https://dev.mysql.com/doc/refman/8.4/en/kill.html) · [역할](https://dev.mysql.com/doc/refman/8.4/en/roles.html) · [접근 제어](https://dev.mysql.com/doc/refman/8.4/en/access-control.html)

느린 쿼리가 계산 중인지 다른 작업의 잠금이 풀리길 기다리는지부터 구분합니다. **`performance_schema`**의 기록과 이를 정리한 `sys` 뷰에서 대기의 원인을 찾아야 `KILL`로 엉뚱한 연결을 끊는 일을 피할 수 있습니다.

이 강의를 마치면:

- 쿼리 다이제스트로 "가장 많이 훑는 쿼리"를 찾고 인덱스 없는 쿼리를 `sys`로 골라냅니다.
- 슬로 쿼리 로그를 켜고 한 줄을 읽습니다.
- 잠금을 쥔 원인 세션을 찾아 `KILL`하고, `KILL QUERY`와 `KILL`의 차이를 봅니다.
- 역할로 뷰만 읽는 분석 계정을 만들고 허용·거부를 모두 시험합니다.
- 관측·보안 부품(performance_schema·sys·슬로 쿼리 로그·에러 로그·권한 시스템)이 각각 메모리에 있는지 파일로 남는지 구분합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Performance Schema | 계기판 원자료 | 어떤 쿼리가 얼마나 오래 실행되고 무엇을 기다리는지 기록해 표로 보여 주는 MySQL 기능. 기본으로 켜져 있습니다. |
| sys 스키마 | 계기판 요약 화면 | Performance Schema를 사람이 읽기 좋게 묶은 뷰·프로시저 |
| 다이제스트 | 같은 모양 쿼리 묶음 | 리터럴을 `?`로 바꾼 정규화 문장. 호출 수·총 시간·훑은 행 수를 모음 |
| 슬로 쿼리 로그 | 지각 기록부 | `long_query_time`(기본 10초)보다 오래 걸린 문장을 파일에 기록 |
| 에러 로그 | 사건 일지 | 시작·종료·크래시 복구·경고. 컨테이너에서는 `docker logs` |
| `KILL QUERY` | 지금 하던 일만 멈춤 | 실행 중인 문장만 중단, 접속과 트랜잭션은 유지 |
| `KILL` | 손님 내보내기 | 접속을 끊고 열린 트랜잭션을 롤백 |
| 계정 | 출입증 | `'사용자'@'호스트'`. 같은 이름도 호스트가 다르면 다른 계정 |
| 역할(role) | 직무 권한 묶음 | 권한 묶음에 이름을 붙여 여러 계정에 부여 |
| `USER()` vs `CURRENT_USER()` | 내가 댄 이름 vs 인정된 출입증 | 접속 시 보낸 사용자@실제 호스트 vs 인증에 쓰인 계정(`'ana'@'%'`) |
| 최소 권한 | 필요한 문만 열쇠 | 앱·사람마다 필요한 객체·동작만 허용 |

## 2. 구조

**그림 7-1. 물리 구조: 관측 자료가 있는 곳**

```mermaid
flowchart TB
    OP["운영자·모니터링<br/>docker compose exec"]
    subgraph CTR["컨테이너 efl-mysql-lab"]
        subgraph PROC["mysqld"]
            PS["performance_schema<br/>메모리 테이블 (재시작 시 초기화)"]
            SYS["sys 스키마<br/>뷰·프로시저"]
            THR["커넥션 스레드<br/>processlist"]
        end
        SLOW[("/var/lib/mysql/<br/>efl-mysql-lab-slow.log")]
        GRANT[("mysql.ibd<br/>계정·역할·권한")]
    end
    ERR[("컨테이너 stderr<br/>docker logs = 에러 로그")]
    OP -->|"SELECT"| SYS
    SYS -->|"집계"| PS
    THR -.->|"계측"| PS
    THR -.->|"long_query_time 초과"| SLOW
    PROC -.->|"경고·크래시 복구"| ERR
    THR -->|"접속 시 권한 확인"| GRANT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class PS,SYS,THR proc
    class SLOW,GRANT,ERR store
    class OP ext
```

Performance Schema는 메모리에만 있어 재시작하면 비워집니다. 오래 보관할 지표는 모니터링 도구(Prometheus mysqld_exporter, PMM 등)가 주기적으로 가져가 저장합니다([온프레미스 모니터링 코스](../../../observability/onprem-monitoring/README.md)).

**그림 7-2. 논리 구조: 계정·역할·권한·객체 (LAB 7-4)**

```mermaid
flowchart LR
    ANA["계정 'ana'@'%'"] -->|"DEFAULT ROLE"| ROLE["역할 analyst"]
    ROLE -->|"SELECT"| VIEW["뷰 efl_lab.v_customer_total<br/>DEFINER = root"]
    VIEW -->|"정의자 권한으로 읽음"| TBL[("테이블 efl_lab.orders")]
    ANA -.->|"직접 SELECT 거부 1142"| TBL
    APP["계정 'app'@'10.0.%'"] -->|"SELECT·INSERT·UPDATE"| TBL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class ANA,APP proc
    class ROLE,VIEW ctrl
    class TBL store
```

| 관측 질문 | 먼저 볼 곳 |
| --- | --- |
| 어떤 쿼리가 가장 많이 훑나·오래 걸리나 | `performance_schema.events_statements_summary_by_digest`, `sys.statement_analysis` |
| 인덱스 없이 도는 쿼리 | `sys.statements_with_full_table_scans` |
| 지금 누가 무엇을 하나 | `sys.session`, `performance_schema.processlist` |
| 누가 누구를 막나 | `sys.innodb_lock_waits`(행), `sys.schema_table_lock_waits`(MDL) |
| 쿼리가 어느 단계에 머무나 | `events_stages_history_long`([00강 LAB 0-5](00-overview-first-query.md)) |
| 안 쓰는 인덱스 | `sys.schema_unused_indexes` |

### 2-1. 컴포넌트별 상세

관측과 보안에 쓰는 부품을 나눕니다. 무엇이 메모리에만 있고(재시작하면 사라짐) 무엇이 파일로 남는지가 운영에서 가장 먼저 알아야 할 차이입니다.

#### performance_schema

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 문장·스테이지·대기·잠금·메모리·접속을 서버 안에서 계측합니다 |
| 구조 | 계측기(`setup_instruments`, 무엇을 잴지) → 소비자(`setup_consumers`, 어느 표에 쌓을지) → 표(현재·최근 이력·요약). 문장은 리터럴을 `?`로 바꾼 **다이제스트**로 묶어 요약 |
| 동작 | 서버 시작 때 크기를 정한 메모리에 씁니다. 요약 표가 가득 차면 새 다이제스트는 "기타" 한 줄로 몰립니다 |
| 저장 형식 | 메모리 전용. 재시작하면 비워집니다. 데이터 디렉터리의 `performance_schema/*.sdi`는 표 정의일 뿐 데이터가 아닙니다 |
| 기본값과 제약 | 다이제스트 요약 최대 10,000줄(`performance_schema_digests_size`), 다이제스트 문장 1,024바이트까지 |
| 관측 | `events_statements_summary_by_digest`(LAB 7-1), `data_locks`([03](03-locking-transactions.md)), `metadata_locks`([05](05-maintenance-recovery.md)) |

#### sys 스키마

| 칸 | 내용 |
| --- | --- |
| 하는 일 | performance_schema와 `information_schema`를 사람이 읽기 쉬운 뷰·프로시저로 묶습니다 |
| 구조 | 뷰(`statement_analysis`, `innodb_lock_waits`, `schema_unused_indexes` …) + 같은 이름에 `x$`가 붙은 원값 뷰 + 설정 프로시저 |
| 동작 | 조회할 때마다 아래 표를 읽어 계산합니다. 시간·바이트를 `1.2 s`, `3.4 MiB`처럼 바꿔 보여 줍니다 |
| 저장 형식 | 정의만 데이터 사전에 있음. 자기 데이터는 없습니다 |
| 기본값과 제약 | 다른 도구에 넘길 때는 숫자가 그대로인 `x$` 뷰를 씁니다 |
| 관측 | LAB 7-1·7-3 |

#### 슬로 쿼리 로그

| 칸 | 내용 |
| --- | --- |
| 하는 일 | `long_query_time`보다 오래 걸린 문장을 파일에 남깁니다. 재시작 뒤에도 남는 유일한 문장 기록입니다 |
| 구조 | 서버 계층 로거. 출력 대상 `log_output`(FILE·TABLE) |
| 동작 | 문장이 끝난 뒤 조건(시간, 선택적으로 인덱스 미사용)을 보고 한 항목을 씁니다 |
| 저장 형식 | 텍스트. 항목 하나 = `# Time:` → `# User@Host:` → `# Query_time: … Lock_time: … Rows_sent: … Rows_examined: …` → `SET timestamp=…;` → 문장. `log_slow_extra=ON`이면 읽은 바이트·정렬·임시 표 같은 항목이 한 줄 더 붙습니다. `log_output=TABLE`이면 `mysql.slow_log`(CSV 엔진, `mysql/slow_log.CSV`) |
| 기본값과 제약 | 기본 꺼짐, `long_query_time=10`초. 문장 리터럴(개인정보 가능)이 그대로 남습니다 |
| 관측 | LAB 7-2 |

#### 에러 로그

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 시작·종료, 장애 복구, 경고, 교착(설정 시)을 남깁니다 |
| 구조 | 로그 구성 요소(`log_error_services`) → 출력. 최근 항목은 메모리 표에도 |
| 동작 | 장애 뒤 `Starting crash recovery`부터 `Apply batch completed`까지가 redo 재적용 과정입니다([02](02-buffer-redo-mvcc.md)) |
| 저장 형식 | 이 실습은 `log_error=stderr` → `docker logs`로 봅니다. 파일로 두면 텍스트 한 줄에 시각·스레드·`[Warning]`·`[MY-코드]`·`[하위 시스템]`·내용 |
| 기본값과 제약 | `log_error_verbosity=2`(오류·경고) |
| 관측 | `docker compose logs mysql`, `performance_schema.error_log` |

#### 권한 시스템

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 접속(인증)과 문장마다의 권한 검사(인가)를 합니다 |
| 구조 | 권한 표(`mysql.user`·`db`·`tables_priv`·`columns_priv`, 역할은 `role_edges`·`default_roles`) + 메모리 ACL 캐시 |
| 동작 | `GRANT`·`CREATE ROLE`이 표와 캐시를 함께 고칩니다(표를 직접 고쳤을 때만 `FLUSH PRIVILEGES`). 역할은 `SET ROLE`이나 기본 역할로 켜야 적용됩니다 |
| 저장 형식 | 데이터 사전 `mysql.ibd` 안의 InnoDB 표. 비밀번호는 인증 플러그인 해시로 저장 |
| 기본값과 제약 | 인증 기본 `caching_sha2_password`. 뷰는 기본으로 정의자(`DEFINER`) 권한으로 실행됩니다(LAB 7-4) |
| 관측 | `SHOW GRANTS FOR 'ana'@'%' USING analyst`, `information_schema.USER_PRIVILEGES` |

## 3. 동작 흐름

<a id="my13"></a>

**그림 7-3. 동작 흐름: "DB가 느려요" 대응 순서 (LAB 7-1~7-3)**

```mermaid
sequenceDiagram
    autonumber
    participant U as 운영자
    participant SYS as sys·performance_schema
    participant DB as mysqld
    U->>SYS: 지금 상황: sys.session, innodb_lock_waits
    alt 잠금 대기가 쌓임
        SYS-->>U: blocking_pid와 그 세션의 쿼리·트랜잭션 시작 시각
        U->>DB: 원인 확인 후 KILL blocking_pid
        DB-->>U: 원인 트랜잭션 롤백, 대기 해소
    else 특정 쿼리가 무거움
        SYS-->>U: 다이제스트별 훑은 행 수·시간 상위
        U->>DB: EXPLAIN ANALYZE로 계획 확인
        U->>DB: 인덱스·쿼리 수정 (04강)
    end
    U->>SYS: 같은 지표로 회복 확인
```

| 증상 | 경쟁 가설 | 가설을 가르는 관측 |
| --- | --- | --- |
| 커밋이 느려짐 | redo·binlog fsync 지연, 반동기 ACK 대기 | `Innodb_os_log_fsyncs` 시간, `Rpl_semi_sync_source_no_tx`, 저장 장치 지연 |
| SELECT가 느려짐 | 계획 변경, 버퍼 풀 부족, 잠금·MDL 대기 | 다이제스트의 행 수 변화, `Innodb_buffer_pool_reads`, `sys.schema_table_lock_waits` |
| 디스크가 차오름 | 데이터 증가, undo(긴 트랜잭션), binlog 보관, DDL 임시 공간 | 파일별 크기, history list, `binlog_expire_logs_seconds` |
| 접속 거부 | `max_connections` 초과, 커넥션 누수 | `Threads_connected`, `sys.session`의 오래된 Sleep 접속 |
| 교착 증가 | 접근 순서 변화, 인덱스 변경으로 잠금 범위 확대 | `innodb_print_all_deadlocks` 로그, 해당 쿼리 계획 |

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 다이제스트 상위 | `SELECT * FROM sys.statement_analysis LIMIT 10;` |
| 전체 스캔 쿼리 | `SELECT * FROM sys.statements_with_full_table_scans;` |
| 다이제스트 초기화 | `TRUNCATE performance_schema.events_statements_summary_by_digest;` |
| 슬로 로그 | `SET GLOBAL slow_query_log = ON; SET GLOBAL long_query_time = 0.5;` |
| 인덱스 안 쓴 쿼리도 기록 | `SET GLOBAL log_queries_not_using_indexes = ON;` |
| 접속·트랜잭션 | `SELECT * FROM sys.session;`, `information_schema.INNODB_TRX` |
| 문장만 중단 / 접속 종료 | `KILL QUERY <id>;` / `KILL <id>;` |
| 문장 시간 상한 | `SELECT /*+ MAX_EXECUTION_TIME(1000) */ ...`, `SET SESSION max_execution_time = 1000;`(SELECT만) |
| 역할 | `CREATE ROLE r; GRANT SELECT ON db.v TO r; GRANT r TO u; SET DEFAULT ROLE r TO u;` |
| 권한 확인 | `SHOW GRANTS FOR 'u'@'%';`, `SHOW GRANTS FOR 'u'@'%' USING 'r';` |
| 비밀번호 정책 | `validate_password` 컴포넌트, `ALTER USER ... PASSWORD EXPIRE INTERVAL 90 DAY` |
| TLS 강제 | `ALTER USER 'u'@'%' REQUIRE SSL;`, 서버 `require_secure_transport=ON` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　접속 주체와 실행 중인 요청 → 허용된 작업과 실패 근거

1. **Skydive에 요청** “이 실습에서 ‘접속 주체와 실행 중인 요청’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. 다이제스트로 무거운 쿼리 찾기’입니다.
3. **결과 확인** **허용된 작업과 실패 근거**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 다이제스트 표에서 SUM&#95;ROWS&#95;EXAMINED가 가장 큰 쿼리와 SUM&#95;TIMER&#95;WAIT가 가장 큰 쿼리가 다를 수 있나요?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 2 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/mysql/labs/env.sh
lab_up
```

### LAB 7-1. 다이제스트로 무거운 쿼리 찾기

인덱스 있는 조회와 없는 조회를 5번씩 섞어 실행하고 다이제스트를 봅니다.

```bash
myl <<'SQL'
SET SESSION cte_max_recursion_depth = 10000;
CREATE TABLE orders (id BIGINT PRIMARY KEY, customer_id INT NOT NULL, memo VARCHAR(20) NOT NULL,
                     total INT NOT NULL, KEY ix_customer (customer_id)) ENGINE=InnoDB;
INSERT INTO orders
WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM s WHERE n < 10000)
SELECT n, n % 100, CONCAT('m', n % 50), n % 1000 FROM s;
CREATE VIEW v_customer_total AS SELECT customer_id, SUM(total) AS total FROM orders GROUP BY customer_id;
SQL
my -e "TRUNCATE performance_schema.events_statements_summary_by_digest"
for i in 1 2 3 4 5; do
  my efl_lab -e "SELECT COUNT(*) FROM orders WHERE memo = 'm$i'; SELECT total FROM orders WHERE customer_id = $i LIMIT 1;" > /dev/null
done
myl <<'SQL'
SELECT LEFT(DIGEST_TEXT, 52) AS digest_text, COUNT_STAR AS calls, SUM_ROWS_EXAMINED AS rows_examined, SUM_NO_INDEX_USED AS no_index
FROM performance_schema.events_statements_summary_by_digest
WHERE SCHEMA_NAME = 'efl_lab' AND DIGEST_TEXT LIKE 'SELECT%orders%' ORDER BY SUM_ROWS_EXAMINED DESC;
SELECT query, exec_count, no_index_used_count FROM sys.statements_with_full_table_scans
WHERE db = 'efl_lab' AND query LIKE '%orders%';
SQL
```

예상 출력:

<!-- lab: expect -->
```text
+------------------------------------------------------+-------+---------------+----------+
| digest_text                                          | calls | rows_examined | no_index |
+------------------------------------------------------+-------+---------------+----------+
| SELECT COUNT ( * ) FROM `orders` WHERE `memo` = ?    |     5 |         50000 |        5 |
| SELECT `total` FROM `orders` WHERE `customer_id` = ? |     5 |             5 |        0 |
+------------------------------------------------------+-------+---------------+----------+
+---------------------------------------------------+------------+---------------------+
| query                                             | exec_count | no_index_used_count |
+---------------------------------------------------+------------+---------------------+
| SELECT COUNT ( * ) FROM `orders` WHERE `memo` = ? |          5 |                   5 |
+---------------------------------------------------+------------+---------------------+
```

`memo = 'm1'`부터 `'m5'`까지 값은 달라도 같은 다이제스트(`memo` = ?)로 묶였습니다. 5번 호출에 5만 행을 훑었고 5번 모두 인덱스를 쓰지 않았습니다. 같은 횟수의 `customer_id` 조회는 5행만 읽었습니다. 운영에서는 이 표를 `SUM_TIMER_WAIT`(총 시간) 순으로도 보고, **총 시간 상위 다이제스트**부터 고칩니다. 한 번은 빨라도 초당 수천 번 불리는 쿼리가 총 시간 1위인 경우가 많습니다.

### LAB 7-2. 슬로 쿼리 로그

```bash
my -e "SET GLOBAL slow_query_log = ON; SET GLOBAL long_query_time = 0.5;"
my efl_lab -e "SELECT SLEEP(0.7) AS slow_one" > /dev/null
mysh 'f=$(mysql -uroot -N -e "SELECT @@slow_query_log_file"); echo "$f"; grep -B4 "SLEEP(0.7) AS slow_one" "$f" | grep -E "^# Query_time|^SELECT" | tail -2' \
  | sed -E 's/(Query_time: 0\.7)[0-9]*/\1../; s/Lock_time: [0-9.]+/Lock_time: N/'
my -e "SET GLOBAL slow_query_log = OFF; SET GLOBAL long_query_time = 10;"
```

예상 출력:

<!-- lab: expect -->
```text
/var/lib/mysql/efl-mysql-lab-slow.log
# Query_time: 0.7..  Lock_time: N Rows_sent: 1  Rows_examined: 1
SELECT SLEEP(0.7) AS slow_one;
```

한 항목은 `# Query_time`(걸린 시간), `Lock_time`(잠금 대기), `Rows_sent`(보낸 행), `Rows_examined`(훑은 행)와 문장으로 이뤄집니다. `Rows_examined`가 `Rows_sent`보다 훨씬 크면 인덱스를 의심합니다. `long_query_time`을 0으로 두면 모든 문장이 기록되어 디스크와 성능을 크게 쓰므로 짧은 진단 시간에만 낮춥니다. 로그에는 쿼리 리터럴(개인정보가 들어 있을 수 있음)이 그대로 남습니다.

### LAB 7-3. 원인 세션 찾아 KILL

세션 A가 행을 잠근 채 오래 머물고, B가 그 행을 고치려고 기다립니다. 먼저 B의 대기만 `KILL QUERY`로 끊고, 다시 기다리게 한 뒤 원인 A를 `KILL`합니다.

```bash
myl <<< "CREATE TABLE acct (id INT PRIMARY KEY, balance INT NOT NULL) ENGINE=InnoDB; INSERT INTO acct VALUES (1, 100);"
my -N efl_lab -e "START TRANSACTION; UPDATE acct SET balance = balance - 50 WHERE id = 1; DO SLEEP(30); COMMIT;" \
  > "${LAB_TMP:-/tmp}/a.out" 2>&1 &
sleep 0.5
my efl_lab -e "UPDATE acct SET balance = balance + 1 WHERE id = 1" > "${LAB_TMP:-/tmp}/b1.out" 2>&1 &
sleep 1
read -r WAIT_PID BLOCK_PID < <(my -N -e "SELECT waiting_pid, blocking_pid FROM sys.innodb_lock_waits LIMIT 1")
my -N -e "SELECT '대기 쿼리', waiting_query, '원인 쿼리', blocking_query FROM sys.innodb_lock_waits"
my -e "KILL QUERY $WAIT_PID"
sleep 0.5
echo "B(KILL QUERY 당함): $(cat "${LAB_TMP:-/tmp}/b1.out")"
my -N efl_lab -e "UPDATE acct SET balance = balance + 1 WHERE id = 1; SELECT 'B 두 번째 시도 완료'" &
sleep 1
my -e "KILL $BLOCK_PID"
wait
echo "A(KILL 당함): $(cat "${LAB_TMP:-/tmp}/a.out" | head -1)"
myl <<< "SELECT balance FROM acct WHERE id = 1;"
```

예상 출력:

<!-- lab: expect -->
```text
대기 쿼리	UPDATE acct SET balance = balance + 1 WHERE id = 1	원인 쿼리	DO SLEEP(30)
B(KILL QUERY 당함): ERROR 1317 (70100) at line 1: Query execution was interrupted
B 두 번째 시도 완료
A(KILL 당함): ERROR 2013 (HY000) at line 1: Lost connection to MySQL server during query
+---------+
| balance |
+---------+
|     101 |
+---------+
```

`sys.innodb_lock_waits`가 대기 쿼리와 원인 쿼리를 한 줄로 보여 줍니다. 원인 쪽이 `DO SLEEP(30)`처럼 **잠금과 상관없어 보이는 문장**이거나 아무것도 안 하는 `Sleep` 접속(앱이 커밋을 잊음)인 경우가 흔합니다. `KILL QUERY`로 B의 대기만 끊으면 B는 `ERROR 1317`을 받고 원인은 그대로입니다. 원인 A를 `KILL`하면 A의 트랜잭션(−50)이 롤백되고, 기다리던 B의 두 번째 시도(+1)가 진행되어 최종 잔액은 101입니다. `KILL`은 되돌릴 수 없는 조치이므로 원인 세션의 트랜잭션 시작 시각·고친 행 수(`INNODB_TRX`)를 보고 판단합니다. 큰 트랜잭션을 죽이면 롤백에 그만큼 시간이 걸립니다.

### LAB 7-4. 역할로 최소 권한 시험

뷰만 읽는 `analyst` 역할과 그 역할을 기본으로 갖는 `ana` 계정을 만들고, 허용(양성)과 거부(음성)를 함께 시험합니다. 비밀번호는 학습용 공개 값이며, 명령줄 인자가 아닌 환경 변수(`MYSQL_PWD`)로 넘깁니다.

```bash
my -e "CREATE ROLE IF NOT EXISTS 'analyst';
       GRANT SELECT ON efl_lab.v_customer_total TO 'analyst';
       CREATE USER IF NOT EXISTS 'ana'@'%' IDENTIFIED BY 'local_ana_not_for_production' DEFAULT ROLE 'analyst';"
docker compose -f "$MY_COMPOSE_FILE" exec -T -e MYSQL_PWD=local_ana_not_for_production mysql \
  mysql --no-defaults --default-character-set=utf8mb4 --protocol=socket -uana --force efl_lab 2>&1 <<'SQL'
SELECT USER(), CURRENT_USER(), CURRENT_ROLE();
SELECT * FROM v_customer_total WHERE customer_id = 7;
SELECT * FROM orders LIMIT 1;
UPDATE v_customer_total SET total = 0;
SHOW GRANTS;
SQL
```

예상 출력:

<!-- lab: expect match=lines -->
```text
USER()	CURRENT_USER()	CURRENT_ROLE()
ana@localhost	ana@%	`analyst`@`%`
customer_id	total
7	45700
ERROR 1142 (42000) at line 3: SELECT command denied to user 'ana'@'localhost' for table 'orders'
ERROR 1142 (42000) at line 4: UPDATE command denied to user 'ana'@'localhost' for table 'v_customer_total'
Grants for ana@%
GRANT USAGE ON *.* TO `ana`@`%`
GRANT SELECT ON `efl_lab`.`v_customer_total` TO `ana`@`%`
GRANT `analyst`@`%` TO `ana`@`%`
```

| 시험 | 결과 | 뜻 |
| --- | --- | --- |
| 뷰 SELECT | 허용 | 역할 `analyst`의 권한 |
| 기반 테이블 `orders` SELECT | `ERROR 1142` 거부 | 뷰는 정의자(root) 권한으로 읽으므로 기반 테이블 권한 없이도 뷰는 됨 |
| 뷰 UPDATE | `ERROR 1142` 거부 | SELECT만 받음 |
| `USER()` / `CURRENT_USER()` | `ana@localhost` / `ana@%` | 소켓 접속이라 실제 호스트는 localhost, 인증에 쓰인 계정은 `'ana'@'%'` |

허용만 시험하면 권한이 넓게 잘못 잡혀도 모릅니다. **거부되어야 할 동작이 실제로 거부되는지**가 권한 시험의 핵심입니다. 앱의 `WHERE tenant_id = ?` 조건은 DB 권한 경계가 아니라는 점도 기억합니다. 테넌트별 격리가 필요하면 뷰·스키마 분리·별도 계정으로 DB가 막게 합니다.

### 정리

```bash
my -e "DROP USER IF EXISTS 'ana'@'%'; DROP ROLE IF EXISTS 'analyst';"
myl <<< "DROP VIEW v_customer_total; DROP TABLE orders, acct;"
```

실습을 모두 마쳤으면 환경을 지웁니다. 컨테이너·볼륨이 모두 삭제됩니다.

<!-- lab: skip reason="러너가 강의 뒤 lab_check 다음에 lab_down을 직접 실행" -->
```bash
lab_down
```

출력 예시: `남은 것 없음: 컨테이너·볼륨 삭제됨`

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| Performance Schema는 메모리·재시작 시 초기화 | 메모리 테이블, 고정 크기 링 버퍼 | 외부 모니터링이 주기적으로 수집 |
| 계측을 더 켜면 오버헤드 | stage·wait 계측은 기본 일부만 켜짐 | 진단할 때만 켜고 끝나면 끔 |
| 슬로 로그·다이제스트에 리터럴 노출 | 쿼리 원문 기록 | 로그 접근 권한 제한, 보관 기간, 합성 데이터로 재현 |
| `KILL`은 되돌릴 수 없음 | 트랜잭션 롤백·앱 접속 오류 | 원인 세션의 `INNODB_TRX`(시작 시각·행 수) 확인 후 |
| `max_execution_time`은 SELECT만 | DML에는 적용 안 됨 | DML은 잠금 대기 한도·작게 나누기 |
| 뷰는 기본 `SQL SECURITY DEFINER` | 정의자 권한으로 기반 테이블을 읽음 | 정의자 계정 관리, 필요하면 `SQL SECURITY INVOKER` |
| root·`SUPER` 계정은 `super_read_only` 외 제약을 넘음 | 관리 권한 | 앱에 관리 권한 금지, 사람 계정은 개인별 + 감사 |
| 소켓·루프백 접속 성공은 TLS 검증이 아님 | 네트워크 경로가 다름 | TLS는 별도 TCP 접속으로 인증서·호스트 이름 검증 실패까지 시험 |
| 이 실습의 root 비밀번호는 공개 값 | 학습 편의 | 운영·공유 환경에 절대 쓰지 않음 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 모든 쓰기가 멈춤 | 원인 트랜잭션 하나가 잠금 보유 | `SELECT * FROM sys.innodb_lock_waits\G`(`sql_kill_blocking_connection` 열에 KILL 문) |
| 쿼리 하나가 CPU를 다 씀 | 계획 변경·인덱스 없는 쿼리 | `sys.statement_analysis` 상위, `sys.statements_with_full_table_scans` |
| `ERROR 1040 Too many connections` | 커넥션 누수·풀 설정 | `SHOW GLOBAL STATUS LIKE 'Threads_connected';`, `sys.session`의 오래된 Sleep |
| `ERROR 1045 Access denied` | 비밀번호·호스트 매칭 | `SELECT user, host, plugin FROM mysql.user;`, 접속 호스트 확인 |
| `ERROR 1142 ... command denied` | 권한 없음(의도된 거부일 수도) | `SHOW GRANTS FOR CURRENT_USER();`, 역할 활성 여부 `SELECT CURRENT_ROLE();` |
| 역할을 줬는데 권한이 안 먹음 | 역할이 활성화 안 됨 | `SET DEFAULT ROLE ... TO ...` 또는 `activate_all_roles_on_login=ON` |

## 8. 다음 단계: 2주 미니 연구 (선택)

<a id="my14"></a>

00~07의 LAB을 재사용해 질문 하나를 2주 안에 검증합니다. 새 플랫폼을 만들지 않고, 기준(baseline) → 변경 하나 → 실패 조건 두 개를 같은 측정으로 비교합니다. 평가는 [평가 기준](../assessment.md)을 따릅니다.

| 연구 주제 | 기준 → 변경 하나 | 실패 조건 두 개 | 재사용 LAB |
| --- | --- | --- | --- |
| 업무 규칙 보호 | 일반 SELECT로 판단 → `FOR UPDATE` 또는 가드 행 | 동시 판단, 교착 후 재시도 | 03 LAB 3-4·3-5 |
| 요청 멱등성 | 단순 재전송 → 요청 ID + 결과 원장 | 같은 요청 중복, 커밋 응답 유실 | 03 그림 3-4 |
| 쿼리 최적화 | 단일 인덱스 → 복합 인덱스·히스토그램 | 편중 값, 분포 변화 | 04 LAB 4-1~4-5 |
| 복구 경계 | 행 수 검산 → 업무 원장 검산 | 누락 트랜잭션, 잘못된 재적용 경계 | 05 LAB 5-5~5-8 |
| 복제 읽기 일관성 | 복제본 바로 읽기 → GTID 대기 읽기 | 적용 지연, 반동기 후퇴 | 06 LAB 6-3·6-5 |

1주차에는 질문·지켜야 할 규칙(불변식)·예상 효과를 한 쪽에 쓰고 기준과 실패 조건을 재현합니다. 2주차에는 변경을 적용해 같은 실패 조건을 다시 돌리고, 일부러 틀린 구현이 검산에서 실패하는지 확인합니다. 실행하지 않은 범위(전원 상실, 다중 리전 등)는 결론에 넣지 않습니다. 더 큰 통합은 [8주 트랜잭션·복구 캡스톤](../../../capstones/mysql-transaction-recovery.md)에서 합니다.

## 확인 문제

1. 다이제스트 표에서 `SUM_ROWS_EXAMINED`가 가장 큰 쿼리와 `SUM_TIMER_WAIT`가 가장 큰 쿼리가 다를 수 있나요?
2. 잠금 대기가 쌓였을 때 기다리는 세션을 `KILL QUERY`하면 해결되나요?
3. `ana`는 `orders` 권한이 없는데 왜 `v_customer_total`은 읽을 수 있나요?
4. 권한 시험에서 허용 동작만 확인하면 안 되는 이유는?

<details><summary>답 보기</summary>

1. 다를 수 있습니다. 많이 훑지만 드물게 불리는 쿼리보다, 조금씩 훑어도 초당 수천 번 불리는 쿼리의 총 시간이 더 클 수 있습니다. 개선 우선순위는 보통 총 시간입니다.
2. 아닙니다. 그 세션의 대기만 끝나고 원인 트랜잭션은 잠금을 계속 쥐고 있어 다음 요청이 또 기다립니다. `sys.innodb_lock_waits`의 `blocking_pid`(원인)를 찾아야 합니다.
3. 뷰는 기본이 `SQL SECURITY DEFINER`라 정의자(root)의 권한으로 기반 테이블을 읽습니다. `ana`에게는 뷰의 SELECT 권한만 있으면 됩니다.
4. 권한이 너무 넓게 잡혀도 허용 시험은 모두 통과하기 때문입니다. 거부되어야 할 동작(기반 테이블 읽기, 쓰기, DDL)이 실제로 거부되는지 확인해야 최소 권한이 증명됩니다.

</details>

---

[← 06 binlog·GTID·복제](06-binlog-replication.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)

다음 강의는 [주문 이력의 10번은 어느 파티션에 들어갈까?](08-objects-and-partitions.md)입니다.
