# 05. DDL·백업·복구 딥다이브 — 메타데이터 잠금과 시점 복구

[← 04 옵티마이저와 실행](04-optimizer-execution.md) · [학습 순서](../learning-path.md) · [다음: 06 binlog·GTID·복제 →](06-binlog-replication.md)

[용어 사전](../glossary.md) · [공식 문서: 메타데이터 잠금](https://dev.mysql.com/doc/refman/8.4/en/metadata-locking.html) · [온라인 DDL](https://dev.mysql.com/doc/refman/8.4/en/innodb-online-ddl-operations.html) · [암묵적 커밋](https://dev.mysql.com/doc/refman/8.4/en/implicit-commit.html) · [mysqldump](https://dev.mysql.com/doc/refman/8.4/en/mysqldump.html) · [시점 복구](https://dev.mysql.com/doc/refman/8.4/en/point-in-time-recovery.html) · [START REPLICA UNTIL](https://dev.mysql.com/doc/refman/8.4/en/start-replica.html)

오래 열린 트랜잭션 하나가 `ALTER TABLE`을 막으면 뒤에 온 조회도 기다릴 수 있습니다. 먼저 누가 테이블 구조 변경을 막는지 확인합니다. 잘못된 변경을 복구할 때는 새 서버에 백업을 복원하고 실수 직전까지의 기록만 다시 적용합니다.

이 강의를 마치면:

- 열린 트랜잭션 → `ALTER` 대기 → 뒤따르는 SELECT 대기의 MDL 줄서기를 재현하고 `lock_wait_timeout`으로 막습니다.
- 같은 `ALTER`라도 `INSTANT`·`INPLACE`·`COPY` 중 무엇이 가능한지 미리 확인합니다.
- DDL이 열린 트랜잭션을 몰래 커밋하는 암묵적 커밋을 봅니다.
- 논리 백업 + binlog로 "잘못된 DELETE 직전" 시점을 두 번째 서버에 복원하고 잔액·원장을 검산합니다.
- INSTANT·INPLACE·COPY·논리 백업·복제 기반 재적용을 부품별로 구분하고, INSTANT로 추가한 열이 레코드 머리의 버전 표시로 남는 것을 파일에서 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 메타데이터 잠금(MDL) | 설계도 열람·수정 허가 | 테이블 정의를 보호하는 서버 계층 잠금. SELECT도 `SHARED_READ`를 트랜잭션 끝까지 쥠 |
| `lock_wait_timeout` | MDL 줄 서기 한도 | 테이블 구조를 보호하는 잠금을 기다릴 수 있는 최대 시간. 기본값은 31,536,000초(1년)입니다. |
| INSTANT | 표지만 고침 | 데이터 딕셔너리만 바꿈. 열 추가·삭제(8.0.29+) 등. 거의 즉시 |
| INPLACE | 제자리 공사 | 테이블 복사 없이 재구성. 대부분 쓰기 허용(`LOCK=NONE`). 인덱스 추가 등 |
| COPY | 새 건물로 이사 | 새 테이블에 행을 복사. 그동안 쓰기 차단. 열 타입 변경 등 |
| 암묵적 커밋 | 자동 결재 | 많은 DDL이 실행 전에 열린 트랜잭션을 커밋함 |
| 논리 백업 | 장부를 SQL로 받아 적기 | `mysqldump`가 `CREATE`·`INSERT` 문으로 내보냄. 느리지만 버전 간 이동이 쉬움 |
| 물리 백업 | 장부철 통째 복사 | 데이터 파일 복사(MySQL Enterprise Backup, Percona XtraBackup, 클론 플러그인) |
| `--single-transaction` | 한 시점 사진 | 덤프 전체를 RR 일관된 읽기 하나로 받아 InnoDB 테이블을 잠그지 않음 |
| PITR | 되감기 | 시점 복구. 백업 복원 + binlog 재적용으로 원하는 순간까지 되돌림 |
| RPO / RTO | 잃어도 되는 양 / 걸려도 되는 시간 | 복구 목표 시점(데이터 손실 한도) / 복구 목표 시간(중단 한도) |
| 크래시 복구 | 정전 후 일지로 장부 맞추기 | 재시작 시 redo로 커밋을 다시 적용하고 미완 트랜잭션을 undo로 롤백. 백업 복구와 다름 |

## 2. 구조

**그림 5-1. 물리 구조: 원본 서버, 백업 파일, 복원 대상 서버**

```mermaid
flowchart TB
    subgraph PROJ["compose 프로젝트 engineering-foundations-mysql-lab"]
        subgraph SRC["컨테이너 efl-mysql-lab (원본)"]
            M1["mysqld server_id=8411"]
            D1[("efl_lab/*.ibd")]
            B1[("mysql-bin.00000N<br/>binlog")]
            DUMP[("/tmp/backup_t0.sql<br/>논리 백업")]
        end
        subgraph DST["컨테이너 efl-mysql-replica (복원 대상)"]
            M2["mysqld server_id=8412"]
            D2[("efl_lab/*.ibd (복원본)")]
            RL[("relay log")]
        end
    end
    M1 -->|"쓰기"| D1
    M1 -->|"커밋 순서대로"| B1
    M1 -->|"mysqldump --single-transaction"| DUMP
    DUMP -->|"1 복원 (mysql 클라이언트)"| M2
    B1 -.->|"2 복제 프로토콜로 binlog 전송"| RL
    RL -->|"3 나쁜 GTID 직전까지 적용"| D2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class M1,M2 proc
    class D1,B1,DUMP,D2,RL store
```

이 실습의 MySQL 공식 Docker 이미지에는 binlog를 SQL로 풀어 주는 `mysqlbinlog`가 없습니다(LAB 5-6에서 확인). 그래서 binlog 재적용은 **복제 기능**으로 합니다. 복원 대상 서버를 원본의 복제본처럼 연결하고 `START REPLICA UNTIL SQL_BEFORE_GTIDS='나쁜 GTID'`로 그 직전에서 멈추게 합니다. 실무에서도 쓰이는 방식이며, `mysqlbinlog`가 있는 환경이면 `mysqlbinlog --stop-position`이나 `--exclude-gtids`로 같은 일을 합니다.

**그림 5-2. 논리 구조: MDL 종류와 충돌**

```mermaid
flowchart LR
    SR["SHARED_READ<br/>SELECT"] -->|"공존"| SW["SHARED_WRITE<br/>INSERT·UPDATE·DELETE"]
    SU["SHARED_UPGRADABLE<br/>ALTER 준비 단계"] -->|"공존"| SR
    SU -->|"공존"| SW
    SU -->|"짧게 승격"| X["EXCLUSIVE<br/>ALTER 시작·끝, DROP, RENAME"]
    X -.->|"충돌: 모두 대기"| SR
    X -.->|"충돌: 모두 대기"| SW
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class SR,SW proc
    class SU,X ctrl
```

**사용할 수 있는 변경 방식**

| ALTER 종류(예) | INSTANT | INPLACE |
| --- | --- | --- |
| 열 추가(끝 또는 중간) | 가능 | 가능 |
| 열 삭제 | 가능(8.0.29+) | 가능 |
| 보조 인덱스 추가 | 불가 | 가능 |
| 열 타입 변경(INT→BIGINT) | 불가 | 불가 |
| 기본값 변경 | 가능 | 가능 |
| `OPTIMIZE TABLE` | 불가 | 가능(재구성) |

**변경 중 쓰기와 제약**

| ALTER 종류(예) | 동시 쓰기 | 비고 |
| --- | --- | --- |
| 열 추가(끝 또는 중간) | 허용 | INSTANT 열 추가·삭제는 테이블당 64번 버전까지 |
| 열 삭제 | 허용 |  |
| 보조 인덱스 추가 | 허용 | 인덱스를 새로 만드는 시간·임시 공간 필요 |
| 열 타입 변경(INT→BIGINT) | 차단 | COPY만. 테이블 크기만큼 시간·공간 |
| 기본값 변경 | 허용 |  |
| `OPTIMIZE TABLE` | 허용 | InnoDB는 `ALTER TABLE ... FORCE`로 재작성 |

### 2-1. 컴포넌트별 상세

이 강의의 부품은 "테이블 정의를 바꾸는 쪽"(MDL·온라인 DDL 세 방식)과 "데이터를 되살리는 쪽"(논리 백업·복제 기반 재적용)으로 나뉩니다. MDL 자체의 구조는 [03 2-1절 카드](03-locking-transactions.md#2-1-컴포넌트별-상세)에 있으니 여기서는 DDL과의 관계만 봅니다.

#### INSTANT DDL

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 데이터를 건드리지 않고 데이터 사전만 고쳐 열을 추가·삭제합니다. 표 크기와 상관없이 순간에 끝납니다 |
| 구조 | 데이터 사전의 열 정보에 `version_added`·`version_dropped`와 옛 행에 쓸 기본값 바이트를 적고, 표의 행 버전 번호(`TOTAL_ROW_VERSIONS`)를 하나 올립니다 |
| 동작 | 옛 행은 그대로 둡니다. 읽을 때 "이 행은 버전 0이니 `b`는 기본값"으로 채웁니다. 이후 새로 넣는 행은 레코드 머리에 **버전 표시(info 0x40)** 와 버전 번호 1바이트를 달고 새 형식으로 저장합니다(LAB 5-9) |
| 저장 형식 | 기본값은 저장 형식 그대로의 바이트로 SDI JSON에 들어 있습니다. `INT` 기본값 7 → `80000007`(01강의 부호 비트 뒤집기) |
| 기본값과 제약 | 행 버전은 테이블당 64까지. 넘으면 INSTANT가 거부되고, `ALTER TABLE ... FORCE`(재작성)로 0이 됩니다. MDL `EXCLUSIVE`를 잠깐은 잡습니다 |
| 관측 | `INNODB_TABLES.TOTAL_ROW_VERSIONS`, `INNODB_COLUMNS`의 `HAS_DEFAULT`·`DEFAULT_VALUE`, LAB 5-3·5-9 |

#### INPLACE DDL (온라인 재구성)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 인덱스 추가·표 재구성을 InnoDB 안에서 하면서 동시 DML을 허용합니다 |
| 구조 | 정렬 버퍼(`innodb_ddl_buffer_size` 1MiB, 스레드 `innodb_ddl_threads` 4개) + **온라인 변경 로그**(작업 중 들어온 DML을 모아 두는 임시 로그, 최대 `innodb_online_alter_log_max_size` 128MiB) |
| 동작 | 시작에 MDL `EXCLUSIVE`를 잠깐 → `SHARED_UPGRADABLE`로 낮춰 행을 읽어 정렬·새 인덱스 작성(이 동안 DML 허용, 변경 로그에 기록) → 끝에 다시 `EXCLUSIVE`를 잠깐 잡고 변경 로그를 적용 |
| 저장 형식 | 정렬 중간 파일과 변경 로그는 임시 파일(`tmpdir`). 재구성이면 새 `.ibd`를 만들어 바꿔 끼움 |
| 기본값과 제약 | 변경 로그가 한도를 넘으면 DDL이 실패하고 되돌아갑니다(`ERROR 1799`). 시작·끝의 `EXCLUSIVE` 때문에 긴 트랜잭션이 있으면 MDL 줄서기가 생깁니다(LAB 5-1) |
| 관측 | `performance_schema.events_stages_current`의 `stage/innodb/alter table (...)`, `metadata_locks` |

#### COPY DDL

| 칸 | 내용 |
| --- | --- |
| 하는 일 | INSTANT·INPLACE가 안 되는 변경(열 타입 바꾸기 등)을 새 표에 행을 하나씩 옮겨서 합니다 |
| 구조 | 서버 계층이 임시 표 `#sql-...`을 만들고, 행을 읽어 바꾼 모양으로 써 넣은 뒤 이름을 바꿉니다 |
| 동작 | 복사하는 동안 쓰기를 막습니다(읽기는 허용). 표 크기만큼 시간·디스크(원본 + 사본)가 듭니다 |
| 저장 형식 | 새 `.ibd`를 처음부터 씀. 행 버전이 0으로 돌아갑니다(LAB 5-3) |
| 기본값과 제약 | `ALGORITHM=COPY`를 적지 않아도 다른 방식이 불가능하면 COPY로 갑니다. 그래서 `ALGORITHM=INSTANT`·`INPLACE`를 명시해 실패로 미리 아는 편이 안전합니다 |
| 관측 | `SHOW PROCESSLIST`의 `copy to tmp table` |

#### 논리 백업 (mysqldump)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 표 정의와 행을 SQL 문으로 적어 둡니다. 다른 버전·서버로 옮기기 쉽습니다 |
| 구조 | 클라이언트 도구. 서버에 일반 SELECT로 읽고 결과를 텍스트로 씁니다 |
| 동작 | `--single-transaction`은 RR 읽기 뷰 하나([02](02-buffer-redo-mvcc.md))로 모든 InnoDB 표를 같은 시점에 읽습니다. 잠금 없이 일관된 백업이 됩니다 |
| 저장 형식 | 텍스트 SQL. 머리 주석 → `SET` 문(문자셋·`GTID_PURGED`) → 표마다 `CREATE TABLE` → 여러 행을 묶은 `INSERT INTO ... VALUES (...),(...)`(LAB 5-5) |
| 기본값과 제약 | 복원은 SQL을 다시 실행하는 것이라 큰 DB는 느립니다(인덱스를 다시 만듦). 물리 백업(MySQL Enterprise Backup, Percona XtraBackup, `CLONE` 플러그인)은 페이지를 그대로 복사해 빠릅니다 |
| 관측 | 백업 파일의 `GTID_PURGED` 줄 |

#### 복제 기반 재적용 (시점 복구)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 백업 시점 뒤의 binlog를 "실수 직전"까지만 다시 적용합니다 |
| 구조 | 복원 대상 서버의 복제 스레드([06](06-binlog-replication.md) 2-1절의 receiver·applier)를 그대로 씁니다 |
| 동작 | 백업의 `GTID_PURGED`로 "이미 가진 것"을 알리고 원본에 연결 → `START REPLICA UNTIL SQL_BEFORE_GTIDS='나쁜 GTID'` → applier가 그 앞에서 멈춤 |
| 저장 형식 | 받은 binlog는 relay log(binlog와 같은 이벤트 형식)로 저장 |
| 기본값과 제약 | 원본의 binlog가 백업 시점부터 남아 있어야 합니다(`binlog_expire_logs_seconds` 기본 30일) |
| 관측 | `SHOW REPLICA STATUS`의 `Until_Condition`, LAB 5-7 |

## 3. 동작 흐름

<a id="my09"></a>

### 3-1. MDL 줄서기

**그림 5-3. 동작 흐름: 열린 트랜잭션 하나가 서비스를 멈추는 순서 (LAB 5-1)**

```mermaid
sequenceDiagram
    autonumber
    participant A as 세션 A (트랜잭션)
    participant M as mdl_demo의 MDL
    participant B as 세션 B (ALTER)
    participant C as 세션 C (SELECT)
    A->>M: SELECT → SHARED_READ (트랜잭션 끝까지 보유)
    B->>M: SHARED_UPGRADABLE 획득
    B->>M: EXCLUSIVE 요청 → A와 충돌, 대기
    C->>M: SHARED_READ 요청
    Note over M,C: A와는 공존 가능하지만<br/>먼저 줄 선 EXCLUSIVE 뒤에서 대기
    A->>M: COMMIT → 해제
    M-->>B: EXCLUSIVE 획득 → ALTER 실행 → 해제
    M-->>C: SHARED_READ 획득 → SELECT 실행
```

ALTER가 `ALGORITHM=INSTANT`로 0.01초짜리여도 앞의 트랜잭션이 끝날 때까지 뒤의 **모든** 읽기·쓰기가 쌓입니다. 커넥션 풀이 가득 차면 서비스 전체가 멈춥니다. 그래서 운영 DDL은 `SET SESSION lock_wait_timeout = 몇 초`로 감싸고, 실패하면 잠시 뒤 다시 시도합니다.

<a id="my10"></a>

### 3-2. 시점 복구

**그림 5-4. 동작 흐름: 백업 + binlog로 나쁜 트랜잭션 직전까지 복구 (LAB 5-5~5-7)**

```mermaid
sequenceDiagram
    autonumber
    participant S as 원본 서버
    participant F as 백업 파일
    participant T as 복원 대상 서버
    S->>F: T0 mysqldump (GTID_PURGED 기록)
    S->>S: T1 이체 r1, T2 입금 r2 (binlog에 기록)
    S->>S: Tbad 실수로 DELETE FROM account
    Note over S: binlog에서 Tbad의 GTID 찾기 (SHOW BINLOG EVENTS)
    F->>T: 새 서버에 T0 복원 (GTID_PURGED 설정)
    T->>S: 복제 연결 (SOURCE_AUTO_POSITION=1)
    S-->>T: GTID_PURGED 이후 트랜잭션 전송
    T->>T: START REPLICA UNTIL SQL_BEFORE_GTIDS = Tbad
    Note over T: r1·r2 적용 후 Tbad 직전에서 SQL 스레드 정지
    T->>T: 잔액·원장 검산 → 접속 전환
```

| 복구 종류 | 출발점 | 되돌릴 수 있는 것 | 못 되돌리는 것 |
| --- | --- | --- | --- |
| 크래시 복구 | 같은 서버의 데이터 파일 + redo | 정전·프로세스 강제 종료 | 디스크 유실, **정상 커밋된 실수**(잘못된 DELETE) |
| 복제본 승격 | 다른 서버의 사본 | 원본 서버 장애 | 정상 커밋된 실수(복제본에도 그대로 전파) |
| 백업 + PITR | 백업 + 보관된 binlog | 실수 직전 시점, 디스크 유실 | binlog가 끊긴 구간 이후 |

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| DDL 방식 강제 | `ALTER TABLE t ADD COLUMN c INT, ALGORITHM=INSTANT;`(불가하면 즉시 오류) |
| 동시 쓰기 허용 강제 | `ALTER TABLE t ADD INDEX ix (c), ALGORITHM=INPLACE, LOCK=NONE;` |
| DDL 대기 한도 | `SET SESSION lock_wait_timeout = 3;` |
| MDL 보기 | `SELECT * FROM performance_schema.metadata_locks WHERE OBJECT_NAME = 't';`, `sys.schema_table_lock_waits` |
| DDL 진행률 | `performance_schema.events_stages_current`(`stage/innodb/alter%` 계측 켠 뒤) |
| 공간 회수 | `OPTIMIZE TABLE t;`(InnoDB는 재작성) |
| 논리 백업 | `mysqldump --single-transaction --routines --triggers --events --databases db > db.sql` |
| binlog 목록·내용 | `SHOW BINARY LOGS;`, `SHOW BINLOG EVENTS IN 'mysql-bin.000003';` |
| binlog 보관 기간 | `SELECT @@binlog_expire_logs_seconds;`(기본 2,592,000초 = 30일) |
| 복제로 재적용 | `CHANGE REPLICATION SOURCE TO ...; START REPLICA UNTIL SQL_BEFORE_GTIDS = '...';` |
| 물리 복제(클론) | `CLONE INSTANCE FROM ...`(clone 플러그인, 같은 버전끼리) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　스키마 변경과 복구 기준 시점 → 돌아온 테이블 정의와 데이터

1. **Skydive에 요청** “이 실습에서 ‘스키마 변경과 복구 기준 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. MDL 줄서기 재현’입니다.
3. **결과 확인** **돌아온 테이블 정의와 데이터**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 5-1에서 C의 SELECT는 A와 충돌하지 않는데 왜 기다렸나요?

실행기 계획 · 출력 대조 10 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/mysql/labs/env.sh
lab_up
```

### LAB 5-1. MDL 줄서기 재현

그림 5-3을 그대로 실행합니다. A가 4초간 트랜잭션을 열어 두는 동안 B의 `ALTER`(INSTANT)와 C의 SELECT를 보냅니다.

```bash
myl <<< "CREATE TABLE mdl_demo (id INT PRIMARY KEY, n INT NOT NULL) ENGINE=InnoDB; INSERT INTO mdl_demo VALUES (1, 10);"
my -N efl_lab -e "START TRANSACTION; SELECT 'A 읽음', n FROM mdl_demo WHERE id = 1; DO SLEEP(4); COMMIT; SELECT 'A 커밋';" &
sleep 0.5
my -N efl_lab -e "ALTER TABLE mdl_demo ADD COLUMN note VARCHAR(20) NULL, ALGORITHM=INSTANT; SELECT 'B ALTER 완료';" &
sleep 0.5
my -N efl_lab -e "SELECT 'C 읽음', n FROM mdl_demo WHERE id = 1;" &
sleep 0.5
myl <<'SQL'
SELECT STATE, LEFT(INFO, 40) AS query FROM performance_schema.processlist
WHERE DB = 'efl_lab' AND COMMAND = 'Query' AND ID <> CONNECTION_ID() ORDER BY ID;
SELECT m.LOCK_TYPE, m.LOCK_STATUS, LEFT(t.PROCESSLIST_INFO, 30) AS query
FROM performance_schema.metadata_locks m JOIN performance_schema.threads t ON t.THREAD_ID = m.OWNER_THREAD_ID
WHERE m.OBJECT_SCHEMA = 'efl_lab' AND m.OBJECT_NAME = 'mdl_demo' ORDER BY t.THREAD_ID, m.LOCK_STATUS;
SQL
wait
```

예상 출력:

<!-- lab: expect match=lines -->
```text
+---------------------------------+----------------------------------------------+
| STATE                           | query                                        |
+---------------------------------+----------------------------------------------+
| User sleep                      | DO SLEEP(4)                                  |
| Waiting for table metadata lock | ALTER TABLE mdl_demo ADD COLUMN note VAR     |
| Waiting for table metadata lock | SELECT 'C 읽음', n FROM mdl_demo WHERE id    |
+---------------------------------+----------------------------------------------+
+-------------------+-------------+------------------------------------+
| LOCK_TYPE         | LOCK_STATUS | query                              |
+-------------------+-------------+------------------------------------+
| SHARED_READ       | GRANTED     | DO SLEEP(4)                        |
| SHARED_UPGRADABLE | GRANTED     | ALTER TABLE mdl_demo ADD COLUM     |
| EXCLUSIVE         | PENDING     | ALTER TABLE mdl_demo ADD COLUM     |
| SHARED_READ       | PENDING     | SELECT 'C 읽음', n FROM mdl_demo   |
+-------------------+-------------+------------------------------------+
A 읽음	10
A 커밋
C 읽음	10
B ALTER 완료
```

B와 C가 모두 `Waiting for table metadata lock` 상태입니다. MDL 표에서 A의 `SHARED_READ`는 `GRANTED`, B의 `EXCLUSIVE`는 `PENDING`, C의 `SHARED_READ`도 `PENDING`입니다. C는 A와 충돌하지 않는데도 B 뒤에 줄 서 있습니다. A가 커밋한 뒤에야 B와 C가 끝납니다.

### LAB 5-2. `lock_wait_timeout`으로 DDL이 먼저 포기하게

```bash
my -N efl_lab -e "START TRANSACTION; SELECT n FROM mdl_demo WHERE id = 1; DO SLEEP(4); COMMIT;" > /dev/null &
sleep 0.5
my efl_lab -e "SET SESSION lock_wait_timeout = 2; ALTER TABLE mdl_demo ADD COLUMN memo VARCHAR(20) NULL, ALGORITHM=INSTANT;" 2>&1
my -N efl_lab -e "SELECT 'B 포기 뒤 C 읽음', n FROM mdl_demo WHERE id = 1;"
wait
```

예상 출력:

<!-- lab: expect -->
```text
ERROR 1205 (HY000) at line 1: Lock wait timeout exceeded; try restarting transaction
B 포기 뒤 C 읽음	10
```

ALTER가 2초 만에 `ERROR 1205`로 포기했고, 그 뒤의 SELECT는 기다리지 않고 바로 실행됐습니다. MDL 시간 초과도 행 잠금과 같은 오류 번호(1205)를 쓰므로, 오류 번호만으로 행 잠금 문제라고 단정하지 않습니다.

### LAB 5-3. INSTANT·INPLACE·COPY 미리 확인하기

`ALGORITHM`을 명시하면 그 방식이 불가능할 때 **아무것도 하지 않고 즉시 실패**합니다. 큰 테이블에서 예상 못 한 COPY가 시작되는 사고를 막습니다.

```bash
my -N --force efl_lab 2>&1 <<'SQL'
ALTER TABLE mdl_demo ADD COLUMN tag VARCHAR(10) NULL, ALGORITHM=INSTANT;
SELECT 'INSTANT 열 변경 누적', TOTAL_ROW_VERSIONS FROM information_schema.INNODB_TABLES WHERE NAME = 'efl_lab/mdl_demo';
ALTER TABLE mdl_demo ADD INDEX ix_n (n), ALGORITHM=INSTANT;
ALTER TABLE mdl_demo ADD INDEX ix_n (n), ALGORITHM=INPLACE, LOCK=NONE;
ALTER TABLE mdl_demo MODIFY n BIGINT NOT NULL, ALGORITHM=INPLACE;
ALTER TABLE mdl_demo MODIFY n BIGINT NOT NULL, ALGORITHM=COPY;
SELECT 'COPY 재작성 뒤', TOTAL_ROW_VERSIONS FROM information_schema.INNODB_TABLES WHERE NAME = 'efl_lab/mdl_demo';
SQL
```

예상 출력:

<!-- lab: expect match=lines -->
```text
ERROR 1845 (0A000) at line 3: ALGORITHM=INSTANT is not supported for this operation. Try ALGORITHM=COPY/INPLACE.
INSTANT 열 변경 누적	2
ERROR 1846 (0A000) at line 5: ALGORITHM=INPLACE is not supported. Reason: Cannot change column type INPLACE. Try ALGORITHM=COPY.
COPY 재작성 뒤	0
```

열 추가는 INSTANT로 성공, 인덱스 추가는 INSTANT가 안 되고(1845) INPLACE(동시 쓰기 허용)로 성공, 타입 변경은 INPLACE도 안 되고(1846) COPY로만 됩니다. `TOTAL_ROW_VERSIONS`는 INSTANT 열 변경 누적 횟수(LAB 5-1의 `note` + 방금 `tag` = 2)이고, 64에 닿으면 더는 INSTANT가 안 됩니다. COPY로 테이블을 다시 쓰면 0으로 돌아갑니다(`ALTER TABLE ... FORCE`도 같음).

### LAB 5-4. 암묵적 커밋

트랜잭션 안에서 INSERT 후 `CREATE TABLE`을 하고 `ROLLBACK`합니다.

```sql
CREATE TABLE implicit_demo (id INT PRIMARY KEY) ENGINE=InnoDB;
START TRANSACTION;
INSERT INTO implicit_demo VALUES (1);
CREATE TABLE implicit_other (id INT PRIMARY KEY) ENGINE=InnoDB;
ROLLBACK;
SELECT COUNT(*) AS rows_after_rollback FROM implicit_demo;
```

예상 출력:

<!-- lab: expect -->
```text
+---------------------+
| rows_after_rollback |
+---------------------+
|                   1 |
+---------------------+
```

`ROLLBACK`했는데 1행이 남았습니다. `CREATE TABLE`이 실행 전에 열린 트랜잭션을 커밋했기 때문입니다. 마이그레이션 스크립트에서 DML과 DDL을 한 트랜잭션으로 묶어 "실패하면 롤백"하는 설계는 MySQL에서 성립하지 않습니다(DDL 자체는 원자적이라 반쯤 적용되지는 않습니다).

### LAB 5-5. 업무 원장과 T0 백업

두 계좌와 요청 원장을 만들고, T0 시점에 일관된 논리 백업을 받습니다. 복제 연결에 쓸 계정도 만듭니다(비밀번호는 학습용 공개 값).

```bash
myl <<'SQL'
DROP TABLE mdl_demo, implicit_demo, implicit_other;
CREATE TABLE account (id CHAR(1) PRIMARY KEY, balance INT NOT NULL) ENGINE=InnoDB;
CREATE TABLE ledger (request_id VARCHAR(8) PRIMARY KEY, note VARCHAR(40) NOT NULL) ENGINE=InnoDB;
INSERT INTO account VALUES ('A', 100), ('B', 100);
CREATE USER IF NOT EXISTS 'repl'@'%' IDENTIFIED BY 'local_repl_not_for_production';
GRANT REPLICATION SLAVE ON *.* TO 'repl'@'%';
SQL
mysh 'mysqldump -uroot --single-transaction --databases efl_lab > /tmp/backup_t0.sql' 2>&1
mysh 'grep -E "^SET @@GLOBAL.GTID_PURGED|^CREATE TABLE|^INSERT INTO" /tmp/backup_t0.sql'
```

예상 출력:

<!-- lab: expect -->
```text
Warning: A partial dump from a server that has GTIDs will by default include the GTIDs of all transactions, even those that changed suppressed parts of the database. If you don't want to restore GTIDs, pass --set-gtid-purged=OFF. To make a complete dump, pass --all-databases --triggers --routines --events.
SET @@GLOBAL.GTID_PURGED=/*!80000 '+'*/ 'aa1ef847-f167-11f1-957c-faca9e18d7ac:1-680';
CREATE TABLE `account` (
INSERT INTO `account` VALUES ('A',100),('B',100);
CREATE TABLE `ledger` (
```

경고는 "일부 스키마만 덤프해도 GTID는 서버 전체 것을 기록한다"는 뜻입니다. 여기서는 그 동작이 필요합니다. 백업에 기록된 `GTID_PURGED`가 "이 백업에 이미 반영된 트랜잭션 집합"이 되어, 나중에 복제로 이어 받을 때 **그 뒤의 트랜잭션만** 받게 해 줍니다.

### LAB 5-6. 업무 사건과 실수, binlog에서 실수 찾기

T1 이체, T2 입금, 그리고 실수로 WHERE 없는 DELETE를 실행합니다.

```bash
myl <<'SQL'
START TRANSACTION;
UPDATE account SET balance = balance - 10 WHERE id = 'A';
UPDATE account SET balance = balance + 10 WHERE id = 'B';
INSERT INTO ledger VALUES ('r1', 'A->B 10');
COMMIT;
START TRANSACTION;
UPDATE account SET balance = balance + 5 WHERE id = 'A';
INSERT INTO ledger VALUES ('r2', 'A +5');
COMMIT;
DELETE FROM account;
SELECT COUNT(*) AS accounts_left FROM account;
SQL
mysh 'command -v mysqlbinlog || echo "mysqlbinlog 없음"; rpm -qa | grep -E "^mysql-community-server"'
```

예상 출력:

<!-- lab: expect -->
```text
+---------------+
| accounts_left |
+---------------+
|             0 |
+---------------+
mysqlbinlog 없음
mysql-community-server-minimal-8.4.11-1.el9.x86_64
```

계좌가 0개가 됐습니다. 이 이미지는 `mysql-community-server-minimal` 패키지라 `mysqlbinlog`가 없으므로 서버에 직접 binlog 이벤트를 물어봅니다. 가장 최근 binlog에서 `Delete_rows` 이벤트 직전의 `Gtid` 이벤트가 실수한 트랜잭션입니다.

```bash
F=$(my -N -e "SHOW BINARY LOGS" | tail -1 | cut -f1)
my -N -e "SHOW BINLOG EVENTS IN '$F'" | awk -F'\t' '$3 ~ /Gtid|Delete_rows|Update_rows|Write_rows|Xid/ {print $3}' | tail -12 | paste -sd ' '
BAD=$(my -N -e "SHOW BINLOG EVENTS IN '$F'" | awk -F'\t' '$3 == "Gtid" {g = $6} $3 == "Delete_rows" {print g}' | tail -1 | grep -oE '[0-9a-f-]{36}:[0-9]+')
echo "실수한 트랜잭션: $BAD"
```

예상 출력:

<!-- lab: expect -->
```text
Gtid Update_rows Update_rows Write_rows Xid Gtid Update_rows Write_rows Xid Gtid Delete_rows Xid
실수한 트랜잭션: aa1ef847-f167-11f1-957c-faca9e18d7ac:683
```

이벤트 순서가 트랜잭션 세 개를 보여 줍니다. r1(`Update_rows` 2개 + `Write_rows`), r2(`Update_rows` + `Write_rows`), 실수(`Delete_rows`)이고 각각 `Gtid`로 시작해 `Xid`(커밋)로 끝납니다. 실무에서는 시각만 보고 자르지 않고 이렇게 **트랜잭션 경계(GTID)** 로 정확히 자릅니다.

### LAB 5-7. 새 서버에 복원하고 실수 직전까지 재적용

두 번째 서버를 새로 띄워 T0 백업을 복원한 뒤, 원본에 복제로 연결해 실수 GTID **직전에서** 멈춥니다. 서버를 하나 더 띄우므로 메모리 1GB가 더 필요하고 약 15초 걸립니다.

```bash
my2_fresh
mysh 'cat /tmp/backup_t0.sql' | my2
my2l -e "SELECT 'T0 복원 직후' AS t, id, balance FROM efl_lab.account ORDER BY id"
my2 -e "CHANGE REPLICATION SOURCE TO SOURCE_HOST = 'mysql', SOURCE_USER = 'repl',
          SOURCE_PASSWORD = 'local_repl_not_for_production', SOURCE_AUTO_POSITION = 1, GET_SOURCE_PUBLIC_KEY = 1;
        START REPLICA UNTIL SQL_BEFORE_GTIDS = '$BAD';"
for i in $(seq 1 60); do
  [ "$(my2 -N -e "SELECT SERVICE_STATE FROM performance_schema.replication_applier_status")" = "OFF" ] && break
  sleep 1
done
my2 -e "STOP REPLICA; RESET REPLICA ALL;"
```

예상 출력:

<!-- lab: expect -->
```text
replica 준비 완료: server_id=8412
+------------------+----+---------+
| t                | id | balance |
+------------------+----+---------+
| T0 복원 직후     | A  |     100 |
| T0 복원 직후     | B  |     100 |
+------------------+----+---------+
```

### LAB 5-8. 복원 검산

행 수만 세지 않고 업무 규칙으로 검산합니다. 기대값은 A=95, B=110, 합계 205, 원장 r1·r2 각 1건, 그리고 실수 트랜잭션은 적용되지 않음입니다.

```bash
my2l <<SQL
SELECT id, balance FROM efl_lab.account ORDER BY id;
SELECT SUM(balance) AS total, (SELECT GROUP_CONCAT(request_id ORDER BY request_id) FROM efl_lab.ledger) AS ledger
FROM efl_lab.account;
SELECT GTID_SUBSET('$BAD', @@gtid_executed) AS bad_trx_applied;
SQL
```

예상 출력:

<!-- lab: expect -->
```text
+----+---------+
| id | balance |
+----+---------+
| A  |      95 |
| B  |     110 |
+----+---------+
+-------+--------+
| total | ledger |
+-------+--------+
|   205 | r1,r2  |
+-------+--------+
+-----------------+
| bad_trx_applied |
+-----------------+
|               0 |
+-----------------+
```

복원 서버는 실수 직전 상태(95/110, 원장 2건)이고 실수 GTID는 실행 집합에 없습니다. 실제 장애라면 여기서 앱 접속을 복원 서버로 바꾸고, 실수 이후 원본에 들어온 정상 트랜잭션이 있었다면 그것만 골라 재적용(`START REPLICA` 시 `SQL_AFTER_GTIDS`, 또는 원본에서 해당 GTID를 건너뛰고 이어 적용)합니다. **RTO는 실수 발견부터 이 검산이 끝나고 접속을 바꿀 때까지의 실제 시간**, **RPO는 잃은 정상 트랜잭션(여기서는 0건)** 으로 기록합니다.

### LAB 5-9. INSTANT로 추가한 열은 레코드 머리에 버전을 남긴다

2-1절 INSTANT 카드의 "옛 행은 그대로, 새 행만 새 형식"을 파일에서 확인합니다.

```bash
myl <<'SQL'
CREATE TABLE iv (id INT PRIMARY KEY, a INT NOT NULL);
INSERT INTO iv VALUES (1, 10), (2, 20);
ALTER TABLE iv ADD COLUMN b INT NOT NULL DEFAULT 7, ALGORITHM=INSTANT;
INSERT INTO iv VALUES (3, 30, 33);
UPDATE iv SET a = 21 WHERE id = 2;
SELECT * FROM iv;
SELECT TOTAL_ROW_VERSIONS FROM information_schema.INNODB_TABLES WHERE NAME = 'efl_lab/iv';
FLUSH TABLES iv FOR EXPORT;
UNLOCK TABLES;
SQL
mycp /var/lib/mysql/efl_lab/iv.ibd "${LAB_TMP:-/tmp}/iv.ibd"
ibf page "${LAB_TMP:-/tmp}/iv.ibd" 4 | sed -n '/레코드 사슬/,/supremum/p'
ibf sdi "${LAB_TMP:-/tmp}/iv.ibd" | grep -E "^  (테이블|열)"
```

예상 출력:

<!-- lab: expect -->
```text
+----+----+----+
| id | a  | b  |
+----+----+----+
|  1 | 10 |  7 |
|  2 | 21 |  7 |
|  3 | 30 | 33 |
+----+----+----+
+--------------------+
| TOTAL_ROW_VERSIONS |
+--------------------+
|                  1 |
+--------------------+
[레코드 사슬] offset  heap_no  상태        info      n_owned  next(상대)
                 99        0  infimum     -               1     +26
                125        2  일반          -               0     +26
                151        3  일반          -               0     +27
                178        4  일반          버전              0     -66
                112        1  supremum    -               4      +0
  테이블 iv 엔진 InnoDB row_format=2(2=DYNAMIC) mysqld_version_id=80411
  열 1: id           int            보임
  열 2: a            int            보임
  열 3: b            int            보임  [INSTANT 추가: version_added=1, 옛 행에 쓸 기본값 바이트=80000007]
  열 4: DB_TRX_ID                   숨김(SE)
  열 5: DB_ROLL_PTR                 숨김(SE)
```

SQL로 보면 세 행 모두 `b`가 있지만, 파일에서는 다릅니다. ALTER 전에 넣은 id=1·2 레코드는 머리에 버전 표시가 없고(`-`), 읽을 때 SDI에 적힌 기본값 바이트 `80000007`(= 7)로 `b`를 채웁니다. ALTER 뒤에 넣은 id=3만 `버전` 표시(info 0x40)를 달고 `b` 값을 직접 담습니다. id=2는 `a`만 제자리에서 고쳐 옛 형식을 유지했습니다. 레코드 간격도 id=1→2는 26바이트, id=3은 27바이트로, 머리에 붙은 버전 번호 1바이트만큼 깁니다. INSTANT가 순간에 끝나는 이유가 "기존 행을 하나도 다시 쓰지 않아서"라는 것이 바이트로 보입니다.

### 정리

```bash
myl <<< "DROP TABLE account, ledger, iv;"
docker compose -f "$MY_COMPOSE_FILE" --profile replica rm -sfv replica > /dev/null 2>&1; echo "replica 정리"
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| `lock_wait_timeout` 기본 1년 | DDL이 무한정 줄 서며 뒤 요청을 막음 | 운영 DDL은 세션에서 3~10초로, 실패 시 재시도 |
| INSTANT여도 MDL은 잡음 | 정의를 바꾸는 순간 배타 잠금 필요 | 실행 전 `INNODB_TRX`에서 긴 트랜잭션 확인 |
| INSTANT 열 변경은 64번까지 | 행 버전 기록 한도 | `TOTAL_ROW_VERSIONS` 확인, 넘으면 재작성 |
| 많은 DDL은 암묵적 커밋 | DDL 전에 트랜잭션 종료 | 마이그레이션은 DDL 단계와 데이터 단계를 나누고 각 단계 재실행 가능하게 |
| INPLACE 인덱스 추가 중 쓰기는 로그에 쌓임 | `innodb_online_alter_log_max_size`(기본 128MiB) 넘으면 DDL 실패 | 쓰기가 적은 시간, 값 증가 |
| `mysqldump`는 큰 DB에서 느림 | 행을 SQL로 풀고 다시 실행 | 큰 DB는 물리 백업(XtraBackup, Enterprise Backup, clone) |
| binlog 보관 기간 밖은 PITR 불가 | `binlog_expire_logs_seconds` 기본 30일 후 삭제 | 백업 주기 + binlog를 별도 저장소로 복사 |
| 복제본은 백업이 아님 | 실수도 즉시 복제됨 | 백업 + binlog 보관을 따로, 복원 연습을 정기적으로 |
| 공식 Docker 이미지에 `mysqlbinlog` 없음 | 서버 최소 패키지 | `SHOW BINLOG EVENTS`, 복제로 재적용, 또는 클라이언트 패키지가 있는 별도 이미지 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| ALTER 후 모든 쿼리가 멈춤 | MDL 줄서기(앞에 열린 트랜잭션) | `SELECT * FROM sys.schema_table_lock_waits\G`, `information_schema.INNODB_TRX` |
| `ERROR 1846 ALGORITHM=INSTANT is not supported` | 그 변경은 INSTANT 불가 | 오류의 `Reason`과 `Try ALGORITHM=...` 안내대로 다음 방식 검토 |
| 마이그레이션 롤백이 안 됨 | DDL 암묵적 커밋 | 스크립트에 DDL과 DML이 섞였는지 확인 |
| 복원했는데 잔액이 이상함 | 재적용 경계를 시각으로 자름, binlog 구간 누락 | `SHOW BINLOG EVENTS`로 GTID 경계, `GTID_SUBSET`으로 포함 여부 |
| 복제 연결 시 `ERROR 2061 Authentication requires secure connection` | `caching_sha2_password`가 공개키나 TLS를 요구 | `GET_SOURCE_PUBLIC_KEY = 1` 또는 `SOURCE_SSL = 1` |
| `Cannot replicate because the source purged required binary logs` | 필요한 binlog가 이미 삭제됨 | `SELECT @@gtid_purged;`(원본), 더 최근 백업에서 다시 시작 |

## 확인 문제

1. LAB 5-1에서 C의 SELECT는 A와 충돌하지 않는데 왜 기다렸나요?
2. INT 열을 BIGINT로 바꾸는 ALTER를 운영 중인 큰 테이블에 바로 실행하면 안 되는 이유는?
3. 복제본이 2대 있으면 백업이 필요 없나요?
4. LAB 5-7에서 `SQL_BEFORE_GTIDS` 대신 시각(“10시 5분까지”)으로 자르면 어떤 위험이 있나요?

<details><summary>답 보기</summary>

1. MDL 대기열은 먼저 온 순서로 처리됩니다. B의 `EXCLUSIVE` 요청이 먼저 줄 서 있었고, C의 `SHARED_READ`는 그 요청과 충돌하므로 B 뒤에서 기다립니다.
2. 타입 변경은 INSTANT·INPLACE가 안 되고 COPY만 가능해, 테이블 전체를 복사하는 동안 쓰기가 막히고 같은 크기의 공간이 더 필요합니다. 온라인 스키마 변경 도구(gh-ost, pt-online-schema-change)나 새 열 추가 후 점진 이전을 검토합니다.
3. 필요합니다. 잘못된 DELETE 같은 정상 커밋된 실수는 복제본에도 그대로 적용됩니다. 실수 이전 시점으로 돌아가려면 백업과 binlog가 있어야 합니다.
4. 같은 초에 커밋된 다른 트랜잭션이나 시간대 차이 때문에 실수 일부가 들어가거나 정상 트랜잭션이 빠질 수 있습니다. 트랜잭션 경계(GTID·위치)로 자르면 정확히 그 트랜잭션 직전에서 멈춥니다.

</details>

---

[← 04 옵티마이저와 실행](04-optimizer-execution.md) · [학습 순서](../learning-path.md) · [다음: 06 binlog·GTID·복제 →](06-binlog-replication.md)
