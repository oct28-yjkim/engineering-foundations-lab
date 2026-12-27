# 01. 저장 구조 딥다이브 — 파일 하나 안의 블록·row group·열 세그먼트

[← 00 전체 구조](00-overview-first-query.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [다음: 02 실행 엔진 →](02-execution.md)

[용어 사전](../glossary.md) · [공식 문서: Storage](https://duckdb.org/docs/2.0/internals/storage)

DuckDB는 표를 기본 122,880행씩 묶고 각 열의 최솟값과 최댓값을 기록합니다. 지난달 주문만 찾는다면 이번 달 주문만 든 묶음은 건너뛸 수 있습니다. 이 묶음이 `.duckdb` 파일의 256KB 블록에 어떻게 저장되는지 살펴봅니다.

이 강의를 마치면:

- 테이블 100만 행이 파일 안에서 어떤 단위로 나뉘는지 직접 조회합니다.
- 열마다 어떤 압축 방식이 골라졌는지, 왜 그 방식인지 설명합니다.
- 데이터를 정렬해서 저장하면 같은 쿼리가 읽는 양이 줄어드는 것을 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Block | 공책 한 장 | 파일을 나누는 고정 크기 단위. 기본 256KB(262,144바이트) |
| Row group | 책의 한 챕터 | 테이블을 122,880행씩 자른 묶음. 병렬 처리와 건너뛰기의 단위 |
| Column segment | 챕터 안의 열별 메모 | 행 묶음 안에서 한 열의 값만 모아 압축한 데이터 조각 |
| Zonemap (min/max 통계) | 챕터 목차의 "1월~3월" 표시 | 세그먼트마다 저장한 최솟값·최댓값. 조건과 안 겹치면 통째로 건너뜀 |
| Compression | 같은 말 반복을 "×100"으로 적기 | 열 값의 특성에 맞춰 자동 선택되는 압축 |
| Checkpoint | 임시 메모를 정식 문서로 옮겨 적기 | WAL에 쌓인 변경을 본 파일 블록에 반영 |

## 2. 구조

**그림 1-1. 물리 구조: shop.duckdb 블록·row group·열 세그먼트**

```mermaid
flowchart TB
    F["shop.duckdb (256KB 블록의 나열)"] --> H["헤더 블록<br/>카탈로그·메타데이터 위치"]
    F --> T["orders 테이블"]
    T --> RG0["row group 0<br/>행 0 ~ 122,879"]
    T --> RG1["row group 1<br/>행 122,880 ~ 245,759"]
    T --> RGN["… row group 8<br/>(마지막은 덜 참)"]
    RG0 --> C1["order_id 세그먼트<br/>BitPacking · min 0 · max 122879"]
    RG0 --> C2["order_date 세그먼트<br/>min 2024-01-01 · max 2025-12-30"]
    RG0 --> C3["city 세그먼트<br/>DICT_FSST"]
    RG0 --> C4["amount 세그먼트<br/>BitPacking"]
    W["shop.duckdb.wal<br/>체크포인트 전 변경 기록"] -.-> F
```

**그림 1-2. 논리 구조: zonemap으로 row group 건너뛰기**

```mermaid
flowchart LR
    Q["WHERE order_date >= '2025-06-01'"] --> Z["row group별 zonemap<br/>열의 min·max"]
    Z -->|"max가 조건보다 작음"| SKIP["건너뜀"]
    Z -->|"범위가 겹침"| READ["필요한 열 세그먼트만 읽기"]
    READ --> DEC["압축 풀기<br/>BitPacking · Dictionary · FSST"]
    DEC --> VEC["2048행 벡터로 실행 엔진에"]
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class Q ext
    class Z,READ,DEC,VEC proc
```

| 단위 | 크기 | 무엇을 결정하나 |
| --- | --- | --- |
| 블록 | 256KB | 디스크 I/O와 버퍼 관리 단위 |
| row group | 122,880행 | 스레드 하나가 맡는 작업량, 건너뛰기(pruning)의 단위 |
| 세그먼트 | row group × 열 1개 | 압축 방식과 min/max 통계가 붙는 단위 |
| vector | 2,048행 | 실행 엔진이 한 번에 처리하는 묶음(02강) |

122,880 = 2,048 × 60입니다. row group 하나가 vector 60개로 딱 나뉩니다.

## 3. 동작 흐름: `WHERE order_date >= '2025-06-01'`

**그림 1-3. 동작 흐름: `WHERE order_date >= '2025-06-01'`**

```mermaid
sequenceDiagram
    autonumber
    participant E as 스캔 연산자
    participant M as row group 메타데이터
    participant B as Buffer Manager
    participant F as shop.duckdb
    E->>M: row group 0의 order_date min/max는?
    alt max < 2025-06-01 (조건과 안 겹침)
        M-->>E: 건너뛰기 (블록을 읽지 않음)
    else 겹침
        E->>B: order_date·amount 세그먼트 요청
        B->>F: 해당 블록만 읽기
        B-->>E: 압축 해제 후 2,048행씩 필터
    end
    Note over E: row group 1, 2, …에 반복
```

**zonemap은 데이터가 정렬돼 있을 때만 효과가 큽니다.** 날짜가 row group마다 뒤섞여 있으면 모든 row group의 min/max가 전 기간을 덮어서 하나도 건너뛰지 못합니다. LAB 1-4에서 직접 비교합니다.

### 읽지 않아도 되는 데이터는 어떻게 판단할까요?

LAB 1-4의 `SELECT sum(amount) … WHERE order_date >= DATE '2025-06-01'`을 예로 들어 봅니다.

1. **열 선택**. 출력에 쓰는 `amount`와 조건을 판정할 `order_date`가 필요합니다. 고객 이름처럼 둘 다에 쓰지 않는 열은 스캔에서 뺄 수 있습니다.
2. **범위로 제외**. 통계의 최댓값이 5월 31일이면 그 구간에는 통과할 행이 없습니다. 최댓값이 6월 1일이면 경계값을 포함하므로 제외할 수 없습니다. 최솟값이 6월 1일 이상인 구간도 NULL과 현재 트랜잭션에서 보이는 행을 고려합니다.
3. **남은 행 검사**. 필요한 열을 실행 단위로 읽고 조건에 맞는 위치를 골라 합계에 넘깁니다. 저장 단위인 row group의 기본 크기 122,880행과 연산 단위인 벡터의 최대 2,048행을 구분하세요. 한 그룹의 마지막 벡터에는 몇 행만 들어갈 수도 있습니다.

[여섯 주문에서 금액 조건 바꾸기](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#read)에서 100 이상인 행의 **0부터 센 위치**는 `[0, 2, 4]`입니다. 선택 벡터(selection vector)는 이런 위치 목록으로 다음 연산이 참조할 값을 가리킬 수 있습니다. 150 이상으로 바꾸면 3번과 5번 주문만 남고 합계가 470에서 350으로 바뀝니다. 화면은 필터를 통과한 주문을 표시합니다. 실제로 생략한 저장 구간 수는 아래 LAB의 `Row Groups Scanned`에서 확인하세요.

### 언제 인덱스로 찾을까요?

날짜 범위를 넓게 읽을 때는 열 스캔과 zonemap이 유리합니다. 반면 `WHERE id = 42`처럼 찾을 행이 극히 적고 해당 열에 단일 열 ART(Adaptive Radix Tree) 인덱스가 있으면 키를 따라 행 위치를 찾는 인덱스 스캔도 후보입니다. DuckDB의 기본 기준은 `max(2048, 0.001 × 테이블 행 수)`입니다. 100만 행에서는 2,048행입니다. 이 기준만으로 사용을 확정할 수는 없습니다. 조건 형태(동등 비교·`IN`), 인덱스 구성과 실제 계획의 스캔 종류를 함께 보세요.

[공식 인덱스 선택 기준](https://duckdb.org/docs/2.0/guides/performance/indexing) · [벡터와 선택 위치](https://duckdb.org/docs/current/internals/vector)

## 4. 기능 한눈에

| 기능 | 명령 |
| --- | --- |
| DB 파일 크기·블록 수 | `PRAGMA database_size;` |
| 테이블의 세그먼트·압축·통계 | `SELECT * FROM pragma_storage_info('orders');` |
| 블록 크기 등 설정 | `SELECT name, value FROM duckdb_settings() WHERE name LIKE '%block%';` |
| 변경을 본 파일에 반영 | `CHECKPOINT;` |
| 지운 공간 정리 후 새 파일로 | `ATTACH 'new.duckdb' AS n; COPY FROM DATABASE shop TO n;` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　정렬 순서와 조회 범위 → 건너뛸 수 있는 행 그룹

1. **Skydive에 요청** “이 실습에서 ‘정렬 순서와 조회 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** Bash에서 실습 파일을 준비한 뒤 DuckDB 입력창에서 쿼리를 하나씩 실행하세요. 입력 조건과 결과를 한 쌍씩 기록하세요. 첫 실습은 ‘LAB 1-1. 파일 크기와 블록’입니다.
3. **결과 확인** **건너뛸 수 있는 행 그룹**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 250,000행 테이블은 row group 몇 개로 저장될까요?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 9 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: skip reason="대화형 CLI" -->
```bash
cd "$DUCKDB_LAB" && duckdb shop.duckdb
```

### LAB 1-1. 파일 크기와 블록

```sql
PRAGMA database_size;
SELECT format_bytes(count(*) * 5 * 8) AS uncompressed_estimate FROM orders;  -- 열 5개 × 8바이트로 어림
```

`block_size`는 262144(256KB), `total_blocks × block_size`가 파일 크기에 가깝습니다. 100만 행 × 열 5개의 단순 크기(약 40MB)보다 파일(약 6MB)이 훨씬 작은 이유가 압축입니다.

### LAB 1-2. row group이 몇 개인가

```sql
SELECT count(DISTINCT row_group_id) AS row_groups,
       max(count) AS rows_per_group
FROM pragma_storage_info('orders');
```

예상 출력:

<!-- lab: expect -->
```text
┌────────────┬────────────────┐
│ row_groups │ rows_per_group │
│   int64    │     int64      │
├────────────┼────────────────┤
│          9 │         122880 │
└────────────┴────────────────┘
```

row group 9개, 그룹당 최대 122,880행. 1,000,000 ÷ 122,880 = 8.14…이므로 8개는 꽉 차고 마지막 1개는 일부만 찹니다.

### LAB 1-3. 열마다 어떤 압축이 골라졌나

```sql
SELECT column_name, segment_type, compression, count(*) AS segments
FROM pragma_storage_info('orders')
WHERE segment_type <> 'VALIDITY'
GROUP BY ALL
ORDER BY column_name;
```

| 열 | 예상 압축 | 이유 |
| --- | --- | --- |
| order_id, customer_id, amount, order_date | BitPacking | 정수 범위가 좁으면 값마다 필요한 비트 수만 씀 |
| city | DICT_FSST | 값 종류가 4개뿐인 문자열 → 사전(dictionary) + 문자열 압축 |

`segment_type = 'VALIDITY'`인 세그먼트는 NULL 여부를 표시하는 비트맵입니다. NULL이 하나도 없으면 `Constant`로 거의 공간을 쓰지 않습니다.

압축이 바뀌는 순간을 직접 봅니다.

```sql
CREATE OR REPLACE TABLE comp_test AS
SELECT 7 AS same_value,                          -- 모두 같은 값
       i AS increasing,                          -- 1씩 증가
       (random() * 1e9)::BIGINT AS noisy,        -- 무작위 큰 수
       'status_' || (i % 3) AS low_card_text     -- 3종류 문자열
FROM range(200000) t(i);
CHECKPOINT;

SELECT column_name, compression, count(*) AS segments
FROM pragma_storage_info('comp_test')
WHERE segment_type <> 'VALIDITY'
GROUP BY ALL ORDER BY column_name;
```

`same_value`는 `Constant`(값 하나만 저장), 정수인 `increasing`·`noisy`는 `BitPacking`, 종류가 적은 문자열은 `DICT_FSST`가 골라집니다. 무작위 큰 수인 `noisy`는 값마다 비트가 많이 필요해서 세그먼트 수가 두 배입니다. 실수(DOUBLE) 열이라면 `ALP` 같은 실수 전용 압축이 골라집니다. **압축은 체크포인트 때 세그먼트마다 자동으로 고릅니다.** 사용자가 지정할 필요가 없습니다.

### LAB 1-4. 정렬이 읽는 양을 바꾼다 (zonemap)

```sql
-- 원본: order_date가 row group마다 뒤섞여 있음
SELECT row_group_id, stats
FROM pragma_storage_info('orders')
WHERE column_name = 'order_date' AND segment_type = 'DATE'
ORDER BY row_group_id LIMIT 3;

-- 날짜순으로 정렬해 새 테이블 생성
CREATE OR REPLACE TABLE orders_sorted AS FROM orders ORDER BY order_date;
CHECKPOINT;

SELECT row_group_id, stats
FROM pragma_storage_info('orders_sorted')
WHERE column_name = 'order_date' AND segment_type = 'DATE'
ORDER BY row_group_id LIMIT 3;
```

원본은 모든 row group의 min/max가 2024-01-01 ~ 2025-12-30이고, 정렬본은 row group 0이 2024-01-01 ~ 2024-03-30처럼 기간이 나뉩니다.

```sql
EXPLAIN ANALYZE
SELECT sum(amount) FROM orders WHERE order_date >= DATE '2025-06-01';

EXPLAIN ANALYZE
SELECT sum(amount) FROM orders_sorted WHERE order_date >= DATE '2025-06-01';
```

결과 트리의 `Table Scan` 상자에서 `Row Groups Scanned` 줄을 비교합니다.

| 테이블 | 예상 |
| --- | --- |
| orders | `Row Groups Scanned: 9 / 9` (하나도 못 건너뜀) |
| orders_sorted | `Row Groups Scanned: 4 / 9` (앞쪽 5개 건너뜀) |

정렬로 행 그룹의 범위가 좁아지면 별도의 인덱스를 생성하지 않아도 더 많이 건너뛸 수 있습니다.

### LAB 1-4 추가 실험. 같은 인덱스로 한 건과 절반 찾기

0부터 999,999까지 정렬된 임시 표에 ART 인덱스를 만듭니다. 한 행을 찾을 때와 50만 행을 찾을 때 각각 어떤 스캔이 나올지 예상하세요.

```sql
CREATE TEMP TABLE scan_keys AS SELECT i AS id FROM range(1000000) AS r(i);
CREATE INDEX scan_keys_idx ON scan_keys(id);
EXPLAIN ANALYZE SELECT sum(id) FROM scan_keys WHERE id = 42;
EXPLAIN ANALYZE SELECT sum(id) FROM scan_keys WHERE id >= 500000;
DROP TABLE scan_keys;
```

<!-- lab: expect -->
```text
Type: Index Scan
Type: Sequential Scan
```

첫 쿼리는 인덱스로 위치를 찾았습니다. 둘째는 같은 인덱스가 있어도 행 그룹 통계로 앞쪽을 건너뛰고 나머지를 순차로 읽었습니다. 이 비교에서는 조건의 모양과 일치하는 행 수가 함께 변합니다. 2.0.1에서 두 번째 계획의 `Row Groups Scanned`는 `5 / 9`였습니다.

### LAB 1-5. 지워도 파일이 안 줄어든다

```sql
PRAGMA database_size;
DELETE FROM orders_sorted WHERE order_date < DATE '2025-01-01';
CHECKPOINT;
PRAGMA database_size;
SELECT count(*) FROM orders_sorted;
```

행 수는 줄었지만 `database_size`는 그대로이거나 `free_blocks`만 늘어납니다. 빈 블록은 이후 쓰기에 재사용되지만 파일 자체가 자동으로 줄지는 않습니다. 파일을 줄이려면 새 파일로 복사합니다.

```sql
ATTACH 'compact.duckdb' AS compact;
COPY FROM DATABASE shop TO compact;
DETACH compact;
```

```bash
ls -lh "$DUCKDB_LAB"/*.duckdb     # shop.duckdb와 compact.duckdb 크기 비교
```

### LAB 1-6. 정리

```sql
DROP TABLE comp_test;
DROP TABLE orders_sorted;
CHECKPOINT;
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 삭제해도 파일 크기 유지 | 큰 삭제 뒤에도 디스크 사용량 그대로 | 빈 블록 재사용을 기다리거나 `COPY FROM DATABASE`로 새 파일 |
| zonemap은 정렬에 의존 | 뒤섞인 데이터는 건너뛰기 효과 없음 | 적재 시 `ORDER BY 날짜` 등 자주 거르는 열로 정렬 |
| 압축은 체크포인트 때 결정 | 방금 넣은 데이터는 아직 WAL·메모리에 비압축 | 대량 적재 뒤 `CHECKPOINT` |
| 블록 크기는 파일 생성 때 고정 | 이후 변경 불가 | 기본값(256KB) 사용 |
| ART 인덱스는 메모리를 많이 씀 | `PRIMARY KEY`·`UNIQUE`가 있으면 적재가 느려지고 메모리 사용 증가 | 키의 무결성 요구와 적재 비용을 함께 검토 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 파일이 예상보다 큼 | `PRAGMA database_size`의 `free_blocks`, 대량 삭제·업데이트 이력 |
| 날짜 조건인데 전체를 읽음 | `EXPLAIN ANALYZE`의 `Row Groups Scanned`, 해당 열의 row group별 `stats` |
| `.wal` 파일이 계속 큼 | 체크포인트가 안 되는 긴 트랜잭션, `wal_autocheckpoint` 설정 |

## 8. 소스로 더 보기 (선택)

- 저장 형식 개요: [DuckDB Storage](https://duckdb.org/docs/2.0/internals/storage)
- 압축 방식 설명: [Lightweight Compression in DuckDB](https://duckdb.org/2022/10/28/lightweight-compression.html)
- 소스: `src/storage/table/row_group.cpp`, `src/storage/compression/` ([GitHub](https://github.com/duckdb/duckdb/tree/main/src/storage))

## 확인 문제

1. 250,000행 테이블은 row group 몇 개로 저장될까요?
2. `WHERE customer_id = 7` 조건에서 원본 `orders`는 row group을 건너뛸 수 있을까요?
3. 행 50%를 지운 뒤 파일 크기를 줄이는 방법은?

<details><summary>답 보기</summary>

1. 3개입니다. 122,880 × 2 = 245,760이라 마지막 4,240행이 세 번째 row group에 들어갑니다.
2. 못 건너뜁니다. `customer_id = i % 1000`이라 모든 row group에 0~999가 다 들어 있어 min/max가 항상 0~999입니다.
3. 새 DB 파일을 `ATTACH`하고 `COPY FROM DATABASE`로 복사한 뒤 그 파일을 씁니다.

</details>

---

[← 00 전체 구조](00-overview-first-query.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [다음: 02 실행 엔진 →](02-execution.md)
