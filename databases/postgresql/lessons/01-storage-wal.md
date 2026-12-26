# 01. 저장소와 WAL 딥다이브 — 행은 어디에, 언제 안전해지나

[← 00 한눈에 보기](00-overview-first-query.md) · [학습 순서](../learning-path.md) · [다음: 02 MVCC와 격리 수준 →](02-mvcc-isolation.md)

[용어 사전](../glossary.md) · [공식 문서: 페이지 구조](https://www.postgresql.org/docs/18/storage-page-layout.html) · [WAL 소개](https://www.postgresql.org/docs/18/wal-intro.html) · [WAL 설정](https://www.postgresql.org/docs/18/wal-configuration.html)

주문을 저장하고 성공 응답을 받았는데 데이터 파일에는 아직 안 보일 수 있습니다. PostgreSQL은 기본 설정에서 변경 기록인 **WAL**부터 디스크에 남깁니다. 서버가 멈추면 이 기록을 읽어 8KB짜리 페이지에 변경을 다시 적용할 수 있습니다.

이 강의를 마치면:

- 테이블 파일 경로와 페이지 수, 행의 물리 위치(ctid)를 직접 확인합니다.
- UPDATE가 행을 "고치는" 것이 아니라 **새 버전을 추가**한다는 것을 페이지 안에서 봅니다.
- 서버를 강제 종료(SIGKILL)한 뒤 WAL 재적용으로 commit된 행이 살아나는 것을 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| page (block) | 공책 한 장 | 8KB 고정 크기. 테이블·인덱스 파일은 페이지의 연속 |
| heap | 순서 없는 공책 | 행을 저장하는 테이블의 본체. 정해진 키 순서 없이 페이지의 빈자리에 행을 넣습니다. |
| tuple | 공책에 적은 한 줄 | 행의 한 버전. UPDATE하면 tuple이 하나 더 생김 |
| ctid | (쪽 번호, 줄 번호) | tuple의 물리 위치. `(0,3)` = 0번 페이지 3번 칸 |
| line pointer | 목차 | 페이지 앞쪽의 칸 목록. 실제 tuple 위치를 가리킴 |
| LSN | 영수증 일련번호 | WAL 안의 위치(바이트 오프셋). `0/8648740` 형태 |
| dirty page | 고쳤지만 아직 원본에 안 옮긴 장 | 메모리에서는 바뀌었지만 데이터 파일엔 아직 옛 내용 |
| checkpoint | "여기까지 원본 반영" 도장 | dirty page를 모두 내려쓰고, 복구 시작점을 기록 |
| crash recovery | 영수증 보고 장부 다시 맞추기 | 마지막 checkpoint 이후 WAL을 다시 적용 |
| TOAST | 별책 부록 | 약 2KB가 넘는 큰 값은 압축하거나 별도 테이블로 분리 |

## 2. 구조

**그림 1-1. 물리 구조: 테이블 파일·8KB 페이지·보조 파일**

```mermaid
flowchart LR
    subgraph FILE["테이블 파일 base/16384/16526"]
        P0["page 0"] --- P1["page 1"] --- PN["... page 17"]
    end
    subgraph PAGE["page 0 내부 (8KB)"]
        H["페이지 헤더<br/>(LSN 포함)"]
        LP["line pointer<br/>1 2 3 ..."]
        FREE["빈 공간"]
        T["tuple들<br/>(뒤에서부터 채움)"]
        H --- LP --- FREE --- T
    end
    P0 -.-> PAGE
    subgraph SIDE["보조 파일"]
        FSM["_fsm<br/>페이지별 빈 공간"]
        VM["_vm<br/>모두 보이는 페이지 표시"]
    end
    FILE --- SIDE
```

**그림 1-2. 논리 구조: 논리 행·tuple 버전·WAL 레코드의 관계**

```mermaid
flowchart LR
    ROW["논리 행<br/>dd.acct id=1"] --> V1["tuple 버전 1<br/>ctid (0,1)"]
    ROW --> V2["tuple 버전 2<br/>UPDATE 뒤 ctid (0,2)"]
    V1 -. "t_ctid로 새 버전을 가리킴" .-> V2
    UPD["UPDATE 한 번"] --> REC["WAL 레코드<br/>LSN = WAL 안 위치"]
    REC -. "페이지 헤더 pd_lsn에 기록" .-> PG["page 0"]
    V1 --- PG
    V2 --- PG
    CK["checkpoint"] -. "장애 복구 시 redo 시작점" .-> REC
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class ROW,V1,V2 store
    class UPD,REC proc
    class CK ctrl
```

| 위치 | 내용 |
| --- | --- |
| `$PGDATA/base/<DB OID>/<파일 번호>` | 테이블·인덱스 본체. 1GB마다 `.1`, `.2` 파일로 나뉨 |
| `..._fsm` | Free Space Map. INSERT가 빈자리 있는 페이지를 빨리 찾게 함 |
| `..._vm` | Visibility Map. "이 페이지는 모두에게 보임" 표시. Index Only Scan과 VACUUM이 사용 |
| `$PGDATA/pg_wal/` | WAL 파일. 기본 16MB 단위, 이름 `000000010000000000000008` = 타임라인 1, 8번째 세그먼트 |
| `$PGDATA/global/pg_control` | 마지막 checkpoint 위치 등 클러스터 상태 |

## 3. 동작 흐름: UPDATE 한 번과 commit

**그림 1-3. 동작 흐름: UPDATE 한 번과 commit**

```mermaid
sequenceDiagram
    autonumber
    participant B as backend
    participant SB as shared buffers
    participant WB as WAL buffers
    participant WAL as pg_wal (디스크)
    participant CP as checkpointer
    participant D as 데이터 파일
    B->>SB: 대상 페이지 찾기 (없으면 디스크에서 읽기)
    B->>SB: 옛 tuple의 xmax 표시 + 새 tuple 추가 (페이지 dirty)
    B->>WB: "page 0에 이런 변경" WAL 레코드 기록
    B->>WB: COMMIT 레코드
    B->>WAL: WAL을 COMMIT 레코드까지 fsync
    B-->>B: 클라이언트에 COMMIT 응답
    Note over SB,D: 데이터 파일은 아직 옛 내용
    CP->>SB: (주기적으로) dirty page 수집
    CP->>D: 내려쓰기 + fsync
    CP->>WAL: checkpoint 레코드, 이전 WAL 재활용 가능
```

**WAL 먼저 규칙(Write-Ahead):** 데이터 페이지를 디스크에 쓰기 전에, 그 페이지를 바꾼 WAL이 먼저 디스크에 있어야 합니다. 그래서 commit은 WAL 순차 쓰기 한 번이면 끝나고, 무작위 위치의 데이터 파일 쓰기는 나중에 모아서 합니다.

checkpoint 직후 페이지를 처음 바꿀 때는 페이지 전체를 WAL에 한 번 통째로 적습니다(full page image). 쓰기 도중 정전으로 페이지가 반쯤 쓰인 경우를 복구하기 위해서입니다. 그래서 checkpoint가 잦으면 WAL 양이 늘어납니다.

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 파일 위치·크기 | `pg_relation_filepath('t')`, `pg_relation_size('t')`, `pg_total_relation_size('t')` |
| 행의 물리 위치 | `SELECT ctid, xmin, xmax, * FROM t;` |
| 페이지 내부 | `CREATE EXTENSION pageinspect;` → `heap_page_items(get_raw_page('t', 0))` |
| 메모리에 올라온 페이지 | `CREATE EXTENSION pg_buffercache;` → `SELECT count(*) FILTER (WHERE isdirty) FROM pg_buffercache;` |
| WAL 위치 | `pg_current_wal_lsn()`, `pg_wal_lsn_diff(a, b)`, `pg_walfile_name(lsn)` |
| checkpoint | `CHECKPOINT;`, `SELECT * FROM pg_stat_checkpointer;` |
| WAL 통계 | `SELECT wal_records, wal_fpi, wal_bytes FROM pg_stat_wal;` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　행을 쓰기 전후의 파일과 로그 → 관계 크기와 WAL 위치의 변화

1. **Skydive에 요청** “이 실습에서 ‘행을 쓰기 전후의 파일과 로그’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 테이블 파일과 ctid’입니다.
3. **결과 확인** **관계 크기와 WAL 위치의 변화**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** UPDATE t SET x = x + 1을 1만 행에 실행하면 테이블 tuple 수는 어떻게 되나요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/postgresql/labs/env.sh   # 저장소 루트에서
lab_up                                   # 기동 + Healthy 대기 + 실험 스키마 dd
```

### LAB 1-1. 테이블 파일과 ctid

```bash
pg <<'SQL'
DROP TABLE IF EXISTS dd.s01;
CREATE TABLE dd.s01 (id int PRIMARY KEY, note text);
INSERT INTO dd.s01 SELECT g, repeat('x', 100) FROM generate_series(1, 1000) g;
SELECT pg_relation_filepath('dd.s01') AS file, pg_relation_size('dd.s01') AS bytes,
       pg_relation_size('dd.s01') / current_setting('block_size')::int AS pages;
SELECT ctid, id FROM dd.s01 WHERE id IN (1, 2, 60, 61, 1000) ORDER BY id;
SQL
```

예상 출력(파일 번호는 환경마다 다름):

<!-- lab: expect -->
```text
DROP TABLE
CREATE TABLE
INSERT 0 1000
       file       | bytes  | pages
------------------+--------+-------
 base/16384/16526 | 147456 |    18
(1 row)

  ctid   |  id
---------+------
 (0,1)   |    1
 (0,2)   |    2
 (1,2)   |   60
 (1,3)   |   61
 (17,14) | 1000
(5 rows)
```

100바이트짜리 행이 한 페이지에 약 59개 들어가서 1,000행이 18페이지가 됐습니다. 실제 파일도 확인합니다.

```bash
F=$(pg -Atc "SELECT pg_relation_filepath('dd.s01')")
pgsh "ls -l \$PGDATA/$F*"
```

`16526`(본체) 파일이 147456바이트입니다. `_fsm`, `_vm`은 VACUUM 후에 생깁니다.

### LAB 1-2. UPDATE는 새 버전을 추가한다

```bash
pg <<'SQL'
CREATE EXTENSION IF NOT EXISTS pageinspect;
DROP TABLE IF EXISTS dd.s01b;
CREATE TABLE dd.s01b (id int PRIMARY KEY, note text);
INSERT INTO dd.s01b VALUES (1, 'v1'), (2, 'v1');
UPDATE dd.s01b SET note = 'v2' WHERE id = 1;
SELECT lp, lp_flags, t_xmin, t_xmax, t_ctid FROM heap_page_items(get_raw_page('dd.s01b', 0));
SELECT ctid, xmin, xmax, * FROM dd.s01b ORDER BY id;
SQL
```

예상 출력(XID 숫자는 환경마다 다름):

<!-- lab: expect -->
```text
CREATE EXTENSION
DROP TABLE
CREATE TABLE
INSERT 0 2
UPDATE 1
 lp | lp_flags | t_xmin | t_xmax | t_ctid
----+----------+--------+--------+--------
  1 |        1 |    760 |    761 | (0,3)
  2 |        1 |    760 |      0 | (0,2)
  3 |        1 |    761 |      0 | (0,3)
(3 rows)

 ctid  | xmin | xmax | id | note
-------+------+------+----+------
 (0,3) |  761 |    0 |  1 | v2
 (0,2) |  760 |    0 |  2 | v1
(2 rows)
```

첫 줄의 옛 버전은 `t_xmax`에 적힌 트랜잭션(UPDATE)이 지웠고, `t_ctid`가 새 버전 `(0,3)`을 가리킵니다. 셋째 줄이 그 새 버전입니다.

페이지에는 tuple이 3개 있지만 SELECT에는 2행만 보입니다. 옛 버전(lp 1)은 `t_xmax=773`으로 "삭제됨" 표시가 되어 있고, 773 트랜잭션이 commit됐으니 더 이상 보이지 않습니다. 이 옛 버전을 치우는 것이 VACUUM입니다([05강](05-vacuum-hot.md)). 누가 어떤 버전을 보는지는 [02강](02-mvcc-isolation.md)에서 다룹니다.

### LAB 1-3. WAL이 얼마나 생기나

```bash
pg <<'SQL'
SELECT pg_current_wal_lsn() AS before \gset
INSERT INTO dd.s01 SELECT g, repeat('y', 100) FROM generate_series(1001, 11000) g;
SELECT pg_current_wal_lsn() AS after,
       pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), :'before')) AS wal_written,
       pg_size_pretty(pg_relation_size('dd.s01')) AS table_size;
SELECT pg_walfile_name(pg_current_wal_lsn());
SQL
```

예상 출력:

<!-- lab: expect -->
```text
INSERT 0 10000
   after   | wal_written | table_size
-----------+-------------+------------
 0/86033E0 | 2214 kB     | 1520 kB
(1 row)

     pg_walfile_name
--------------------------
 000000010000000000000008
(1 row)
```

1만 행을 넣었더니 테이블은 1.5MB인데 WAL은 2.2MB가 생겼습니다. WAL에는 테이블 행뿐 아니라 **기본 키 인덱스 변경**과 레코드 헤더도 들어가기 때문입니다. 인덱스가 많을수록 쓰기 비용(WAL)이 커집니다.

### LAB 1-4. dirty page와 checkpoint

```bash
pg -qc "CREATE EXTENSION IF NOT EXISTS pg_buffercache"
pg -qc "UPDATE dd.s01 SET note = 'z' WHERE id <= 5000"
pg -c "SELECT count(*) FILTER (WHERE isdirty) AS dirty FROM pg_buffercache" \
   -c "SELECT num_timed, num_requested, buffers_written FROM pg_stat_checkpointer" \
   -c "CHECKPOINT" \
   -c "SELECT count(*) FILTER (WHERE isdirty) AS dirty FROM pg_buffercache" \
   -c "SELECT num_timed, num_requested, buffers_written FROM pg_stat_checkpointer"
```

예상 출력(숫자는 실행 시점마다 다름):

<!-- lab: expect -->
```text
 dirty
-------
   369
(1 row)

 num_timed | num_requested | buffers_written
-----------+---------------+-----------------
         0 |             2 |            7572
(1 row)

CHECKPOINT
 dirty
-------
     0
(1 row)

 num_timed | num_requested | buffers_written
-----------+---------------+-----------------
         0 |             3 |            7941
(1 row)
```

UPDATE 직후 메모리에 dirty page 292개가 있었고, `CHECKPOINT`가 이를 모두 내려써서 0이 됐습니다. `buffers_written`이 정확히 292만큼 늘었습니다. 평소에는 `checkpoint_timeout`(기본 5분) 또는 WAL이 `max_wal_size`(기본 1GB)만큼 쌓이면 자동으로 일어납니다.

### LAB 1-5. 강제 종료 후 복구 (crash recovery)

commit 직후 서버를 `SIGKILL`로 죽입니다. 정상 종료가 아니므로 checkpoint 없이 끝납니다.

```bash
pg -c "CREATE TABLE IF NOT EXISTS dd.crash (id int, at timestamptz DEFAULT now())" \
   -c "INSERT INTO dd.crash(id) VALUES (1)" \
   -c "SELECT pg_current_wal_lsn()"
docker compose -f "$PG_COMPOSE_FILE" kill -s SIGKILL postgres
docker compose -f "$PG_COMPOSE_FILE" up -d --wait postgres
docker compose -f "$PG_COMPOSE_FILE" logs --since 30s postgres | grep -E 'interrupted|not properly|redo|ready'
pg -c "SELECT id FROM dd.crash"
```

예상 출력:

<!-- lab: expect -->
```text
CREATE TABLE
INSERT 0 1
 pg_current_wal_lsn
--------------------
 0/8747F08
(1 row)

 Container engineering-foundations-postgresql-lab-postgres-1 Killing
 Container engineering-foundations-postgresql-lab-postgres-1 Killed
 Container engineering-foundations-postgresql-lab-postgres-1 Starting
 Container engineering-foundations-postgresql-lab-postgres-1 Started
 Container engineering-foundations-postgresql-lab-postgres-1 Waiting
 Container engineering-foundations-postgresql-lab-postgres-1 Healthy
postgres-1  | 2026-12-06 08:22:01.891 UTC [55] LOG:  database system is ready to accept connections
postgres-1  | 2026-12-06 08:22:10.418 UTC [59] LOG:  checkpoint complete: wrote 6595 buffers (40.3%), wrote 3 SLRU buffers; 0 WAL file(s) added, 0 removed, 6 recycled; write=0.058 s, sync=0.059 s, total=0.121 s; sync files=327, longest=0.039 s, average=0.001 s; distance=102389 kB, estimate=102389 kB; lsn=0/7B71410, redo lsn=0/7B71410
postgres-1  | PostgreSQL init process complete; ready for start up.
postgres-1  | 2026-12-06 08:22:10.529 UTC [1] LOG:  database system is ready to accept connections
postgres-1  | 2026-12-06 08:22:14.533 UTC [85] LOG:  checkpoint complete: wrote 977 buffers (6.0%), wrote 3 SLRU buffers; 0 WAL file(s) added, 1 removed, 0 recycled; write=0.006 s, sync=0.008 s, total=0.023 s; sync files=15, longest=0.006 s, average=0.001 s; distance=7810 kB, estimate=7810 kB; lsn=0/8311EA8, redo lsn=0/8311EA8
postgres-1  | 2026-12-06 08:22:14.937 UTC [1] LOG:  database system is ready to accept connections
postgres-1  | 2026-12-06 08:22:22.056 UTC [30] LOG:  checkpoint complete: wrote 369 buffers (2.3%), wrote 3 SLRU buffers; 0 WAL file(s) added, 0 removed, 0 recycled; write=0.005 s, sync=0.009 s, total=0.016 s; sync files=55, longest=0.003 s, average=0.001 s; distance=4216 kB, estimate=4216 kB; lsn=0/8730248, redo lsn=0/87301F0
postgres-1  | 2026-12-06 08:22:22.895 UTC [32] LOG:  database system was interrupted; last known up at 2026-12-06 08:22:22 UTC
postgres-1  | 2026-12-06 08:22:22.962 UTC [32] LOG:  database system was not properly shut down; automatic recovery in progress
postgres-1  | 2026-12-06 08:22:22.963 UTC [32] LOG:  redo starts at 0/87301F0
postgres-1  | 2026-12-06 08:22:22.964 UTC [32] LOG:  redo done at 0/8747EE0 system usage: CPU: user: 0.00 s, system: 0.00 s, elapsed: 0.00 s
postgres-1  | 2026-12-06 08:22:22.973 UTC [30] LOG:  checkpoint complete: wrote 20 buffers (0.1%), wrote 3 SLRU buffers; 0 WAL file(s) added, 0 removed, 0 recycled; write=0.002 s, sync=0.004 s, total=0.007 s; sync files=20, longest=0.001 s, average=0.001 s; distance=95 kB, estimate=95 kB; lsn=0/8747F08, redo lsn=0/8747F08
postgres-1  | 2026-12-06 08:22:22.975 UTC [1] LOG:  database system is ready to accept connections
 id
----
  1
(1 row)
```

`redo starts at 0/8931A58`는 마지막 checkpoint의 위치이고, `redo done at 0/8949798`은 INSERT 직후 LSN(`0/89497C0`) 바로 앞입니다. 그 사이의 WAL(약 95KB)만 다시 적용해서 commit된 행이 살아났습니다.

### 정리

```bash
pg -c "DROP TABLE IF EXISTS dd.s01, dd.s01b"
```

`dd.crash`는 [06강](06-backup-replication.md)에서 다시 씁니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| UPDATE = 새 버전 추가 | 자주 바뀌는 테이블이 부풀고 인덱스도 커짐 | autovacuum 관찰, HOT update 유도([05강](05-vacuum-hot.md)) |
| 페이지 크기 8KB 고정 | 한 행은 페이지 하나를 넘을 수 없음 | 큰 값은 TOAST가 자동 분리. 바꾸려면 소스 빌드 옵션 |
| 열 최대 1,600개 | 넓은 테이블 생성 실패 | 정규화 또는 `jsonb` |
| commit 때마다 WAL fsync | 작은 트랜잭션을 많이 하면 디스크 fsync가 병목 | 여러 행을 한 트랜잭션으로 묶기. 잃어도 되는 데이터만 `synchronous_commit=off` |
| `fsync=off`는 위험 | 정전 시 데이터 파일이 깨져 복구 불가 | 학습 컨테이너에서도 쓰지 않음 |
| checkpoint가 잦으면 | full page image로 WAL이 급증, I/O 몰림 | 로그의 `checkpoints are occurring too frequently` 경고 확인 후 `max_wal_size` 상향 |
| `pg_wal` 디스크가 가득 차면 | 서버가 PANIC으로 멈춤 | 원인(복제 슬롯·archive 실패·긴 checkpoint) 제거. WAL 파일을 손으로 지우지 않음 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `pg_wal` 디렉터리가 계속 커짐 | `SELECT slot_name, active, restart_lsn FROM pg_replication_slots;`(버려진 슬롯), `pg_stat_archiver`의 `failed_count`, `SHOW max_wal_size` |
| 쓰기가 주기적으로 느려짐 | 서버 로그의 `checkpoint complete: ... write=... sync=...`, `pg_stat_checkpointer.num_requested`가 빨리 느는지 |
| 테이블 크기가 행 수에 비해 큼 | `pg_stat_user_tables.n_dead_tup`, [05강](05-vacuum-hot.md) |
| 기동 시 `redo starts at`가 오래 걸림 | 마지막 checkpoint 이후 WAL 양. `checkpoint_timeout`이 너무 길지 않은지 |
| `invalid page in block` | 디스크·파일 손상. `data_checksums=on`(PG18 기본)이면 손상 위치가 로그에 나옴. 백업에서 복구([06강](06-backup-replication.md)) |

## 확인 문제

1. `UPDATE t SET x = x + 1`을 1만 행에 실행하면 테이블 tuple 수는 어떻게 되나요?
2. commit 응답을 받은 직후 정전이 났습니다. 데이터 파일에는 아직 변경이 없습니다. 데이터는 사라지나요?
3. checkpoint를 1분마다 하면 장애 복구는 빨라지는데, 무엇이 나빠지나요?

<details><summary>답 보기</summary>

1. 옛 버전 1만 개가 남은 채 새 버전 1만 개가 추가되어 2만 개가 됩니다. VACUUM 전까지 옛 버전이 공간을 차지합니다.
2. 사라지지 않습니다. commit 전에 WAL이 디스크에 fsync됐으므로, 재기동 시 crash recovery가 WAL을 다시 적용합니다.
3. checkpoint 직후 첫 변경마다 full page image를 WAL에 쓰므로 WAL 양과 I/O가 늘어납니다. dirty page를 자주 내려쓰는 비용도 커집니다.

</details>

---

[← 00 한눈에 보기](00-overview-first-query.md) · [학습 순서](../learning-path.md) · [다음: 02 MVCC와 격리 수준 →](02-mvcc-isolation.md)
