# 04. 옵티마이저와 실행 딥다이브 — 추정이 틀리는 곳 찾기

[← 03 잠금과 트랜잭션](03-locking-transactions.md) · [학습 순서](../learning-path.md) · [다음: 05 DDL·백업·복구 →](05-maintenance-recovery.md)

[용어 사전](../glossary.md) · [공식 문서: EXPLAIN](https://dev.mysql.com/doc/refman/8.4/en/explain.html) · [EXPLAIN ANALYZE](https://dev.mysql.com/doc/refman/8.4/en/explain.html#explain-analyze) · [옵티마이저 통계](https://dev.mysql.com/doc/refman/8.4/en/optimizer-statistics.html) · [InnoDB 영구 통계](https://dev.mysql.com/doc/refman/8.4/en/innodb-persistent-stats.html) · [해시 조인](https://dev.mysql.com/doc/refman/8.4/en/hash-joins.html) · [ORDER BY 최적화](https://dev.mysql.com/doc/refman/8.4/en/order-by-optimization.html)

MySQL은 조건에 맞는 행이 몇 개일지 예상해 읽는 방법과 조인 순서를 정합니다. 쿼리가 느리다면 **`EXPLAIN ANALYZE`**에서 예상 행 수와 실제 행 수가 처음으로 크게 벌어지는 단계를 찾아봅니다.

이 강의를 마치면:

- `EXPLAIN FORMAT=TREE`와 `EXPLAIN ANALYZE`의 `rows`(추정)와 `actual ... rows`(실측)를 구분해 읽습니다.
- 편중된 값의 추정이 테이블 절반으로 잘리는 것(9,000행 → 약 4,900행)을 직접 봅니다.
- 인덱스 없는 열의 추정이 히스토그램 하나로 10%에서 1%로 바로잡히는 것을 봅니다.
- 복합 인덱스로 정렬을 없애고, OFFSET과 키셋 페이지네이션이 읽는 행 수를 `Handler_read_*`로 비교합니다.
- 계획에 영향을 주는 부품(쿼리 변환기·범위 최적화기·영구 통계·히스토그램·비용 모델·실행기)을 나누고, 통계와 비용 상수가 저장된 테이블을 직접 읽습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 실행 계획 | 길 찾기 경로 | 어떤 인덱스로 읽고, 어떤 순서로 조인하고, 어떻게 정렬할지 |
| 비용(cost) | 예상 소요 점수 | 페이지 읽기·행 평가를 점수로 합친 값. 밀리초가 아님 |
| 카디널리티 | 예상 인원 | 실행 단계에서 처리하는 행 수. `EXPLAIN`의 `rows`는 읽을 것으로 예상한 행 수입니다. |
| index dive | 찾아보기 몇 장 넘겨 보기 | 조건 범위의 양 끝을 인덱스에서 실제로 찾아 그 사이 행 수를 추정 |
| 영구 통계 | 표본 조사 결과 | `ANALYZE TABLE`이 리프 20페이지(기본)를 표본으로 세어 `mysql.innodb_index_stats`에 저장 |
| 히스토그램 | 값 분포표 | 인덱스 없는 열의 값 분포. `ANALYZE TABLE ... UPDATE HISTOGRAM ON 열`로 만듦 |
| filtered | 통과 비율 | 인덱스로 거른 뒤 나머지 조건을 통과할 비율 추정(%). 근거가 없으면 등호는 10% |
| 이터레이터 | 조립 라인의 기계 | 실행기의 단위(테이블 스캔, 인덱스 조회, 필터, 정렬, 조인). `FORMAT=TREE`의 각 줄 |
| filesort | 따로 줄 세우기 | 인덱스 순서를 쓰지 못해 결과를 메모리(넘치면 임시 파일)에서 정렬. `Sort:` 줄 |
| 커버링 인덱스 | 찾아보기 카드만으로 답 | 필요한 열이 인덱스에 다 있어 행을 안 읽음 |
| 해시 조인 | 명단으로 짝 찾기 | 작은 쪽으로 해시 테이블을 만들고 큰 쪽을 훑으며 짝을 찾음. 조인 열에 인덱스가 없을 때 |
| 키셋 페이지네이션 | 책갈피부터 읽기 | `OFFSET` 대신 `WHERE id > 마지막_id`로 다음 페이지를 찾음 |

## 2. 구조

**물리 구조: 해당 없음** — 옵티마이저는 커넥션 스레드 안에서 도는 서버 계층 코드라 따로 놓이는 프로세스·파일이 없습니다. 통계가 저장되는 위치는 아래 논리 그림과 표에 있고, 실행 위치는 [00강 그림 0-1](00-overview-first-query.md#2-구조)을 봅니다.

**그림 4-1. 논리 구조: 옵티마이저가 쓰는 정보와 만드는 것**

```mermaid
flowchart LR
    SQL["SQL 문"] -->|"구문 트리"| OPT["옵티마이저<br/>후보 경로 비용 비교"]
    DIVE["index dive<br/>범위 양 끝 실제 탐색"] -->|"범위 행 수"| OPT
    STATS[("mysql.innodb_index_stats<br/>n_diff · n_leaf_pages")] -->|"키 값당 행 수"| OPT
    HIST[("information_schema<br/>COLUMN_STATISTICS")] -->|"값 분포"| OPT
    COST[("mysql.server_cost<br/>engine_cost")] -->|"비용 계수"| OPT
    OPT -->|"실행 계획"| TREE["이터레이터 트리<br/>Limit → Sort → Filter → 스캔"]
    TREE -->|"핸들러 API"| ENG["InnoDB"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class OPT ctrl
    class TREE,ENG,DIVE proc
    class STATS,HIST,COST store
    class SQL ext
```

| 추정 근거 | 언제 쓰나 | 틀리는 방식 | 고치는 방법 |
| --- | --- | --- | --- |
| index dive | 인덱스 열의 범위·등호, `IN` 값이 `eq_range_index_dive_limit`(200)개 미만 | 범위가 크면 **테이블 추정 행 수의 절반**으로 잘림 | 계획을 보고 인덱스·쿼리 조정 |
| 영구 통계 `n_diff` | 조인 키 등 값을 미리 모를 때(키 값당 평균 행 수) | 편중 분포에서 평균이 대표성이 없음, 표본 20페이지라 실행마다 조금씩 다름 | `ANALYZE TABLE`, 표본 페이지 수 조정 |
| 히스토그램 | 인덱스 없는 열 조건 | 데이터가 바뀌어도 자동 갱신 안 됨 | 주기적으로 `UPDATE HISTOGRAM` |
| 기본 가정 | 근거가 없을 때 | 등호 10%, 범위 33% 같은 고정 비율 | 히스토그램 또는 인덱스 |

### 2-1. 컴포넌트별 상세

옵티마이저를 "알아서 계획을 짜는 것" 하나로 보면 계획이 틀렸을 때 어디를 고칠지 모릅니다. 계획에 영향을 주는 부품을 여섯으로 나눕니다. 기본값은 이 실습 서버에서 확인한 값입니다.

#### 쿼리 변환기

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 같은 결과를 내는 더 싼 모양으로 쿼리를 바꿉니다 |
| 구조 | 리졸버 단계의 변환 규칙들. 서브쿼리 → 세미조인·안티조인, 파생 테이블 합치기, 상수 전파, 항상 참·거짓인 조건 지우기 |
| 동작 | `IN (SELECT ...)`를 조인으로 바꾸면 조인 순서 탐색의 후보가 늘어납니다. 바뀐 결과는 `EXPLAIN` 뒤 `SHOW WARNINGS`의 다시 쓴 SQL로 봅니다 |
| 저장 형식 | 메모리 전용 |
| 기본값과 제약 | `optimizer_switch`의 `semijoin=on`, `derived_merge=on` 등. 변환이 오히려 느리면 힌트(`NO_SEMIJOIN`)로 끕니다 |
| 관측 | `EXPLAIN ...; SHOW WARNINGS;`, 옵티마이저 트레이스의 `transformations` |

#### 범위 최적화기 (index dive)

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 인덱스 열 조건의 범위마다 "행이 몇 개쯤인가"를 InnoDB에 물어 추정합니다 |
| 구조 | 범위 목록 → InnoDB `records_in_range`(B-트리를 범위 양 끝까지 실제로 내려가 그 사이 페이지 수로 계산) |
| 동작 | 등호·범위 조건은 index dive, `IN` 값이 200개(`eq_range_index_dive_limit`) 이상이면 dive 대신 통계 평균을 씁니다 |
| 저장 형식 | 매번 계산, 저장하지 않음 |
| 기본값과 제약 | 큰 범위는 표 추정 행 수의 **절반**에서 멈춥니다(LAB 4-2, InnoDB `btr0cur.cc`의 상한) |
| 관측 | `EXPLAIN`의 `rows`, 트레이스의 `range_analysis` |

#### 영구 통계

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 표 행 수, 인덱스 키 값의 종류 수(`n_diff`), 리프 페이지 수를 보관해 조인 비용 계산에 줍니다 |
| 구조 | `mysql.innodb_table_stats`(행 수·PK 크기) + `mysql.innodb_index_stats`(인덱스·접두 열마다 `n_diff_pfxNN`, `n_leaf_pages`, `size`) |
| 동작 | `ANALYZE TABLE` 또는 표의 10% 넘게 바뀌면 백그라운드 `dict_stats_thread`가 리프 20페이지를 표본으로 다시 셉니다 |
| 저장 형식 | 평범한 InnoDB 테이블이라 `SELECT`로 바로 읽힙니다(LAB 4-7). 재시작해도 유지됩니다 |
| 기본값과 제약 | `innodb_stats_persistent_sample_pages=20`, `innodb_stats_auto_recalc=ON`. 표본이라 실행마다 조금씩 달라집니다 |
| 관측 | LAB 4-7, `information_schema.STATISTICS.CARDINALITY` |

#### 히스토그램

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 인덱스가 없는 열의 값 분포를 저장해 조건 통과 비율을 추정합니다 |
| 구조 | 값 종류가 버킷 수 이하면 싱글톤(값마다 비율), 넘으면 등높이(구간마다 비율) |
| 동작 | `ANALYZE TABLE ... UPDATE HISTOGRAM`이 표를 읽어 만듭니다. 자동으로 다시 만들지 않습니다 |
| 저장 형식 | 데이터 사전에 JSON으로 저장, `information_schema.COLUMN_STATISTICS`로 읽습니다 |
| 기본값과 제약 | 버킷 최대 1,024, 표본용 메모리 `histogram_generation_max_mem_size` 20MB(넘으면 표본 추출). 인덱스가 있는 열에는 index dive가 우선이라 거의 안 쓰입니다 |
| 관측 | LAB 4-3 |

#### 비용 모델과 조인 순서 탐색

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 후보 계획마다 비용을 더해 가장 싼 것을 고릅니다 |
| 구조 | 비용 상수 표 두 개 + 조인 순서 탐색기(탐욕 탐색, 깊이 `optimizer_search_depth=62`, 가지치기 `optimizer_prune_level=1`) |
| 동작 | 비용 ≈ 읽을 페이지 × 페이지 비용 + 평가할 행 × 행 비용 + 정렬·임시 테이블 비용. 표 N개의 순서 N!을 다 보지 않고 싼 쪽부터 넓혀 갑니다 |
| 저장 형식 | `mysql.server_cost`(행 평가 0.1, 키 비교 0.05, 메모리 임시 테이블 생성 1 등) · `mysql.engine_cost`(디스크 블록 1.0, 메모리 블록 0.25). `cost_value`가 NULL이면 `default_value`를 씁니다(LAB 4-7) |
| 기본값과 제약 | 상수를 바꾸면 모든 쿼리 계획이 바뀝니다. 바꾼 뒤 `FLUSH OPTIMIZER_COSTS`, 새 접속부터 적용 |
| 관측 | `EXPLAIN FORMAT=JSON`의 `cost_info`, `Last_query_cost` |

#### 실행기와 작업 메모리

| 칸 | 내용 |
| --- | --- |
| 하는 일 | 계획을 이터레이터 나무로 실행합니다. 정렬·해시 조인·집계에 쓸 메모리를 접속마다 따로 잡습니다 |
| 구조 | 이터레이터(스캔·인덱스 조회·필터·정렬·해시 조인·집계·Limit). 정렬 버퍼, 조인 버퍼, 내부 임시 테이블(TempTable 엔진) |
| 동작 | 위 이터레이터가 아래에 "다음 행"을 요청하는 끌어오기 방식입니다. 메모리가 모자라면 정렬은 파일 병합, 해시 조인은 조각 파일, 임시 테이블은 디스크로 넘깁니다 |
| 저장 형식 | 넘친 정렬·해시 조인 조각은 임시 파일, 넘친 임시 테이블은 `#innodb_temp/`의 세션 임시 테이블스페이스 |
| 기본값과 제약 | `sort_buffer_size`·`join_buffer_size` 256KiB(접속마다), `tmp_table_size` 16MiB, `temptable_max_ram` 1GiB(서버 전체) |
| 관측 | `EXPLAIN ANALYZE`, `Sort_merge_passes`, `Created_tmp_disk_tables` |

## 3. 동작 흐름

<a id="my07"></a>

**그림 4-2. 동작 흐름: SELECT 하나의 계획과 실행**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant O as 옵티마이저
    participant ST as 통계·히스토그램
    participant X as 실행기
    participant I as InnoDB
    C->>O: SELECT ... WHERE tenant_id=5 ORDER BY created_at LIMIT 5
    O->>I: index dive (tenant_id=5 범위 양 끝)
    I-->>O: 약 100행
    O->>ST: 다른 조건의 통과 비율
    O->>O: 후보 비교: 테이블 스캔 / ix_tenant + 정렬 / 복합 인덱스
    O->>X: 가장 싼 계획 (이터레이터 트리)
    loop 행마다
        X->>I: 다음 행 (Handler_read_next)
        I-->>X: 행
    end
    X-->>C: 결과 5행
    Note over O,X: EXPLAIN은 1~5까지만, EXPLAIN ANALYZE는 끝까지 실제로 실행
```

<a id="my08"></a>

`EXPLAIN ANALYZE`는 **쿼리를 실제로 실행**하고 이터레이터마다 실측 시간·행 수·반복 횟수(loops)를 붙입니다. UPDATE·DELETE에 쓰면 실제로 바뀝니다(트랜잭션 안에서 실행하고 롤백). 추정 `rows`와 실측 `rows × loops`가 처음으로 10배 이상 어긋나는 줄이 보통 원인입니다.

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 계획 보기 | `EXPLAIN FORMAT=TREE SELECT ...;`(이터레이터 트리), `EXPLAIN SELECT ...;`(표 형식) |
| 실행하며 실측 | `EXPLAIN ANALYZE SELECT ...;` |
| 계획을 변수로 | `EXPLAIN FORMAT=JSON INTO @j SELECT ...;` 후 `JSON_EXTRACT(@j, '$.query_block...')` |
| 통계 갱신 | `ANALYZE TABLE t;` |
| 히스토그램 | `ANALYZE TABLE t UPDATE HISTOGRAM ON col WITH 100 BUCKETS;`, 삭제는 `DROP HISTOGRAM ON col` |
| 통계 보기 | `SELECT * FROM mysql.innodb_index_stats WHERE table_name = 't';`, `information_schema.COLUMN_STATISTICS` |
| 실제 읽은 행 | `FLUSH STATUS;` 쿼리 후 `SHOW SESSION STATUS LIKE 'Handler_read%';` |
| 옵티마이저 추적 | `SET optimizer_trace = 'enabled=on';` 쿼리 후 `SELECT * FROM information_schema.OPTIMIZER_TRACE;` |
| 힌트 | `SELECT /*+ INDEX(t ix) */ ...`, `/*+ NO_INDEX(...) */`, `/*+ JOIN_ORDER(a, b) */` |
| 인덱스 영향만 시험 | `ALTER TABLE t ALTER INDEX ix INVISIBLE;`(삭제 없이 계획에서만 숨김) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　조건 선택도와 인덱스 → 추정한 행 수와 실제 읽은 행 수

1. **Skydive에 요청** “이 실습에서 ‘조건 선택도와 인덱스’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. 편중 데이터 만들기’입니다.
3. **결과 확인** **추정한 행 수와 실제 읽은 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** EXPLAIN ANALYZE에서 (cost=33.2 rows=100) (actual time=... rows=100 loops=1)의 두 rows는 각각 무엇인가요?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/mysql/labs/env.sh
lab_up
```

### LAB 4-1. 편중 데이터 만들기

1만 행 중 9,000행이 `tenant_id = 1`, 나머지 1,000행은 2~11에 100행씩입니다. `state`는 1%만 `'open'`입니다.

```sql
SET SESSION cte_max_recursion_depth = 10000;
CREATE TABLE orders (
  id BIGINT PRIMARY KEY,
  tenant_id INT NOT NULL,
  state VARCHAR(8) NOT NULL,
  created_at DATETIME NOT NULL,
  total INT NOT NULL,
  KEY ix_tenant (tenant_id),
  KEY ix_created (created_at)
) ENGINE=InnoDB;
INSERT INTO orders
WITH RECURSIVE s(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM s WHERE n < 10000)
SELECT n, IF(n <= 9000, 1, 2 + (n - 9001) % 10), IF(n % 100 = 0, 'open', 'done'),
       '2026-01-01' + INTERVAL n MINUTE, n % 1000
FROM s;
ANALYZE TABLE orders;
SELECT tenant_id = 1 AS big_tenant, COUNT(*) FROM orders GROUP BY big_tenant ORDER BY big_tenant;
SELECT state, COUNT(*) FROM orders GROUP BY state ORDER BY state;
```

예상 출력:

<!-- lab: expect -->
```text
+----------------+---------+----------+----------+
| Table          | Op      | Msg_type | Msg_text |
+----------------+---------+----------+----------+
| efl_lab.orders | analyze | status   | OK       |
+----------------+---------+----------+----------+
+------------+----------+
| big_tenant | COUNT(*) |
+------------+----------+
|          0 |     1000 |
|          1 |     9000 |
+------------+----------+
+-------+----------+
| state | COUNT(*) |
+-------+----------+
| done  |     9900 |
| open  |      100 |
+-------+----------+
```

### LAB 4-2. 추정 vs 실측: 큰 값은 절반으로 잘린다

```bash
myr -e "EXPLAIN ANALYZE SELECT SUM(total) FROM orders WHERE tenant_id = 5"
myr -e "EXPLAIN ANALYZE SELECT SUM(total) FROM orders WHERE tenant_id = 1"
```

예상 출력:

<!-- lab: expect -->
```text
-> Aggregate: sum(orders.total)  (cost=43.2 rows=1) (actual time=0.18..0.18 rows=1 loops=1)
    -> Index lookup on orders using ix_tenant (tenant_id=5)  (cost=33.2 rows=100) (actual time=0.13..0.167 rows=100 loops=1)

-> Aggregate: sum(orders.total)  (cost=1007 rows=1) (actual time=6.82..6.82 rows=1 loops=1)
    -> Index lookup on orders using ix_tenant (tenant_id=1)  (cost=515 rows=4920) (actual time=0.354..6.3 rows=9000 loops=1)
```

`tenant_id = 5`는 추정 100행, 실측 100행으로 정확합니다. index dive가 범위 양 끝을 실제로 찾아 셌기 때문입니다. `tenant_id = 1`은 실측 9,000행인데 추정은 4,920행으로, 통계상 전체 행 수(9,840행, LAB 4-6의 `Covering index scan` 줄에 보임)의 **정확히 절반**입니다. InnoDB는 정확히 세지 못한 큰 범위의 추정을 테이블의 절반으로 자릅니다([소스: `btr0cur.cc`의 `table_n_rows / 2`](https://github.com/mysql/mysql-server/blob/mysql-8.4.11/storage/innobase/btr/btr0cur.cc#L5257)). 여기서는 계획이 같아 문제가 없지만, 조인에서 이 행이 바깥쪽이 되면 안쪽 반복 횟수 추정이 절반으로 틀립니다. 추정 행 수는 `ANALYZE`의 표본에 따라 실행마다 조금씩 다릅니다.

### LAB 4-3. 인덱스 없는 열: 히스토그램 전후

```bash
myr -e "EXPLAIN FORMAT=JSON INTO @j SELECT COUNT(*) FROM orders WHERE state = 'open';
        SELECT CONCAT('히스토그램 전 filtered: ', JSON_UNQUOTE(JSON_EXTRACT(@j, '$.query_block.table.filtered')), '%')"
myl <<< "ANALYZE TABLE orders UPDATE HISTOGRAM ON state;"
myr -e "EXPLAIN FORMAT=JSON INTO @j SELECT COUNT(*) FROM orders WHERE state = 'open';
        SELECT CONCAT('히스토그램 후 filtered: ', JSON_UNQUOTE(JSON_EXTRACT(@j, '$.query_block.table.filtered')), '%')"
myl <<< "SELECT COLUMN_NAME, JSON_UNQUOTE(HISTOGRAM->'$.\"histogram-type\"') AS type,
                JSON_LENGTH(HISTOGRAM->'$.buckets') AS buckets
         FROM information_schema.COLUMN_STATISTICS WHERE TABLE_NAME = 'orders';"
```

예상 출력:

<!-- lab: expect -->
```text
히스토그램 전 filtered: 10.00%
+----------------+-----------+----------+--------------------------------------------------+
| Table          | Op        | Msg_type | Msg_text                                         |
+----------------+-----------+----------+--------------------------------------------------+
| efl_lab.orders | histogram | status   | Histogram statistics created for column 'state'. |
+----------------+-----------+----------+--------------------------------------------------+
히스토그램 후 filtered: 1.00%
+-------------+-----------+---------+
| COLUMN_NAME | type      | buckets |
+-------------+-----------+---------+
| state       | singleton |       2 |
+-------------+-----------+---------+
```

근거가 없는 등호 조건은 10%로 가정하므로 1,000행으로 추정합니다(실제 100행). 히스토그램을 만들면 값 두 개짜리 `singleton` 히스토그램이 생기고 정확히 1%로 바뀝니다. 조인이 있는 쿼리에서는 이 10배 차이가 조인 순서를 바꿉니다. 히스토그램은 자동으로 갱신되지 않으므로 분포가 바뀌는 열이면 주기적으로 다시 만듭니다.

### LAB 4-4. 복합 인덱스로 정렬 없애기

```bash
myr -e "EXPLAIN FORMAT=TREE SELECT id, created_at FROM orders WHERE tenant_id = 5 ORDER BY created_at LIMIT 5"
myl <<< "ALTER TABLE orders ADD INDEX ix_tenant_created (tenant_id, created_at), ALGORITHM=INPLACE, LOCK=NONE;"
myr -e "EXPLAIN FORMAT=TREE SELECT id, created_at FROM orders WHERE tenant_id = 5 ORDER BY created_at LIMIT 5"
```

예상 출력:

<!-- lab: expect -->
```text
-> Limit: 5 row(s)  (cost=33.2 rows=5)
    -> Sort: orders.created_at, limit input to 5 row(s) per chunk  (cost=33.2 rows=100)
        -> Index lookup on orders using ix_tenant (tenant_id=5)  (cost=33.2 rows=100)

-> Limit: 5 row(s)  (cost=11.1 rows=5)
    -> Covering index lookup on orders using ix_tenant_created (tenant_id=5)  (cost=11.1 rows=100)
```

`ix_tenant`만 있을 때는 100행을 모두 읽고 `Sort`로 정렬한 뒤 5행을 냅니다. `(tenant_id, created_at)` 복합 인덱스는 같은 `tenant_id` 안에서 `created_at` 순서로 저장되어 있으므로 정렬 없이 앞에서 5개만 읽고 멈춥니다. `id`는 보조 인덱스에 PK로 들어 있어 커버링이기도 합니다. 복합 인덱스의 열 순서는 **등호 조건 열 → 정렬·범위 열** 순서가 기본입니다.

### LAB 4-5. OFFSET vs 키셋 페이지네이션

5,001번째부터 10개를 가져오는 두 방법이 실제로 읽는 인덱스 항목 수를 셉니다.

```sql
FLUSH STATUS;
SELECT COUNT(*), MIN(id), MAX(id) FROM (SELECT id FROM orders ORDER BY id LIMIT 10 OFFSET 5000) p;
SHOW SESSION STATUS WHERE Variable_name IN ('Handler_read_first', 'Handler_read_key', 'Handler_read_next');
FLUSH STATUS;
SELECT COUNT(*), MIN(id), MAX(id) FROM (SELECT id FROM orders WHERE id > 5000 ORDER BY id LIMIT 10) p;
SHOW SESSION STATUS WHERE Variable_name IN ('Handler_read_first', 'Handler_read_key', 'Handler_read_next');
```

예상 출력:

<!-- lab: expect -->
```text
+----------+---------+---------+
| COUNT(*) | MIN(id) | MAX(id) |
+----------+---------+---------+
|       10 |    5001 |    5010 |
+----------+---------+---------+
+--------------------+-------+
| Variable_name      | Value |
+--------------------+-------+
| Handler_read_first | 1     |
| Handler_read_key   | 1     |
| Handler_read_next  | 5009  |
+--------------------+-------+
+----------+---------+---------+
| COUNT(*) | MIN(id) | MAX(id) |
+----------+---------+---------+
|       10 |    5001 |    5010 |
+----------+---------+---------+
+--------------------+-------+
| Variable_name      | Value |
+--------------------+-------+
| Handler_read_first | 0     |
| Handler_read_key   | 1     |
| Handler_read_next  | 9     |
+--------------------+-------+
```

OFFSET은 앞의 5,000행을 읽고 버리므로 `Handler_read_next`가 5,009입니다. 페이지가 뒤로 갈수록 선형으로 느려집니다. 키셋은 `id > 5000` 위치로 바로 찾아가(`Handler_read_key` 1) 10개만 읽습니다. 대신 "37페이지로 바로 가기"는 못 하고, 정렬 키가 유일하지 않으면 PK를 함께 써야(`WHERE (created_at, id) > (?, ?)`) 누락·중복이 없습니다.

### LAB 4-6. 인덱스를 못 쓰는 조인은 해시 조인

```bash
myl <<< "CREATE TABLE tenants (tid INT NOT NULL, name VARCHAR(20) NOT NULL) ENGINE=InnoDB; INSERT INTO tenants VALUES (1, 'big'), (5, 'small');"
myr -e "EXPLAIN FORMAT=TREE SELECT t.name, COUNT(*) FROM orders o JOIN tenants t ON o.tenant_id = t.tid GROUP BY t.name"
myr -e "EXPLAIN FORMAT=TREE SELECT t.name, COUNT(*) FROM orders o JOIN tenants t ON o.tenant_id + 0 = t.tid GROUP BY t.name"
myl <<< "SELECT t.name, COUNT(*) FROM orders o JOIN tenants t ON o.tenant_id + 0 = t.tid GROUP BY t.name ORDER BY t.name;"
```

예상 출력:

<!-- lab: expect -->
```text
-> Table scan on <temporary>
    -> Aggregate using temporary table
        -> Nested loop inner join  (cost=181 rows=1789)
            -> Table scan on t  (cost=0.45 rows=2)
            -> Covering index lookup on o using ix_tenant (tenant_id=t.tid)  (cost=45.3 rows=895)

-> Table scan on <temporary>
    -> Aggregate using temporary table
        -> Inner hash join ((o.tenant_id + 0) = t.tid)  (cost=1976 rows=19680)
            -> Covering index scan on o using ix_tenant  (cost=496 rows=9840)
            -> Hash
                -> Table scan on t  (cost=0.45 rows=2)

+-------+----------+
| name  | COUNT(*) |
+-------+----------+
| big   |     9000 |
| small |      100 |
+-------+----------+
```

조인 열이 그대로면 `tenants` 2행을 바깥에 두고 `orders.ix_tenant`를 안쪽에서 찾는 **중첩 루프 조인**입니다. `o.tenant_id + 0`처럼 열을 식으로 감싸면 인덱스를 쓸 수 없어, 작은 `tenants`로 해시 테이블을 만들고 `orders`를 한 번 훑는 **해시 조인**이 됩니다. 결과는 같지만(9,000 / 100) 읽는 양이 다릅니다. 열에 함수·연산을 씌우면 인덱스를 못 쓰는 것은 WHERE에서도 같습니다.

### LAB 4-7. 통계와 비용 상수는 어디에 저장되나

2-1절 카드의 "저장 형식" 칸을 확인합니다. 통계와 비용 상수는 평범한 테이블이라 SELECT로 읽힙니다.

```sql
SELECT n_rows > 9000 AS n_rows_near_10000, clustered_index_size AS pk_pages
FROM mysql.innodb_table_stats WHERE database_name = 'efl_lab' AND table_name = 'orders';
SELECT index_name, stat_name, sample_size, stat_description
FROM mysql.innodb_index_stats WHERE database_name = 'efl_lab' AND table_name = 'orders'
ORDER BY index_name, stat_name;
SELECT cost_name, cost_value, default_value FROM mysql.server_cost ORDER BY cost_name;
SELECT engine_name, cost_name, cost_value, default_value FROM mysql.engine_cost ORDER BY cost_name;
```

예상 출력:

<!-- lab: expect -->
```text
+-------------------+----------+
| n_rows_near_10000 | pk_pages |
+-------------------+----------+
|                 1 |       31 |
+-------------------+----------+
+-------------------+--------------+-------------+-----------------------------------+
| index_name        | stat_name    | sample_size | stat_description                  |
+-------------------+--------------+-------------+-----------------------------------+
| PRIMARY           | n_diff_pfx01 |          20 | id                                |
| PRIMARY           | n_leaf_pages |        NULL | Number of leaf pages in the index |
| PRIMARY           | size         |        NULL | Number of pages in the index      |
| ix_created        | n_diff_pfx01 |          12 | created_at                        |
| ix_created        | n_diff_pfx02 |          12 | created_at,id                     |
| ix_created        | n_leaf_pages |        NULL | Number of leaf pages in the index |
| ix_created        | size         |        NULL | Number of pages in the index      |
| ix_tenant         | n_diff_pfx01 |          12 | tenant_id                         |
| ix_tenant         | n_diff_pfx02 |          12 | tenant_id,id                      |
| ix_tenant         | n_leaf_pages |        NULL | Number of leaf pages in the index |
| ix_tenant         | size         |        NULL | Number of pages in the index      |
| ix_tenant_created | n_diff_pfx01 |          14 | tenant_id                         |
| ix_tenant_created | n_diff_pfx02 |          14 | tenant_id,created_at              |
| ix_tenant_created | n_diff_pfx03 |          14 | tenant_id,created_at,id           |
| ix_tenant_created | n_leaf_pages |        NULL | Number of leaf pages in the index |
| ix_tenant_created | size         |        NULL | Number of pages in the index      |
+-------------------+--------------+-------------+-----------------------------------+
+------------------------------+------------+---------------+
| cost_name                    | cost_value | default_value |
+------------------------------+------------+---------------+
| disk_temptable_create_cost   |       NULL |            20 |
| disk_temptable_row_cost      |       NULL |           0.5 |
| key_compare_cost             |       NULL |          0.05 |
| memory_temptable_create_cost |       NULL |             1 |
| memory_temptable_row_cost    |       NULL |           0.1 |
| row_evaluate_cost            |       NULL |           0.1 |
+------------------------------+------------+---------------+
+-------------+------------------------+------------+---------------+
| engine_name | cost_name              | cost_value | default_value |
+-------------+------------------------+------------+---------------+
| default     | io_block_read_cost     |       NULL |             1 |
| default     | memory_block_read_cost |       NULL |          0.25 |
+-------------+------------------------+------------+---------------+
```

`innodb_index_stats`에는 인덱스마다 접두 열 수만큼 `n_diff_pfxNN`이 있습니다. 보조 인덱스 `ix_tenant`가 `n_diff_pfx02`(`tenant_id,id`)까지 가진 것은 01강에서 본 대로 보조 인덱스 항목 끝에 PK가 붙어 있기 때문입니다. `sample_size`는 표본으로 읽은 리프 페이지 수입니다. 최대 20(`innodb_stats_persistent_sample_pages`)이고, 리프가 그보다 적은 보조 인덱스는 리프 전부(12·14장)를 읽었습니다. LAB 4-4에서 만든 `ix_tenant_created`도 같은 방식으로 PK 열 `id`를 끝에 달고 있습니다. 비용 상수는 전부 `cost_value`가 NULL이라 `default_value`가 쓰입니다. 메모리 블록 읽기(0.25)를 디스크 블록 읽기(1.0)의 1/4로 보는 것이 기본 가정입니다.

### 정리

```bash
myl <<< "DROP TABLE orders, tenants;"
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 비용은 시간이 아님 | 페이지 읽기·행 평가 계수의 합 | 성능 판단은 `EXPLAIN ANALYZE`·실측 지연 시간으로 |
| 큰 범위 추정은 테이블 절반으로 잘림 | InnoDB index dive 상한 | 편중 값은 계획을 직접 확인, 필요하면 힌트 |
| 영구 통계는 표본 20페이지 | `innodb_stats_persistent_sample_pages=20` | 큰 테이블에서 추정이 흔들리면 테이블별 `STATS_SAMPLE_PAGES` 증가 |
| 통계 자동 재계산은 10% 변경 후 백그라운드 | `innodb_stats_auto_recalc=ON` | 대량 적재 직후 `ANALYZE TABLE` |
| 히스토그램은 자동 갱신 안 됨 | 명시적 명령으로만 생성 | 배치 작업에 갱신 포함 |
| `IN` 목록이 200개 이상이면 index dive 대신 통계 | `eq_range_index_dive_limit=200` | 큰 `IN`은 임시 테이블 조인 검토 |
| 열을 식·함수로 감싸면 인덱스 못 씀 | 인덱스는 열 원값 순서 | 식을 반대편으로 옮기거나 함수 인덱스 `KEY ((LOWER(email)))` |
| 인덱스는 쓰기 비용 | INSERT·UPDATE마다 모든 보조 인덱스 갱신 | 안 쓰는 인덱스는 `INVISIBLE`로 영향 확인 후 삭제(`sys.schema_unused_indexes`) |
| `EXPLAIN ANALYZE`는 실제 실행 | 시간이 걸리고 DML이면 데이터가 바뀜 | 운영에서는 짧은 SELECT만, DML은 트랜잭션 안에서 롤백 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 어제까지 빠르던 쿼리가 느림 | 통계 갱신·데이터 분포 변화로 계획 변경 | `EXPLAIN ANALYZE`로 추정 vs 실측, `mysql.innodb_index_stats`의 `last_update` |
| 인덱스가 있는데 안 씀 | 열에 함수·형 변환, 선택도가 낮음, 비용상 스캔이 쌈 | `EXPLAIN FORMAT=TREE`, `optimizer_trace`의 `rows_estimation`·`considered_execution_plans` |
| `Sort`가 커서 느림 | 정렬 열이 인덱스 순서와 다름 | 복합 인덱스 열 순서, `sort_buffer_size`, `Sort_merge_passes` 증가 |
| 뒤 페이지 조회가 느림 | 큰 `OFFSET` | `Handler_read_next`, 키셋 페이지네이션으로 변경 |
| 조인이 느림 | 추정이 틀려 바깥·안쪽 테이블이 뒤바뀜 | 각 이터레이터의 `rows`와 `actual rows × loops`, 필요하면 `/*+ JOIN_ORDER */` |

## 확인 문제

1. `EXPLAIN ANALYZE`에서 `(cost=33.2 rows=100) (actual time=... rows=100 loops=1)`의 두 `rows`는 각각 무엇인가요?
2. LAB 4-2에서 `tenant_id = 1`의 추정이 9,000이 아닌 이유는?
3. 인덱스 없는 열 `state = 'open'`의 추정이 히스토그램 전에 10%였던 이유는?
4. `WHERE tenant_id = ? ORDER BY created_at LIMIT 20`을 위한 복합 인덱스의 열 순서는?

<details><summary>답 보기</summary>

1. 앞의 `rows`는 옵티마이저 추정, 뒤의 `rows`는 실제로 나온 행 수(loops 1회당 평균)입니다. 실제 총량은 `rows × loops`입니다.
2. InnoDB의 index dive가 정확히 세지 못한 큰 범위를 테이블 추정 행 수의 절반으로 잘라서 돌려주기 때문입니다(`btr0cur.cc`).
3. 인덱스·히스토그램 같은 근거가 없으면 등호 조건의 통과 비율을 고정값 10%로 가정합니다.
4. `(tenant_id, created_at)`. 등호 조건 열을 앞에, 정렬 열을 뒤에 두면 같은 `tenant_id` 안에서 이미 `created_at` 순서라 정렬 없이 20개만 읽고 멈춥니다.

</details>

---

[← 03 잠금과 트랜잭션](03-locking-transactions.md) · [학습 순서](../learning-path.md) · [다음: 05 DDL·백업·복구 →](05-maintenance-recovery.md)
