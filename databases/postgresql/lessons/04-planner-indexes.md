# 04. 플래너와 인덱스 딥다이브 — 왜 이 계획을 골랐나

[← 03 잠금과 교착](03-locks.md) · [학습 순서](../learning-path.md) · [다음: 05 VACUUM과 HOT →](05-vacuum-hot.md)

[용어 사전](../glossary.md) · [공식 문서: EXPLAIN 사용법](https://www.postgresql.org/docs/18/using-explain.html) · [플래너 통계](https://www.postgresql.org/docs/18/planner-stats.html) · [인덱스 종류](https://www.postgresql.org/docs/18/indexes-types.html) · [확장 통계](https://www.postgresql.org/docs/18/planner-stats.html#PLANNER-STATS-EXTENDED)

인덱스를 만들었는데도 PostgreSQL이 표 전체를 읽습니다. 조건에 맞는 행이 많으면 그 편이 더 빠를 수 있습니다. 실행 방법을 정하는 **플래너**가 예상한 행 수와 실제 행 수를 비교해 선택의 이유를 확인합니다.

이 강의를 마치면:

- `EXPLAIN ANALYZE`에서 추정(rows=)과 실제(actual rows=)를 비교해 문제 지점을 찾습니다.
- 같은 인덱스가 조건 범위에 따라 쓰이기도, 안 쓰이기도 하는 것을 봅니다.
- 커버링 인덱스로 Index Only Scan을 만들고, 상관된 열의 추정 오차를 확장 통계로 고칩니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Seq Scan | 책 처음부터 끝까지 넘기기 | 테이블 모든 페이지를 순서대로 읽음 |
| Index Scan | 책 뒤 찾아보기를 보고 해당 쪽으로 바로 가기 | 인덱스에서 찾은 순서대로 테이블 행을 하나씩 읽음 |
| Bitmap Heap Scan | 찾아보기로 쪽 번호를 모아 정렬 후 한 번에 | 인덱스로 읽을 페이지 목록을 먼저 만들고 페이지 순서대로 표를 읽는 방법 |
| Index Only Scan | 찾아보기만 보고 답하기 | 필요한 열이 모두 인덱스에 있고, 페이지가 "모두 보임"이면 테이블을 안 읽음 |
| selectivity | 걸러지는 비율 | 조건을 만족하는 행 비율. 플래너 추정의 핵심 |
| cost | 예상 작업량 점수 | 페이지 읽기·CPU 처리를 점수로 환산. 시간(ms)이 아님 |
| `pg_stats` | 통계 요약표 | ANALYZE가 표본으로 만든 열별 분포(자주 나오는 값, 히스토그램, 고유값 수) |
| B-tree | 가나다순 찾아보기 | 기본 인덱스. `=`, `<`, `BETWEEN`, `ORDER BY`, 접두 `LIKE 'abc%'` |
| skip scan | 앞 열 값마다 건너뛰며 찾기 | PG18 신기능. 복합 인덱스의 첫 열 조건이 없어도 사용 가능 |

## 2. 구조

**그림 4-1. 논리 구조: 통계·비용 설정에서 후보 계획까지**

```mermaid
flowchart LR
    SQL["SQL"] --> P["parser"]
    P --> PL["planner"]
    ST[("pg_statistic<br/>(pg_stats 뷰)<br/>MCV, 히스토그램,<br/>n_distinct")] --> PL
    CL[("pg_class<br/>reltuples, relpages")] --> PL
    CFG["비용 설정<br/>seq_page_cost=1<br/>random_page_cost=4<br/>cpu_tuple_cost=0.01"] --> PL
    PL --> C1["후보 1: Seq Scan<br/>cost 2210"]
    PL --> C2["후보 2: Bitmap Scan<br/>cost 41"]
    PL --> C3["후보 3: Index Scan<br/>cost 44"]
    C2 -->|"가장 쌈"| EX["executor"]
    AN["ANALYZE /<br/>autovacuum"] -->|"표본 3만 행으로 갱신"| ST
```

**그림 4-2. 물리 구조: Index Scan이 읽는 페이지 경로**

```mermaid
flowchart TB
    EX["executor (backend)"] --> SB[("shared buffers<br/>8KB 페이지 캐시")]
    subgraph IDX["orders_user_idx 파일 (B-tree)"]
        R["root 페이지"] --> IN["internal 페이지"] --> LF["leaf 페이지<br/>user_id → ctid"]
    end
    subgraph HEAP["dd.orders heap 파일"]
        H1["heap 페이지"]
    end
    SB -- "캐시에 없으면 읽기" --> R
    LF -- "ctid로 이동" --> H1
    VM[("_vm 파일<br/>all-visible이면 heap 생략<br/>= Index Only Scan")] -.-> LF
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class EX proc
    class SB,VM store
```

| 인덱스 종류 | 잘하는 것 | 예 |
| --- | --- | --- |
| B-tree | 같음·범위·정렬 | `WHERE user_id = 42`, `ORDER BY ordered_at` |
| Hash | 같음만 | 긴 문자열 같음 비교 |
| GIN | 하나의 값 안에 여러 요소 | `jsonb @>`, 배열 `@>`, 전문 검색 |
| GiST / SP-GiST | 기하·범위·근접 | 위치 검색, `tstzrange &&` |
| BRIN | 아주 큰 테이블의 자연 정렬 열 | 시간순으로 쌓이는 로그의 `created_at` (인덱스가 매우 작음) |

## 3. 동작 흐름: 플래너가 계획을 고르는 순서

**그림 4-3. 동작 흐름: 플래너가 계획을 고르는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant B as backend
    participant ST as 통계
    participant PL as planner
    participant EX as executor
    B->>PL: WHERE ordered_at < '2026-05-01'
    PL->>ST: ordered_at 히스토그램 조회
    ST-->>PL: 약 66% 해당 → 약 66,000행 추정
    PL->>PL: Seq Scan 비용 = 959페이지×1 + 10만행×0.01 ...
    PL->>PL: Index/Bitmap 비용 = 무작위 페이지×4 + ... (행이 많으면 더 비쌈)
    PL-->>EX: Seq Scan 선택
    EX-->>B: 결과 + (ANALYZE면) 실제 행 수
```

추정이 틀리면 4~5단계의 비용 비교 자체가 틀려집니다. 그래서 계획 튜닝은 **"어느 노드에서 추정과 실제가 10배 이상 차이 나나"** 를 찾는 것에서 시작합니다.

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 계획만 보기 | `EXPLAIN SELECT ...` |
| 실제 실행 + 측정 | `EXPLAIN (ANALYZE, BUFFERS) SELECT ...` (UPDATE·DELETE는 실제로 바뀜 → `BEGIN; ... ROLLBACK;`) |
| 통계 갱신 | `ANALYZE t;` |
| 통계 보기 | `SELECT attname, n_distinct, most_common_vals FROM pg_stats WHERE tablename = 't';` |
| 인덱스 만들기 | `CREATE INDEX CONCURRENTLY ON t (a, b) INCLUDE (c) WHERE active;` |
| 상관 열 통계 | `CREATE STATISTICS s (dependencies, ndistinct, mcv) ON a, b FROM t;` |
| 인덱스 사용 여부 | `SELECT indexrelname, idx_scan FROM pg_stat_user_indexes;` |
| 실험용 끄기 | `SET enable_seqscan = off;` (비교 실험용. 운영 해결책 아님) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　검색 조건과 인덱스 → 선택한 스캔 방식과 실제 처리 행 수

1. **Skydive에 요청** “이 실습에서 ‘검색 조건과 인덱스’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. 인덱스 전과 후’입니다.
3. **결과 확인** **선택한 스캔 방식과 실제 처리 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 인덱스가 있는데도 Seq Scan이 나왔습니다. 이것만으로 잘못된 계획이라고 할 수 있나요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

원본 `commerce.orders`는 그대로 두고 사본 `dd.orders`에서 실험합니다.

```bash
source databases/postgresql/labs/env.sh   # 저장소 루트에서
lab_up                                   # 기동 + Healthy 대기 + 실험 스키마 dd
pg -q -c "DROP TABLE IF EXISTS dd.orders" \
      -c "CREATE TABLE dd.orders AS SELECT * FROM commerce.orders" \
      -c "VACUUM ANALYZE dd.orders"
```

### LAB 4-1. 인덱스 전과 후

```bash
pg -c "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF) SELECT * FROM dd.orders WHERE user_id = 42;"
pg -q -c "CREATE INDEX orders_user_idx ON dd.orders (user_id)"
pg -c "EXPLAIN (ANALYZE, BUFFERS, TIMING OFF) SELECT * FROM dd.orders WHERE user_id = 42;"
```

예상 출력(요약):

<!-- lab: expect -->
```text
                                      QUERY PLAN
---------------------------------------------------------------------------------------
 Seq Scan on orders  (cost=0.00..2242.00 rows=10 width=40) (actual rows=10.00 loops=1)
   Filter: (user_id = 42)
   Rows Removed by Filter: 99990
   Buffers: shared hit=992
 Planning:
   Buffers: shared hit=41
 Planning Time: 0.211 ms
 Execution Time: 4.022 ms
(8 rows)

                                                QUERY PLAN
-----------------------------------------------------------------------------------------------------------
 Bitmap Heap Scan on orders  (cost=4.37..41.48 rows=10 width=40) (actual rows=10.00 loops=1)
   Recheck Cond: (user_id = 42)
   Heap Blocks: exact=10
   Buffers: shared hit=13 read=2
   I/O Timings: shared read=0.019
   ->  Bitmap Index Scan on orders_user_idx  (cost=0.00..4.37 rows=10 width=0) (actual rows=10.00 loops=1)
         Index Cond: (user_id = 42)
         Index Searches: 1
         Buffers: shared hit=3 read=2
         I/O Timings: shared read=0.019
 Planning:
   Buffers: shared hit=75 read=1
   I/O Timings: shared read=0.027
 Planning Time: 0.432 ms
 Execution Time: 0.181 ms
(15 rows)
```

10행을 찾으려고 960페이지를 읽던 것이 15페이지로 줄었고 시간은 약 50배 빨라졌습니다. 추정 `rows=10`과 실제 `actual rows=10`이 맞으니 플래너가 올바르게 판단한 것입니다.

### LAB 4-2. 같은 인덱스, 다른 선택

```bash
pg -q -c "CREATE INDEX orders_time_idx ON dd.orders (ordered_at)"
pg -c "EXPLAIN (COSTS OFF) SELECT * FROM dd.orders WHERE ordered_at < '2026-01-02';"
pg -c "EXPLAIN (COSTS OFF) SELECT * FROM dd.orders WHERE ordered_at < '2026-05-01';"
pg -c "SELECT count(*) FILTER (WHERE ordered_at < '2026-01-02') AS one_day,
              count(*) FILTER (WHERE ordered_at < '2026-05-01') AS four_months FROM dd.orders;"
```

예상 출력:

<!-- lab: expect -->
```text
                                      QUERY PLAN
---------------------------------------------------------------------------------------
 Bitmap Heap Scan on orders
   Recheck Cond: (ordered_at < '2026-01-02 00:00:00+00'::timestamp with time zone)
   ->  Bitmap Index Scan on orders_time_idx
         Index Cond: (ordered_at < '2026-01-02 00:00:00+00'::timestamp with time zone)
(4 rows)

                                 QUERY PLAN
-----------------------------------------------------------------------------
 Seq Scan on orders
   Filter: (ordered_at < '2026-05-01 00:00:00+00'::timestamp with time zone)
(2 rows)

 one_day | four_months
---------+-------------
     515 |       66383
(1 row)
```

하루치(515행, 0.5%)는 인덱스를 쓰고, 4개월치(66,383행, 66%)는 인덱스가 있어도 Seq Scan을 고릅니다. 행의 3분의 2를 가져올 거라면 페이지를 순서대로 다 읽는 편이 무작위로 오가며 읽는 것보다 쌉니다. **인덱스가 안 쓰인다고 항상 잘못된 것은 아닙니다.**

### LAB 4-3. 커버링 인덱스와 Index Only Scan

```bash
pg -q -c "CREATE INDEX orders_user_cover_idx ON dd.orders (user_id) INCLUDE (total_amount)"
pg -c "EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF, BUFFERS OFF)
       SELECT user_id, sum(total_amount) FROM dd.orders WHERE user_id BETWEEN 1 AND 50 GROUP BY user_id;"
```

예상 출력:

<!-- lab: expect -->
```text
                                                           QUERY PLAN
--------------------------------------------------------------------------------------------------------------------------------
 GroupAggregate  (cost=0.42..77.99 rows=462 width=40) (actual rows=50.00 loops=1)
   Group Key: user_id
   ->  Index Only Scan using orders_user_cover_idx on orders  (cost=0.42..69.86 rows=472 width=14) (actual rows=500.00 loops=1)
         Index Cond: ((user_id >= 1) AND (user_id <= 50))
         Heap Fetches: 0
         Index Searches: 1
(6 rows)
```

`Heap Fetches: 0`은 테이블을 한 번도 읽지 않았다는 뜻입니다. `INCLUDE`로 total_amount를 인덱스에 같이 넣었고, VACUUM이 Visibility Map을 채워 두었기 때문입니다. 테이블을 크게 수정한 직후(VACUUM 전)에는 Heap Fetches가 늘어납니다.

### LAB 4-4. PG18 skip scan

```bash
pg -q -c "CREATE INDEX orders_status_time_idx ON dd.orders (status, ordered_at)" -c "DROP INDEX dd.orders_time_idx"
pg -c "EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF, BUFFERS OFF)
       SELECT count(*) FROM dd.orders WHERE ordered_at >= '2026-03-01' AND ordered_at < '2026-03-02';"
```

예상 출력:

<!-- lab: expect -->
```text
                                                                           QUERY PLAN
----------------------------------------------------------------------------------------------------------------------------------------------------------------
 Aggregate  (cost=92.30..92.31 rows=1 width=8) (actual rows=1.00 loops=1)
   ->  Index Only Scan using orders_status_time_idx on orders  (cost=0.42..90.94 rows=546 width=0) (actual rows=569.00 loops=1)
         Index Cond: ((ordered_at >= '2026-03-01 00:00:00+00'::timestamp with time zone) AND (ordered_at < '2026-03-02 00:00:00+00'::timestamp with time zone))
         Heap Fetches: 0
         Index Searches: 9
(5 rows)
```

조건에 첫 열 `status`가 없는데도 `(status, ordered_at)` 인덱스를 썼습니다. `Index Searches: 9`는 status 값(4종류)마다 건너뛰며 인덱스를 여러 번 탐색했다는 뜻입니다. PG17 이하에서는 인덱스 전체를 훑거나 Seq Scan을 고릅니다. 첫 열의 고유값이 적을 때만 효과가 있습니다.

### LAB 4-5. 상관된 열의 추정 오차와 확장 통계

```bash
pg -q -c "DROP TABLE IF EXISTS dd.corr" \
      -c "CREATE TABLE dd.corr AS SELECT g % 100 AS a, g % 100 AS b FROM generate_series(1, 100000) g" \
      -c "ANALYZE dd.corr"
pg -c "EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF, BUFFERS OFF) SELECT * FROM dd.corr WHERE a = 1 AND b = 1;"
pg -q -c "CREATE STATISTICS corr_ab (dependencies) ON a, b FROM dd.corr" -c "ANALYZE dd.corr"
pg -c "EXPLAIN (ANALYZE, TIMING OFF, SUMMARY OFF, BUFFERS OFF) SELECT * FROM dd.corr WHERE a = 1 AND b = 1;"
```

예상 출력(추정 rows는 ANALYZE 표본에 따라 실행마다 조금씩 다름):

<!-- lab: expect -->
```text
                                      QUERY PLAN
--------------------------------------------------------------------------------------
 Seq Scan on corr  (cost=0.00..1948.00 rows=10 width=8) (actual rows=1000.00 loops=1)
   Filter: ((a = 1) AND (b = 1))
   Rows Removed by Filter: 99000
(3 rows)

                                      QUERY PLAN
---------------------------------------------------------------------------------------
 Seq Scan on corr  (cost=0.00..1948.00 rows=953 width=8) (actual rows=1000.00 loops=1)
   Filter: ((a = 1) AND (b = 1))
   Rows Removed by Filter: 99000
(3 rows)
```

a와 b는 항상 같은 값인데, 플래너는 기본적으로 열을 **서로 독립**으로 보고 1% × 1% = 0.01% → 약 10행으로 추정했습니다(실제 1,000행, 100배 차이). 이 오차가 조인 위에 쌓이면 Nested Loop를 잘못 고르는 원인이 됩니다. `CREATE STATISTICS`로 "a가 정해지면 b도 정해진다"는 의존성을 알려 주자 약 1,000행으로 맞아졌습니다. 실제 서비스에서는 (도시, 우편번호), (국가, 통화) 같은 열 쌍이 이런 경우입니다.

### 정리

```bash
pg -c "DROP TABLE IF EXISTS dd.orders, dd.corr"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 인덱스마다 쓰기 비용 | INSERT/UPDATE마다 모든 인덱스 갱신, WAL 증가 | `pg_stat_user_indexes.idx_scan = 0`인 인덱스 정기 점검 후 제거 |
| 통계는 표본 | 분포가 치우친 큰 테이블에서 추정이 틀림 | `ALTER TABLE t ALTER COLUMN c SET STATISTICS 1000;` 후 ANALYZE |
| 대량 적재 직후 통계 없음 | autovacuum의 ANALYZE 전까지 엉뚱한 계획 | 적재 후 직접 `ANALYZE` |
| 함수를 씌운 열 | `WHERE lower(email) = ...`에 일반 인덱스 안 쓰임 | 표현식 인덱스 `CREATE INDEX ON t (lower(email))` |
| 복합 인덱스 열 순서 | 뒤 열만 쓰는 조건은 효율이 떨어짐(skip scan은 앞 열 고유값이 적을 때만) | 같음 조건 열을 앞에, 범위 조건 열을 뒤에 |
| 힌트 문법 없음 | 특정 계획을 강제할 수 없음 | 통계·인덱스·쿼리 형태를 고침. 필요하면 `pg_hint_plan` 확장 |
| prepared statement의 일반 계획 | 5회 실행 뒤부터 파라미터와 무관한 일반 계획(generic plan)으로 바뀔 수 있어 특정 값에서 느려짐 | `plan_cache_mode = force_custom_plan`으로 비교 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 갑자기 느려진 쿼리 | `EXPLAIN (ANALYZE, BUFFERS)`에서 `rows=` vs `actual rows=` 차이가 큰 노드, `pg_stat_user_tables.last_analyze` |
| 인덱스를 안 씀 | 걸리는 행 비율이 큰지(LAB 4-2), 열에 함수·형 변환이 있는지, 통계가 오래됐는지 |
| Index Only Scan인데 Heap Fetches가 많음 | VACUUM이 오래 안 돌아 Visibility Map이 비어 있음 → `VACUUM t` |
| `Sort Method: external merge  Disk:` | `work_mem` 부족으로 디스크 정렬. 세션 단위로 `SET work_mem = '64MB'` 비교 |
| `Nested Loop`의 loops가 수만 번 | 바깥쪽 행 수 추정이 너무 작았음 → 그 노드의 통계·확장 통계 |

## 확인 문제

1. 인덱스가 있는데도 Seq Scan이 나왔습니다. 이것만으로 잘못된 계획이라고 할 수 있나요?
2. `EXPLAIN ANALYZE DELETE FROM t WHERE ...`를 실행하면 무슨 일이 생기나요?
3. `rows=10`인데 `actual rows=50000`인 노드를 발견했습니다. 무엇부터 확인하나요?

<details><summary>답 보기</summary>

1. 아닙니다. 걸리는 행 비율이 크면 Seq Scan이 더 쌉니다. 추정 행 수가 실제와 맞는지, 실제로 인덱스를 강제했을 때(`SET enable_seqscan = off`) 더 빠른지 비교해 판단합니다.
2. 실제로 삭제됩니다. ANALYZE는 쿼리를 실행합니다. `BEGIN; EXPLAIN ANALYZE ...; ROLLBACK;`으로 감쌉니다.
3. 해당 테이블의 통계가 최신인지(`last_analyze`, 대량 변경 여부), 조건 열들이 서로 상관돼 있는지(확장 통계), 함수·형 변환 때문에 통계를 못 쓰는지 확인합니다.

</details>

---

[← 03 잠금과 교착](03-locks.md) · [학습 순서](../learning-path.md) · [다음: 05 VACUUM과 HOT →](05-vacuum-hot.md)
