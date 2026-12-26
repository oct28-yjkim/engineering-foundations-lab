# 05. MergeTree 계열 엔진과 Materialized View 딥다이브 — merge가 대신 해 주는 일과 해 주지 않는 일

[← 04 INSERT·merge·mutation](04-insert-merge-mutation.md) · [학습 순서](../learning-path.md) · [다음: 06 JOIN·집계 →](06-joins-and-aggregation.md)

[용어 사전](../glossary.md) · [공식 문서](https://clickhouse.com/docs/engines/table-engines/mergetree-family)

같은 주문의 이전 값과 수정한 값을 모두 넣었습니다. ReplacingMergeTree가 **병합**을 마치기 전에는 두 행이 함께 보일 수 있습니다. 최신 값만 읽는 방법을 알아보고, 입력할 때마다 계산하는 뷰에서도 합계가 맞는지 확인합니다.

이 강의를 마치면:

- 엔진 다섯 가지를 "merge 때 무엇을 합치는가"로 구분합니다.
- ReplacingMergeTree에서 merge 전 중복이 보이는 것을 확인하고, `FINAL`과 `argMax`로 최신값을 만듭니다.
- AggregatingMergeTree + Materialized View로 일별 집계를 만들고, backfill과 원본 삭제가 집계에 어떻게 반영되는지(또는 안 되는지) 실측합니다.
- Refreshable MV와 projection을 언제 쓰는지 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 엔진 | 테이블의 정리 규칙 | `ENGINE = ...`. MergeTree 계열은 모두 part를 쓰고 merge하며, merge할 때 하는 일만 다름 |
| ReplacingMergeTree | 같은 이름표의 옛 쪽지를 버리는 서랍 | 정렬 키가 같은 행 중 `version`이 가장 큰 행만 merge 후 남김 |
| `is_deleted` | "삭제됨" 도장 | Replacing에서 최신 행에 1이 찍혀 있으면 `FINAL` 결과에서 빠짐 |
| `FINAL` | 지금 바로 정리한 척 보기 | 읽는 순간 merge 규칙을 적용해서 결과를 냄. 테이블 파일은 바꾸지 않음 |
| AggregatingMergeTree | 반쯤 계산한 메모를 합치는 서랍 | 정렬 키가 같은 행의 집계 상태(`-State`)를 merge 때 합침 |
| `-State` / `-Merge` | 중간 계산 메모 / 메모 합쳐 답 내기 | `uniqState(x)`는 중간 상태(바이너리), `uniqMerge(s)`는 상태를 합쳐 최종 숫자로 |
| Materialized View(MV) | 우편함에 붙은 자동 복사기 | 원본에 새로 들어온 행 묶음에만 SELECT를 실행하고 그 결과를 대상 표에 저장하는 기능 |
| backfill | 복사기 설치 전 편지 다시 넣기 | MV 생성 전부터 있던 데이터를 `INSERT ... SELECT`로 직접 넣는 작업 |
| Refreshable MV | 정해진 시각에 다시 찍는 사진 | `REFRESH EVERY`마다 SELECT 전체를 다시 실행해 결과를 통째로 바꿈 |
| Projection | 같은 책을 다른 순서로 엮은 찾아보기 | 테이블 안에 다른 정렬 순서(또는 미리 집계)의 사본을 숨겨 두고 옵티마이저가 골라 씀 |

## 2. 구조

**그림 5-1. 논리 구조: INSERT 블록·MV 트리거·대상 테이블**

```mermaid
flowchart LR
    I["INSERT 블록"] --> S[("원본 테이블<br/>MergeTree")]
    I -->|같은 블록을 SELECT| MV{{"Materialized View<br/>트리거"}}
    MV --> T[("대상 테이블<br/>AggregatingMergeTree")]
    S -. 백그라운드 merge .-> S
    T -. merge 때 상태 합치기 .-> T
    Q["조회 쿼리<br/>countMerge, uniqMerge"] --> T
    R["Refreshable MV<br/>REFRESH EVERY"] -->|주기마다 전체 SELECT| S
    R --> RT[("스냅샷 테이블")]
```

**그림 5-2. 물리 구조: 원본과 대상 테이블이 각자 part를 쓰는 모습**

```mermaid
flowchart TB
    INS["INSERT 블록 (클라이언트)"] --> W1
    subgraph SRV["clickhouse-server"]
        W1["원본 테이블에 쓰기"]
        MVQ["MV의 SELECT 실행<br/>방금 들어온 블록만"]
        W2["대상 테이블에 쓰기"]
        W1 --> MVQ --> W2
        RF["Refreshable MV 스케줄러<br/>REFRESH EVERY"]
    end
    W1 --> SP[("원본 디렉터리<br/>새 part")]
    W2 --> TP[("대상 디렉터리<br/>집계 상태 part")]
    RF --> SNAP[("스냅샷 테이블<br/>통째로 교체")]
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class INS ext
    class W1,MVQ,W2,RF proc
    class SP,TP,SNAP store
```

| 엔진 | merge할 때 정렬 키가 같은 행을 | 주 용도 |
| --- | --- | --- |
| MergeTree | 그대로 둠 (합치지 않음) | 기본. 이벤트·로그 원본 |
| ReplacingMergeTree(ver, is_deleted) | `ver`가 가장 큰 1행만 남김 | 최신 상태 테이블(사용자 정보, CDC 결과) |
| SummingMergeTree | 숫자 열을 더해 1행으로 | 단순 합계 카운터 |
| AggregatingMergeTree | `AggregateFunction` 상태를 합쳐 1행으로 | uniq·quantile 같은 복잡한 집계를 미리 계산 |
| CollapsingMergeTree(sign) | `sign=1`과 `sign=-1` 짝을 지워 없앰 | 이전 행을 취소하고 새 행을 넣는 방식의 변경 기록 |

모든 엔진의 공통점: **합치기는 merge 때만, 같은 파티션 안에서만** 일어납니다. merge가 언제 끝날지는 정해져 있지 않습니다.

## 3. 동작 흐름: INSERT 하나가 집계 테이블에 반영되기까지

**그림 5-3. 동작 흐름: INSERT 하나가 집계 테이블에 반영되기까지**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant S as 원본 events
    participant MV as daily_mv
    participant T as daily_agg
    participant M as 백그라운드 merge
    C->>S: INSERT 블록 (1월 데이터)
    Note over MV: 아직 MV 없음 → 집계 테이블은 비어 있음
    C->>MV: CREATE MATERIALIZED VIEW ... TO daily_agg
    C->>S: INSERT 블록 (2월 데이터)
    S->>MV: 방금 들어온 블록 전달
    MV->>T: GROUP BY 결과(상태값)를 새 part로 INSERT
    S-->>C: INSERT 완료 응답 (MV까지 끝난 뒤)
    M->>T: 같은 (날짜, 국가) 행의 상태를 합침
    C->>T: SELECT countMerge(...) GROUP BY ...
    Note over C,T: merge 전이라도 쿼리의 GROUP BY + -Merge가 정답을 보장
    C->>S: DELETE FROM events WHERE ...
    Note over MV,T: DELETE는 INSERT가 아니므로 MV가 실행되지 않음
```

- **MV는 원본 테이블을 읽지 않습니다.** 방금 INSERT된 블록만 봅니다. 그래서 MV 생성 전 데이터, 원본의 UPDATE·DELETE, 원본의 merge 결과는 집계에 반영되지 않습니다.
- **대상 테이블 merge는 정답과 무관하게 공간만 줄여 줍니다.** 정답은 항상 쿼리에서 `GROUP BY` + `-Merge`(또는 `FINAL`)로 만듭니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 최신 행만 남기는 테이블 | `ENGINE = ReplacingMergeTree(ver, is_deleted) ORDER BY id` |
| 읽을 때 merge 규칙 적용 | `SELECT ... FROM t FINAL` |
| merge 없이 최신값 계산 | `argMax(col, ver) ... GROUP BY id` |
| 강제 merge (실습용) | `OPTIMIZE TABLE t FINAL` |
| 집계 상태 열 | `AggregateFunction(uniq, UInt32)`, 단순 합은 `SimpleAggregateFunction(sum, T)` |
| 상태 만들기 / 합치기 | `uniqState(x)` / `uniqMerge(state)` |
| 증분 MV | `CREATE MATERIALIZED VIEW mv TO target AS SELECT ... FROM src GROUP BY ...` |
| backfill | `INSERT INTO target SELECT ...State(...) FROM src WHERE <MV 이전 범위> GROUP BY ...` |
| 주기 재계산 MV | `CREATE MATERIALIZED VIEW v REFRESH EVERY 1 MINUTE ENGINE = MergeTree ORDER BY k AS SELECT ...` |
| 즉시 재계산 / 완료 대기 | `SYSTEM REFRESH VIEW db.v`, `SYSTEM WAIT VIEW db.v` |
| 다른 정렬 사본 | `ALTER TABLE t ADD PROJECTION p (SELECT * ORDER BY col)` → `MATERIALIZE PROJECTION p` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 키의 여러 버전 → 병합 전후 보이는 행과 집계

1. **Skydive에 요청** “이 실습에서 ‘같은 키의 여러 버전’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. ReplacingMergeTree에 버전이 다른 행 넣기’입니다.
3. **결과 확인** **병합 전후 보이는 행과 집계**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** ReplacingMergeTree 테이블에서 SELECT count()가 실제 사용자 수보다 큰 이유는? 정확한 수를 얻는 방법 두 가지는?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 시작합니다. 서버는 [00 강의](00-overview-first-query.md)의 Compose로 떠 있어야 합니다. 이 강의는 `l05` 데이터베이스만 만들고 `lab.events`는 읽기만 합니다. 아래 예상 출력은 실측값입니다(실측: ClickHouse 26.8.56.12, 4 vCPU). `ms`·`memory`는 매번 조금씩 다릅니다.

```bash
source databases/clickhouse/labs/env.sh
chq "CREATE DATABASE IF NOT EXISTS l05"
```

### LAB 5-1. ReplacingMergeTree에 버전이 다른 행 넣기

```bash
chq "CREATE TABLE l05.users
     (user_id UInt32, name String, plan LowCardinality(String),
      ver UInt32, is_deleted UInt8 DEFAULT 0)
     ENGINE = ReplacingMergeTree(ver, is_deleted)
     ORDER BY user_id"
chq "INSERT INTO l05.users (user_id, name, plan, ver) VALUES (1,'kim','free',1),(2,'lee','free',1),(3,'park','free',1)"
chq "INSERT INTO l05.users (user_id, name, plan, ver) VALUES (1,'kim','pro',2),(2,'lee','team',3)"
chq "INSERT INTO l05.users (user_id, name, plan, ver) VALUES (2,'lee','pro',2)"
chq "INSERT INTO l05.users (user_id, name, plan, ver, is_deleted) VALUES (3,'park','free',2,1)"
chq "SELECT count() AS active_parts FROM system.parts WHERE database='l05' AND table='users' AND active"
chq "SELECT user_id, plan, ver, is_deleted FROM l05.users ORDER BY user_id, ver"
```

예상 출력:

<!-- lab: expect -->
```text
4
1	free	1	0
1	pro	2	0
2	free	1	0
2	pro	2	0
2	team	3	0
3	free	1	0
3	free	2	1
```

INSERT 4번 = part 4개. 아직 merge 전이라 **옛 버전이 모두 보입니다.** user 2는 `ver=3`(team)이 `ver=2`(pro)보다 먼저 들어왔습니다. 도착 순서가 아니라 `ver` 값이 최신을 결정합니다.

### LAB 5-2. 지금 정확한 최신값 만들기: FINAL과 argMax

```bash
chq "SELECT user_id, plan, ver FROM l05.users FINAL ORDER BY user_id"
chq "SELECT user_id, argMax(plan, ver) AS last_plan, max(ver) AS last_ver
     FROM l05.users
     GROUP BY user_id
     HAVING argMax(is_deleted, ver) = 0
     ORDER BY user_id"
chq "OPTIMIZE TABLE l05.users FINAL"
chq "SELECT user_id, plan, ver, is_deleted FROM l05.users ORDER BY user_id"
chq "SELECT count() AS active_parts FROM system.parts WHERE database='l05' AND table='users' AND active"
```

예상 출력:

<!-- lab: expect -->
```text
1	pro	2
2	team	3
1	pro	2
2	team	3
1	pro	2	0
2	team	3	0
3	free	2	1
1
```

- `FINAL`과 `argMax` 모두 같은 정답(1=pro, 2=team, 3은 삭제)을 냅니다.
- `OPTIMIZE ... FINAL`로 강제 merge하면 part가 1개로 줄고 옛 버전이 사라집니다. 하지만 **`is_deleted=1` 행 자체는 남습니다.** 이 행을 물리적으로 지우는 `OPTIMIZE ... FINAL CLEANUP`은 26.8에서 `allow_experimental_replacing_merge_with_cleanup` 설정을 켜야 합니다. 그래서 일반 SELECT에도 `FINAL`(또는 `WHERE is_deleted = 0`)이 계속 필요합니다.

### LAB 5-3. AggregatingMergeTree + Materialized View

1월 데이터를 먼저 넣고, 그다음 MV를 만들고, 2월 데이터를 넣습니다.

```bash
chq "CREATE TABLE l05.events AS lab.events
     ENGINE = MergeTree PARTITION BY toYYYYMM(event_time)
     ORDER BY (event_type, event_date, user_id, event_time)"
chq "INSERT INTO l05.events SELECT * FROM lab.events WHERE event_date < '2026-02-01'"

chq "CREATE TABLE l05.daily_agg
     (event_date Date, country LowCardinality(String),
      events  AggregateFunction(count),
      users   AggregateFunction(uniq, UInt32),
      revenue SimpleAggregateFunction(sum, Decimal(38, 2)))
     ENGINE = AggregatingMergeTree ORDER BY (event_date, country)"
chq "CREATE MATERIALIZED VIEW l05.daily_mv TO l05.daily_agg AS
     SELECT event_date, country,
            countState() AS events, uniqState(user_id) AS users,
            sum(toDecimal128(revenue, 2)) AS revenue
     FROM l05.events GROUP BY event_date, country"
chq "SELECT count() AS rows_in_agg FROM l05.daily_agg"

chq "INSERT INTO l05.events SELECT * FROM lab.events WHERE event_date >= '2026-02-01' AND event_date < '2026-03-01'"
# 집계 테이블에서 월별 결과
chq "SELECT toStartOfMonth(event_date) AS m, countMerge(events) AS ev, uniqMerge(users) AS u, sum(revenue) AS rev
     FROM l05.daily_agg GROUP BY m ORDER BY m"
# 원본에서 직접 계산한 정답
chq "SELECT toStartOfMonth(event_date) AS m, count() AS ev, uniq(user_id) AS u, sum(revenue) AS rev
     FROM l05.events GROUP BY m ORDER BY m"
```

예상 출력:

<!-- lab: expect -->
```text
0
2026-02-01	77835	14350	309684.54
2026-01-01	86545	15796	344949.82
2026-02-01	77835	14350	309684.54
```

MV를 만든 직후 집계 테이블은 **0행**입니다. 2월은 원본과 정확히 같지만 **1월은 통째로 빠졌습니다.** MV는 생성 이후의 INSERT만 봅니다.

> 일별 행의 `uniq` 상태를 월로 합쳐도 사용자가 중복으로 세어지지 않습니다. 숫자가 아니라 "본 사용자 집합의 요약"을 합치기 때문입니다. 일별 고유 사용자 수를 그냥 더하면 이 값이 나오지 않습니다.

### LAB 5-4. backfill과 원본 DELETE

```bash
# MV 이전 범위만 직접 넣기 (2월을 다시 넣으면 2배가 됨)
chq "INSERT INTO l05.daily_agg
     SELECT event_date, country, countState(), uniqState(user_id), sum(toDecimal128(revenue, 2))
     FROM l05.events WHERE event_date < '2026-02-01'
     GROUP BY event_date, country"
chq "SELECT toStartOfMonth(event_date) AS m, countMerge(events) AS ev, uniqMerge(users) AS u, sum(revenue) AS rev
     FROM l05.daily_agg GROUP BY m ORDER BY m"

# 원본에서 KR 삭제
chq "DELETE FROM l05.events WHERE country = 'KR'"
chq "SELECT count() AS kr_in_source FROM l05.events WHERE country = 'KR'"
chq "SELECT countMerge(events) AS kr_in_agg FROM l05.daily_agg WHERE country = 'KR'"
```

예상 출력:

<!-- lab: expect -->
```text
2026-01-01	86545	15796	344949.82
2026-02-01	77835	14350	309684.54
0
32800
```

backfill 후 1월이 원본과 일치합니다. 원본의 KR은 0행이 됐지만 **집계에는 32,800건이 그대로 남습니다.** 원본 삭제·수정을 집계에 반영하려면 해당 범위(예: 해당 날짜 파티션)를 집계 테이블에서 지우고 다시 backfill하거나, 아래 Refreshable MV를 씁니다.

### LAB 5-5. Refreshable MV: 주기마다 전체를 다시 계산

```bash
chq "CREATE MATERIALIZED VIEW l05.country_snapshot
     REFRESH EVERY 1 MINUTE
     ENGINE = MergeTree ORDER BY country AS
     SELECT country, count() AS events FROM l05.events GROUP BY country"
chq "SYSTEM WAIT VIEW l05.country_snapshot"
chq "SELECT * FROM l05.country_snapshot ORDER BY country"

chq "INSERT INTO l05.events SELECT * FROM lab.events WHERE event_date = '2026-03-01' AND country = 'KR'"
chq "SELECT count() AS kr_rows FROM l05.country_snapshot WHERE country = 'KR'"   # 아직 반영 전
chq "SYSTEM REFRESH VIEW l05.country_snapshot"
chq "SYSTEM WAIT VIEW l05.country_snapshot"
chq "SELECT * FROM l05.country_snapshot ORDER BY country"
chq "SELECT view, status, last_success_time, next_refresh_time FROM system.view_refreshes WHERE database = 'l05'"
```

예상 출력:

<!-- lab: expect -->
```text
DE	33090
JP	32920
SG	32860
US	32710
0
DE	33090
JP	32920
KR	525
SG	32860
US	32710
country_snapshot	Scheduled	2026-12-06 08:36:51	2026-12-06 08:37:00
```

- 생성 즉시 한 번 계산됩니다. 삭제된 KR은 없고, 원본 상태 그대로입니다(증분 MV와 다른 점).
- 새 INSERT는 **다음 refresh까지 보이지 않습니다.** `next_refresh_time`이 정각 분(`02:51:00`)인 것처럼 `EVERY`는 시계 단위에 맞춰 실행됩니다.
- 매번 원본 전체를 읽으므로 원본이 크면 비쌉니다. 작은 결과를 주기적으로 갱신할 때 씁니다.

### LAB 5-6. Projection: 다른 정렬 순서의 숨은 사본

`l05.events`의 정렬 키는 `(event_type, event_date, user_id, ...)`라서 `user_id`만으로 찾으면 거의 다 읽습니다.

```bash
Q="SELECT count() FROM l05.events WHERE user_id = 4241"
ID=$(newid); chq "$Q" query_id=$ID; qlog $ID

chq "ALTER TABLE l05.events ADD PROJECTION by_user (SELECT * ORDER BY user_id)"
chq "ALTER TABLE l05.events MATERIALIZE PROJECTION by_user" mutations_sync=1

ID=$(newid); chq "$Q" query_id=$ID; qlog $ID
chq "SELECT projections FROM system.query_log WHERE query_id = '$ID' AND type = 'QueryFinish'"

# projection이 있는 테이블에 DELETE를 하면
chq "DELETE FROM l05.events WHERE user_id = 4241"
```

예상 출력:

<!-- lab: expect -->
```text
10
{"read_rows":164905,"read_bytes":"804.69 KiB","result_rows":1,"ms":3,"memory":"5.19 MiB"}
10
{"read_rows":16909,"read_bytes":"66.05 KiB","result_rows":1,"ms":3,"memory":"5.21 MiB"}
['l05.events.by_user']
Code: 344. DB::Exception: DELETE query is not allowed for table l05.events because as it has projections and setting lightweight_mutation_projection_mode is set to THROW. User should change lightweight_mutation_projection_mode OR drop all the projections manually before running the query. (SUPPORT_IS_DISABLED) (version 26.8.56.12 (official build))
```

- 같은 답(10건)인데 읽은 행이 약 1/10로 줄었습니다. `query_log.projections`에 사용된 projection 이름이 남습니다.
- 대가: 디스크를 더 쓰고(이 실습에서는 `SELECT *` 사본이라 원본의 약 40%), **lightweight DELETE가 기본값에서 거부됩니다.**

### 정리

```bash
chq "DROP DATABASE IF EXISTS l05"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| Replacing·Summing·Aggregating의 합치기는 merge 때만 | merge 전에는 중복·부분 집계가 그대로 보임 | 정답이 필요한 쿼리는 `FINAL`, `argMax`, `GROUP BY` + `-Merge` |
| 합치기는 같은 파티션 안에서만 | 파티션 키가 다른 같은 정렬 키 행은 영원히 따로 남음 | 파티션 키를 바뀌지 않는 값(생성일 등)으로 |
| `OPTIMIZE ... FINAL`은 무거움 | 파티션 전체를 다시 씀. 운영에서 자주 돌리면 디스크 I/O 폭증 | 실습·점검용으로만. 정답은 쿼리에서 |
| `is_deleted=1` 행은 merge 후에도 남음 | 디스크에 삭제 표시 행이 쌓임 | `CLEANUP`은 26.8에서 실험 설정 필요. 파티션 단위 교체나 TTL 고려 |
| 증분 MV는 INSERT 블록만 봄 | 생성 전 데이터, 원본 UPDATE·DELETE, 원본 merge는 반영 안 됨 | 생성 후 경계 이전 범위만 backfill, 수정이 잦으면 Refreshable MV |
| MV가 실패하면 INSERT도 실패 | MV 대상 테이블 오류가 원본 INSERT를 막음. 일부 MV만 적용된 상태가 될 수 있음 | MV 쿼리를 단순하게, 대상 테이블 스키마 변경 시 MV도 함께 |
| backfill 범위 겹침 | MV가 이미 넣은 범위를 다시 넣으면 2배 | MV 생성 시각 이후 데이터와 겹치지 않는 조건(날짜·파티션)을 명시 |
| Refreshable MV는 매번 전체 재계산 | 원본이 크면 refresh마다 큰 읽기 | 결과가 작은 리포트·스냅샷에만. 새 데이터는 다음 주기까지 안 보임 |
| Projection이 있으면 lightweight DELETE 거부 | `lightweight_mutation_projection_mode = THROW`(기본) | 설정을 `drop` 또는 `rebuild`로 바꾸거나 projection 제거 후 DELETE |
| Projection은 디스크와 INSERT 비용 증가 | 모든 INSERT가 사본도 씀 | 자주 쓰는 다른 조회 패턴 1~2개에만 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| Replacing 테이블에 같은 키가 여러 번 나옴 | 정상(merge 전). `system.parts`의 active part 수, 쿼리에 `FINAL`이 있는지 |
| `FINAL` 결과가 예상과 다른 행을 고름 | `ver` 값이 같은 행끼리는 마지막에 들어간 행이 이김. 버전 열이 단조 증가하는지 |
| 집계 테이블 숫자가 원본보다 작음 | MV 생성 시각 이전 데이터를 backfill했는지 |
| 집계 테이블 숫자가 원본보다 큼 | backfill 범위가 MV 이후와 겹쳤는지, 원본에서 DELETE했는지 |
| MV에 데이터가 안 들어감 | `system.tables`에서 MV의 `TO` 대상 확인, MV의 `FROM`이 실제 INSERT 대상 테이블인지 |
| Refreshable MV가 갱신 안 됨 | `system.view_refreshes`의 `status`, `exception`, `next_refresh_time` |
| projection을 안 씀 | `system.query_log.projections`가 비었는지, 기존 part에 `MATERIALIZE PROJECTION`을 했는지 |

## 8. 더 보기

- [ReplacingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/replacingmergetree)
- [AggregatingMergeTree](https://clickhouse.com/docs/engines/table-engines/mergetree-family/aggregatingmergetree)
- [Incremental Materialized View](https://clickhouse.com/docs/materialized-view/incremental-materialized-view)
- [Refreshable Materialized View](https://clickhouse.com/docs/materialized-view/refreshable-materialized-view)
- [Projection 문법](https://clickhouse.com/docs/sql-reference/statements/alter/projection)
- 원리를 더 깊이: [심화 06 집계 상태·MV·backfill·TTL](../advanced/06-materialization-and-lifecycle.md), [심화 05 적재·Replacing 정확성](../advanced/05-ingestion-and-correctness.md)

## 확인 문제

1. ReplacingMergeTree 테이블에서 `SELECT count()`가 실제 사용자 수보다 큰 이유는? 정확한 수를 얻는 방법 두 가지는?
2. 어제 만든 증분 MV의 집계가 원본보다 작습니다. 가장 먼저 의심할 원인과 해결 방법은?
3. 원본에서 잘못 들어간 하루치 데이터를 지웠습니다. 증분 MV 집계 테이블은 자동으로 고쳐질까요?

<details><summary>답 보기</summary>

1. merge 전에는 옛 버전 행이 남아 있기 때문입니다. `SELECT count() FROM t FINAL`, 또는 `SELECT uniqExact(user_id)`/`argMax` + `GROUP BY`로 키마다 최신 행만 세면 됩니다.
2. MV 생성 이전 데이터가 없는 것입니다. MV는 생성 후 INSERT만 봅니다. MV 생성 시점 이전 범위만 골라 `INSERT INTO 대상 SELECT ...State(...) ... GROUP BY ...`로 backfill합니다.
3. 아닙니다. DELETE는 INSERT가 아니라서 MV가 실행되지 않습니다. 집계 테이블에서 그 날짜 범위를 지우고 원본에서 다시 backfill해야 합니다.

</details>

---

[← 04 INSERT·merge·mutation](04-insert-merge-mutation.md) · [학습 순서](../learning-path.md) · [다음: 06 JOIN·집계 →](06-joins-and-aggregation.md)
