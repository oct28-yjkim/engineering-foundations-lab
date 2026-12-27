# 01. 저장소와 WAL 딥다이브 — 행은 어디에, 언제 안전해지나

[← 00 한눈에 보기](00-overview-first-query.md) · [학습 순서](../learning-path.md) · [다음: 02 MVCC와 격리 수준 →](02-mvcc-isolation.md)

[용어 사전](../glossary.md) · [공식 문서: 페이지 구조](https://www.postgresql.org/docs/18/storage-page-layout.html) · [WAL 소개](https://www.postgresql.org/docs/18/wal-intro.html) · [WAL 설정](https://www.postgresql.org/docs/18/wal-configuration.html)

주문을 등록한 앱에 `INSERT 0 1`이 찍혔습니다. 이어서 `COMMIT`을 보냈는데 연결이 끊겼습니다. 고객이 다시 주문 버튼을 누르면 주문은 한 건일까요, 두 건일까요?

두 시점을 구분해야 합니다. PostgreSQL이 주문을 **복구할 수 있게 된 순간**과 앱이 **성공을 확인한 순간** 사이에는 간격이 있습니다. 이 사이에 응답을 잃으면 주문은 남아 있는데 앱은 결과를 모릅니다.

먼저 행의 위치(`ctid`)와 갱신 전후의 버전을 살펴봅니다. 이어서 [장애 시점별 응답](#client-outcomes)을 비교하고 선행 기록 로그(WAL, Write-Ahead Log)로 커밋한 행을 복구합니다. [두 주문을 대조하는 실습](#lab-client-ack)에서는 주문 번호로 결과를 확인하고 중복 없이 재시도합니다.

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
| checkpoint | 복구를 시작할 책갈피 | 기준 시점까지 필요한 변경을 데이터 파일에 반영하고 복구 시작점을 기록 |
| crash recovery | 영수증 보고 장부 다시 맞추기 | 마지막으로 완료된 체크포인트가 가리키는 지점부터 필요한 WAL을 다시 적용 |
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

**그림 1-3. 동작 흐름: 명시적 트랜잭션에서 주문 한 건을 바꾸고 결과를 받는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant C as 주문 앱
    participant B as PostgreSQL
    participant M as 공유 버퍼와 WAL 버퍼
    participant W as WAL 파일
    participant D as 테이블 파일
    C->>B: BEGIN 후 UPDATE
    B->>M: 행의 새 버전과 변경 로그 기록
    B-->>C: UPDATE 1
    C->>B: COMMIT
    B->>M: 커밋 레코드 추가
    B->>W: 커밋 레코드까지 영구 저장 요청
    W-->>B: 동기화 완료
    Note over B,W: 여기부터 장애 후에도 복구 가능
    alt 응답 도착
        B-->>C: COMMIT 성공
    else 응답 유실
        B--xC: 연결 단절
        Note over C: 앱은 결과를 모름
    end
    Note over M,D: 이 예에서는 데이터 페이지를 나중에 기록
    B->>D: 변경된 페이지 쓰기
```

주문을 새로 넣는 `INSERT`도 같은 순서로 확정됩니다. 그림의 `UPDATE 1` 자리에 `INSERT 0 1`이 옵니다. 마지막 숫자 1은 처리한 행 수입니다.

**선행 기록 규칙**에 따라 데이터 페이지를 디스크에 쓰려면 그 변경을 복구할 WAL이 먼저 안전하게 기록돼야 합니다. 데이터 페이지 자체는 커밋 전에도, 커밋 후에도 기록될 수 있습니다. 메모리의 변경, 운영체제 캐시로의 쓰기(write), 영구 저장 장치까지의 동기화(flush)를 구분하세요.

체크포인트는 장애 후 다시 읽을 로그의 범위를 줄입니다. 커밋마다 체크포인트를 기다리지는 않습니다. 기본 설정에서는 체크포인트 뒤 처음 변경하는 페이지의 전체 이미지도 WAL에 기록해, 쓰기 도중 정전으로 일부만 기록된 페이지를 복구할 수 있습니다.

<a id="client-outcomes"></a>

### 주문 등록 중 연결이 끊기면 앱에는 무엇이 보일까?

일반 테이블을 쓰는 단일 주 서버에서 `fsync=on`, `synchronous_commit=on`을 가정합니다. 저장 장치는 동기화 요청을 지키고, 장애 후에도 같은 디스크를 사용할 수 있습니다. 여기서 클라이언트는 PostgreSQL에 직접 연결한 앱입니다.

| 장애가 난 순간 | 앱이 확인한 마지막 결과 | 같은 서버를 복구한 뒤 |
| --- | --- | --- |
| `BEGIN` 안에서 한 행을 넣고 `COMMIT`을 보내기 전에 세션 종료 | `INSERT 0 1`이나 `RETURNING`으로 주문 번호까지 받았을 수 있음 | 미커밋 주문은 남지 않음 |
| `COMMIT`을 보냈지만 커밋 레코드가 메모리에만 있을 때 정전 | 성공 응답 없이 연결 종료 또는 시간 초과 | 주문이 남지 않음 |
| 운영체제에 쓰기를 넘겼고 동기화 완료를 확인하기 전에 정전 | 역시 성공 응답 없음 | 유효한 커밋 기록이 실제로 남았는지에 따라 달라짐 |
| 커밋 기록의 동기화가 끝난 뒤 응답이 도착하기 전에 연결 단절 | 역시 성공 응답 없음 | 주문이 남음 |
| `COMMIT` 성공을 받은 직후, 테이블 페이지를 쓰기 전에 정전 | 커밋 성공 | WAL을 재생해 주문을 복구 |

**같은 시간 초과라도 결과는 다릅니다.** 앱은 오류 메시지만으로 커밋 기록이 메모리에 있었는지, 이미 디스크에 저장됐는지 알 수 없습니다. 실제로는 서버가 계속 처리하는 동안 앱의 대기 시간만 끝날 수도 있습니다. 드라이버에 따라 연결 종료, 소켓 읽기 오류, 시간 초과 등으로 보이며 PostgreSQL 오류 코드가 오지 않을 수도 있습니다.

**거절 응답이 도착한 경우**는 구별할 수 있습니다. 예를 들어 고유 제약을 `DEFERRABLE INITIALLY DEFERRED`로 정의하면 중복 검사를 커밋 때까지 미룹니다. `INSERT 0 1`을 받았더라도 `COMMIT`에서 서버가 `23505`(고유 키 중복)를 반환하면 이번 트랜잭션은 실패했습니다. 일반 기본 키는 보통 `INSERT` 단계에서 중복을 거절합니다. [커밋 거절과 재시도 검증 기록](../labs/validation.md#client-ack)

- **자동 커밋**에서 단일 `INSERT`를 실행하면 성공 시 암묵적으로 커밋합니다. 앱이 명령 전체의 성공을 확인하면 별도 `COMMIT` 응답은 없습니다. 실행 중 연결이 끊겼다면 이 경우도 결과가 불확실합니다.
- **비동기 커밋**(`synchronous_commit=off`)은 WAL 동기화 전에 성공을 알릴 수 있습니다. 그 사이에 서버가 멈추면 성공으로 확인한 주문도 사라질 수 있습니다.
- **웹 요청**에서는 데이터베이스와 주문 API, 주문 API와 고객 사이에 각각 응답이 오갑니다. 앱이 커밋 성공을 확인한 뒤에도 고객 화면에는 시간 초과가 뜰 수 있습니다. 데이터베이스 장애 시점만으로 HTTP 상태 코드를 정할 수는 없습니다.

### 결과를 모를 때 주문을 다시 보내도 될까?

앱이 주문 등록 전에 요청 번호 `B`를 만들어 보관했다고 합시다. `COMMIT` 응답을 잃었다면 새 연결로 **주 서버**에서 고객 번호와 `B`를 함께 조회합니다. [읽기 복제본](09-routing-and-replay.md)은 반영이 늦을 수 있습니다.

1. 이미 있으면 주문자와 상품, 수량이 원래 요청과 같은지 확인하고 저장된 결과를 돌려줍니다. 같은 번호에 내용이 다르면 충돌로 처리합니다.
2. 아직 보이지 않으면 첫 요청이 끝나지 않았을 수도 있습니다. 새 번호를 발급하지 말고 같은 번호로만 재시도합니다. 기본 키나 고유 제약이 중복 생성을 막습니다.
3. `ON CONFLICT DO NOTHING`으로 추가된 행이 없다면 새 쿼리로 기존 주문을 읽고 내용을 대조합니다. 주문 테이블의 고유 키가 외부 결제까지 보호하지는 않으므로 결제 요청에도 중복 방지 수단이 필요합니다.

[공식 문서 · 연결 종료](https://www.postgresql.org/docs/18/protocol-flow.html) · [트랜잭션](https://www.postgresql.org/docs/18/tutorial-transactions.html) · [비동기 커밋](https://www.postgresql.org/docs/18/wal-async-commit.html) · [중복 처리](https://www.postgresql.org/docs/18/sql-insert.html)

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

**실습 목표**　주문을 넣은 세션의 출력과 새 연결에서 조회한 주문을 대조합니다.

1. **Skydive에 요청** “주문 A와 B가 언제 갈라지는지 물어봐 줘. 커밋 전에 본 값과 새 연결에서 볼 값을 먼저 예측해 볼게.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 테이블 파일과 ctid’입니다.
3. **결과 확인** 체크포인트 전후 통계와 WAL 재생 순서, 복구한 행을 확인하세요. Skydive에 “내 결과와 아래 재검증 기록을 비교하고, 차이가 있으면 처음 달라진 단계에서 멈춰 줘.”라고 요청하세요.

**마무리 질문** 두 세션 모두 `created`까지만 보였다면 어느 주문이 남았는지 어떻게 확인할까요?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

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

<a id="lab-recheck"></a>

### LAB 1-4. dirty page와 checkpoint

> **재검증 통과 · 2026-12-27**　체크포인트 요청이 1회 늘고 버퍼 1,341개가 기록됐습니다. 비교 기준은 두 수치의 증가 여부입니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639592)

```bash
pg -qc "CREATE EXTENSION IF NOT EXISTS pg_buffercache"
pg -qc "UPDATE dd.s01 SET note = 'z' WHERE id <= 5000"
pg -v ON_ERROR_STOP=1 <<'SQL'
SELECT count(*) FILTER (WHERE isdirty) AS dirty_before FROM pg_buffercache;
SELECT num_requested AS requests, buffers_written AS written
  FROM pg_stat_checkpointer \gset
CHECKPOINT;
SELECT count(*) FILTER (WHERE isdirty) AS dirty_after FROM pg_buffercache;
SELECT num_requested - :requests AS new_requests,
       buffers_written - :written AS pages_written,
       num_requested > :requests AND buffers_written > :written AS flushed
  FROM pg_stat_checkpointer;
SQL
```

예상 출력에서 `dirty_before`와 `dirty_after`는 관찰값입니다. 실행기는 요청 수와 기록한 버퍼 수가 모두 늘었는지 확인합니다.

<!-- lab: expect -->
```text
dirty_before
CHECKPOINT
dirty_after
new_requests | pages_written | flushed
| t
```

`UPDATE`가 메모리에서 바꾼 페이지를 체크포인트가 디스크에 기록합니다. 다른 세션과 백그라운드 기록 작업도 이 통계에 포함되므로 두 시점의 dirty page 차이와 `pages_written`이 정확히 일치할 필요는 없습니다. 평소에는 `checkpoint_timeout` 또는 WAL 누적량에 따라 자동으로 실행됩니다.

### LAB 1-5. 강제 종료 후 복구 (crash recovery)

> **재검증 통과 · 2026-12-27**　이번 재시작 로그에서 비정상 종료, WAL 재생 시작·완료, 접속 준비를 순서대로 확인했습니다. 복구된 행은 `id=1`이었습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639592)

`INSERT`가 자동 커밋된 뒤 전용 컨테이너를 `SIGKILL`로 종료합니다. 정상 종료 때 수행하는 체크포인트를 거치지 않습니다. 운영체제 캐시는 살아 있으므로 실제 정전과는 조건이 다릅니다.

```bash
pg -v ON_ERROR_STOP=1 -c "CREATE TABLE IF NOT EXISTS dd.crash (id int, at timestamptz DEFAULT now())" \
   -c "TRUNCATE dd.crash" -c "INSERT INTO dd.crash(id) VALUES (1)" \
   -c "SELECT pg_current_wal_lsn()"
docker compose -f "$PG_COMPOSE_FILE" kill -s SIGKILL postgres
docker compose -f "$PG_COMPOSE_FILE" up -d --wait postgres
# 이번 재시작부터의 서버 로그만 가져옵니다.
cid=$(docker compose -f "$PG_COMPOSE_FILE" ps -q postgres)
started=$(docker inspect -f '{{.State.StartedAt}}' "$cid")
docker logs --since "$started" "$cid" 2>&1 | grep -E 'interrupted|automatic recovery|redo (starts|done)|ready to accept'
pg -Atc "SELECT 'recovered id=' || id FROM dd.crash"
```

예상 출력에서 로그의 시각, PID, LSN은 매번 달라집니다.

<!-- lab: expect -->
```text
INSERT 0 1
database system was interrupted
automatic recovery in progress
redo starts at
redo done at
database system is ready to accept connections
recovered id=1
```

`redo starts at`은 WAL 재생을 시작한 위치이고 `redo done at`은 마지막으로 재생한 레코드의 위치입니다. 두 로그가 순서대로 나온 뒤 접속 준비 메시지와 커밋한 행까지 확인해야 복구를 검증할 수 있습니다. 이 실험은 `dd.crash`의 이전 데이터를 지우므로 전용 실습 DB에서만 실행합니다.

<a id="lab-client-ack"></a>

<a id="lab-1-6-똑같이-insert-0-1까지만-보인-두-주문"></a>

### LAB 1-6. 두 요청 모두 성공처럼 보였는데 주문은 왜 한 건일까?

고객 7번이 700원짜리 책 `BOOK`을 한 권씩 두 번 주문합니다. 처음 재고는 두 권이고 **A와 B는 서로 다른 주문**입니다. 고객이 B의 응답을 못 보고 다시 누르면 앱은 처음 사용한 B를 그대로 보냅니다.

주문 함수는 한 트랜잭션 안에서 주문을 등록하고 재고를 차감한 뒤 결제할 내역을 `outbox`에 남깁니다. 이 표는 결제 요청을 전달하기 위한 대기 목록입니다. [M14](../advanced/07-production-and-capstone.md#order-payments)에서 이 목록을 별도 모의 결제 원장과 대조합니다.

| 요청 | 앱에 보이는 결과 | 서버에서 일어난 일 |
| --- | --- | --- |
| A | `BEGIN/created` | 주문 함수가 끝난 직후, 커밋 전 세션을 닫음 |
| B | `BEGIN/created` | 커밋한 뒤 그 응답만 화면에 표시하지 않음 |

`created`는 이 실습 함수의 반환값입니다. 앞에서 본 `INSERT 0 1`과 마찬가지로 아직 커밋 성공을 보장하지 않습니다. A는 `\q`로 세션을 닫고 B는 [psql의 `\o`](https://www.postgresql.org/docs/18/app-psql.html)로 커밋 결과를 숨깁니다. B의 응답은 psql까지 도착하며 실제 네트워크를 끊지는 않습니다.

**먼저 예측하세요.** 새 연결에서 어떤 주문이 보일까요? A와 B를 각각 다시 보내면 재고는 몇 권 줄어들까요? [공통 준비](../learning-path.md#order-lab) 후 실행합니다.

```bash
pg_orders ack
```

<!-- lab: expect match=exact -->
```text
A=BEGIN/created B=BEGIN/created
before=B stock=1
A=created
B=replay
B(qty=2)=payload_mismatch
after=A,B stock=0 outbox=2
```

`before`에서 B만 남고 재고는 한 권입니다. 재시도할 때 A만 새로 저장합니다. B는 이미 처리한 요청이어서 `replay`를 돌려주며 재고를 다시 차감하지 않습니다. 같은 B에 수량을 2로 바꿔 보내면 `payload_mismatch`로 거절합니다. 서로 다른 주문 두 건에 결제할 내역도 두 건입니다. [단계별 실측 결과](../labs/validation.md#order-benchmark)

[주문 함수](../sql/orders/schema.sql)는 `UNIQUE (customer_id, request_id)`로 중복 저장을 막습니다. 삽입된 행이 없으면 기존 수량까지 대조합니다. 이 예제는 단일 상품과 고정 가격만 다룹니다. 상품과 가격도 입력받는 서비스라면 비교 범위에 넣어야 합니다.

**다음 실험**　[02강에서 고유 제약을 제거하고 격리 수준만 바꿔](02-mvcc-isolation.md#order-isolation) 같은 고객의 B 두 건을 동시에 보내세요. 두 번 모두 저장되는지 확인합니다.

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
| 동기 커밋의 WAL 대기 | 작은 트랜잭션을 많이 하면 디스크 fsync가 병목 | 여러 행을 한 트랜잭션으로 묶기. 잃어도 되는 데이터만 `synchronous_commit=off` |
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
2. 기본 동기 커밋에서 성공 응답을 받은 직후 정전이 났습니다. 데이터 파일에는 아직 변경이 없습니다. 데이터는 사라지나요?
3. 체크포인트를 더 자주 수행하면 어떤 쓰기 비용이 늘어나나요?
4. `COMMIT`을 보낸 직후 연결이 끊겼습니다. 주문 실패로 처리하고 새 주문 번호를 발급해도 될까요?

<details markdown="1">
<summary>답 보기</summary>

1. 옛 버전 1만 개가 남은 채 새 버전 1만 개가 추가되어 2만 개가 됩니다. VACUUM 전까지 옛 버전이 공간을 차지합니다.
2. 복구됩니다. 성공을 응답하기 전에 커밋 레코드까지 WAL을 영구 저장했기 때문입니다.
3. checkpoint 직후 첫 변경마다 full page image를 WAL에 쓰므로 WAL 양과 I/O가 늘어납니다. dirty page를 자주 내려쓰는 비용도 커집니다.
4. 응답을 받지 못해도 주문이 남을 수 있습니다. 원래 요청 번호로 주 서버를 조회하고, 재시도할 때도 같은 번호를 사용합니다.

</details>

---

[← 00 한눈에 보기](00-overview-first-query.md) · [학습 순서](../learning-path.md) · [다음: 02 MVCC와 격리 수준 →](02-mvcc-isolation.md)
