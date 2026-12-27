# 04. 외부 파일 딥다이브 — CSV·Parquet·JSON을 가져오지 않고 바로 쿼리

[← 03 트랜잭션·동시성](03-transactions.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [다음: 05 메모리·대용량 →](05-memory.md)

[용어 사전](../glossary.md) · [공식 문서: Data Import](https://duckdb.org/docs/2.0/data/overview) · [Parquet](https://duckdb.org/docs/2.0/data/parquet/overview)

CSV와 Parquet 파일을 가져와 SQL로 바로 조회해 봅니다. DuckDB는 CSV에서 값을 읽어 열의 자료형을 추정합니다. Parquet에서는 파일에 남은 통계와 폴더 이름을 활용해 조건에 맞지 않는 데이터를 건너뜁니다.

이 강의를 마치면:

- CSV의 구분자·헤더·타입을 DuckDB가 어떻게 추측했는지 확인하고, 잘못된 행을 따로 모읍니다.
- Parquet 파일의 내부(row group, 통계, 압축)를 SQL로 들여다봅니다.
- 폴더 파티션과 정렬로 읽는 파일·row group 수가 줄어드는 것을 실행 계획으로 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Sniffer | 처음 몇 줄 보고 양식 알아채기 | CSV의 구분자·따옴표·헤더·열 타입을 자동 추측하는 단계 |
| Parquet | 열 지향 압축 파일 | 열별로 데이터를 저장하고 행 묶음마다 최솟값과 최댓값 같은 통계를 담을 수 있는 분석용 파일 형식 |
| Projection pushdown | 필요한 열만 꺼내기 | 쿼리에 쓰는 열의 데이터만 파일에서 읽음 |
| Filter pushdown | 목차 보고 필요한 장만 펴기 | 조건과 안 맞는 row group·파일을 통계로 건너뜀 |
| Hive 파티션 | 연도별 폴더에 나눠 담기 | `city=busan/` 같은 폴더 이름을 열 값으로 쓰는 방식 |
| Glob | 와일드카드 | `data/*/*.parquet`처럼 여러 파일을 한 번에 지정 |

## 2. 구조

**그림 4-1. 논리 구조: 파일 종류별 reader와 파티션 제외**

```mermaid
flowchart LR
    Q["SELECT ... FROM 'x'"] --> R{"파일 종류"}
    R -->|.csv| CS["CSV reader<br/>1) sniffer: 구분자·헤더·타입 추측<br/>2) 병렬 파싱"]
    R -->|.parquet| PQ["Parquet reader<br/>1) 파일 끝 footer: 스키마·row group 통계<br/>2) 필요한 열·row group만 읽기"]
    R -->|.json| JS["JSON reader<br/>구조 추측 → STRUCT·LIST 타입"]
    PQ --> H["hive 파티션<br/>폴더 이름 → 열 값<br/>조건과 안 맞는 폴더 통째로 제외"]
    CS --> E["실행 엔진 (02강)"]
    PQ --> E
    JS --> E
```

**그림 4-2. 물리 구조: 로컬 파일과 원격 객체를 읽는 경로**

```mermaid
flowchart TB
    subgraph PROC["DuckDB 프로세스"]
        R["reader<br/>CSV · Parquet · JSON"]
        HF["httpfs 확장<br/>HTTP range 요청"]
    end
    subgraph LOCAL["로컬 디스크"]
        D1[("hive 폴더<br/>…/year=2025/month=06/*.parquet")]
    end
    subgraph REMOTE["S3 · HTTP"]
        D2[("s3://버킷/…/*.parquet")]
    end
    R --> D1
    R --> HF --> D2
    D2 -. "footer 먼저, 필요한 열 조각만" .-> HF
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class R,HF proc
    class D1,D2 store
```

| 형식 | 장점 | 약점 | 언제 |
| --- | --- | --- | --- |
| CSV | 어디서나 읽고 씀 | 타입 정보 없음, 매번 전체 파싱, 건너뛰기 불가 | 외부에서 받은 원본 |
| Parquet | 열 지향·압축·통계로 건너뛰기 | 사람이 직접 못 읽음, 수정 불가(새로 써야 함) | 분석용 보관, 다른 도구와 공유 |
| JSON | 중첩 구조 표현 | 크고 느림 | API 응답, 로그 |
| `.duckdb` | 수정·트랜잭션 가능 | DuckDB 전용 | 작업 중인 DB |

## 3. 동작 흐름: 파티션 폴더의 Parquet 조회

**그림 4-3. 동작 흐름: 파티션 폴더의 Parquet 조회**

```mermaid
sequenceDiagram
    autonumber
    participant Q as 쿼리 (WHERE city='busan' AND order_date >= …)
    participant G as glob
    participant P as Parquet reader
    participant F as 파일들
    Q->>G: orders_by_city/*/*.parquet 목록
    G-->>Q: city=busan/…, city=daegu/…, … (4개)
    Q->>Q: 폴더 이름 city=…로 거르기 → busan 1개만 남김
    Q->>P: busan 파일 열기
    P->>F: 파일 끝 footer 읽기 (row group별 min/max)
    P->>P: order_date 범위와 안 겹치는 row group 제외
    P->>F: 남은 row group의 amount 열 데이터만 읽기
```

- 3단계: **파일을 열지도 않고** 폴더 이름만으로 4개 중 3개를 제외합니다.
- 5~6단계: 01강의 zonemap과 같은 원리가 Parquet 파일 안에서도 적용됩니다.

### 같은 조회인데 왜 읽는 양이 달라질까요?

| 입력 | 데이터를 찾고 해석하는 순서 | LAB에서 확인할 근거 |
| --- | --- | --- |
| CSV | 표본으로 구분자·따옴표·헤더·열 타입을 추정하고, 텍스트에서 행과 필드 경계를 찾아 값을 변환합니다. | `sniff_csv` 결과를 실제 파일과 대조합니다. 앞부분의 숫자 뒤에 문자가 오면 명시할 타입과 오류 행 처리 방식을 정합니다. |
| JSON | 객체의 키와 값으로 구조를 추론합니다. 중첩 객체와 배열은 STRUCT와 LIST로 읽을 수 있습니다. | 객체 한 건을 읽은 뒤 배열을 `unnest`하면 행 수가 어떻게 변하는지 확인합니다. |
| Parquet | 파일 끝의 메타데이터에서 열별 위치와 통계를 읽습니다. 필요한 열 조각만 요청하고 조건과 겹치지 않는 row group은 생략할 수 있습니다. | `parquet_metadata`의 범위와 실제 필터를 대조합니다. 통계가 없거나 범위가 겹치면 추가로 읽어야 합니다. |
| Hive 디렉터리 | 경로의 `key=value`를 열로 해석합니다. 해당 열의 조건으로 파일 후보부터 좁힙니다. | `Scanning Files: 1/4`는 파일 선택 결과입니다. 그 한 파일 안에서 다시 행 그룹을 거를 수도 있습니다. |

원격 Parquet도 리더와 전송 계층을 구분하세요. `httpfs`가 HTTP 범위 요청으로 필요한 바이트만 받을 수 있는지는 서버의 지원에 달려 있습니다. 브라우저에서 다른 출처의 URL을 읽을 때는 CORS 허용도 필요합니다. 원격 DB의 필터 처리 여부는 [08강의 커넥터별 실행 위치](08-connectors.md)에서 따로 확인합니다.

### 어떤 명령이 값을 복사할까요?

파일을 참조하는 뷰는 조회할 때 파일이 필요합니다. CTAS는 그 순간의 결과를 새 표에 담습니다. `COPY … FROM`은 기존 표로 적재하고 `COPY … TO`는 별도 파일을 생성합니다. [브라우저에서 내보내는 시점 바꾸기](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#files)로 파일을 먼저 썼을 때와 표를 수정한 후 썼을 때를 비교하세요. 원본 CSV는 두 경우 모두 680입니다. 여섯 행을 그대로 유지해도 Parquet 합계는 680 또는 730입니다.

[Parquet 읽기와 필터 적용](https://duckdb.org/docs/2.0/data/parquet/overview) · [CSV 형식 추론](https://duckdb.org/docs/2.0/data/csv/auto_detection)

## 4. 기능 한눈에

| 기능 | 명령 |
| --- | --- |
| 파일 바로 조회 | `FROM 'a.csv'`, `FROM 'a.parquet'`, `FROM 'a.json'` |
| 옵션 지정 | `read_csv('a.csv', delim = ';', header = true, columns = {...})` |
| 추측 결과 보기 | `SELECT * FROM sniff_csv('a.csv');` |
| 잘못된 행 모으기 | `read_csv(..., store_rejects = true)` → `reject_errors` 테이블 |
| 여러 파일 | `read_parquet('dir/*/*.parquet')`, `filename = true`로 출처 열 추가 |
| Parquet 내부 | `parquet_metadata()`, `parquet_schema()`, `parquet_file_metadata()` |
| 파일로 쓰기 | `COPY t TO 'x.parquet' (FORMAT parquet, PARTITION_BY (col), ROW_GROUP_SIZE n)` |
| 테이블로 가져오기 | `CREATE TABLE t AS FROM 'x.csv';` |
| 원격 파일 | `FROM 's3://bucket/x.parquet'`, `FROM 'https://.../x.csv'` (httpfs 확장, 자동 로드) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　외부 파일 형식과 필터 → 읽은 파일 수와 최종 행 수

1. **Skydive에 요청** “이 실습에서 ‘외부 파일 형식과 필터’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** Bash에서 실습 파일을 준비한 뒤 DuckDB 입력창에서 쿼리를 하나씩 실행하세요. 입력 조건과 결과를 한 쌍씩 기록하세요. 첫 실습은 ‘LAB 4-1. CSV 추측 결과 확인’입니다.
3. **결과 확인** **읽은 파일 수와 최종 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 매일 같은 형식으로 오는 CSV를 적재하는데 어느 날 갑자기 amount가 문자열로 읽혔습니다. 원인과 예방법은?

실행기 계획 · 실행 후 직접 확인 13 / 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: skip reason="대화형 CLI" -->
```bash
cd "$DUCKDB_LAB" && duckdb shop.duckdb
```

### LAB 4-1. CSV 추측 결과 확인

```sql
COPY (SELECT * FROM orders LIMIT 1000) TO 'orders_1k.csv' (HEADER);
SELECT * FROM sniff_csv('orders_1k.csv');
DESCRIBE SELECT * FROM 'orders_1k.csv';
```

`sniff_csv` 결과에서 `Delimiter`(`,`), `HasHeader`(true), `Columns`(열 이름과 타입), `DateFormat`(`%Y-%m-%d`)을 확인합니다. 마지막 `Prompt` 열에는 **추측 결과를 고정한 `read_csv(...)` 호출문**이 들어 있습니다. 같은 형식 파일을 매일 읽는다면 이 문장을 복사해 써서 추측이 바뀌는 일을 막습니다.

### LAB 4-2. 형식이 깨진 CSV

```sql
COPY (SELECT * FROM (VALUES ('1', '100', '2024-01-01'),
                            ('2', 'abc', '2024-01-02'),
                            ('3', '300', '2024-01-03')) t(id, amount, sold_on))
TO 'bad.csv' (HEADER);
```

타입을 지정해 읽으면 2번 행에서 멈춥니다.

<!-- lab: expect-fail -->
```sql
SELECT * FROM read_csv('bad.csv', columns = {'id': 'INT', 'amount': 'INT', 'sold_on': 'DATE'});
```

오류 메시지에 `CSV Error on Line: 3`, 원래 줄 내용 `2,abc,2024-01-02`, 열 이름 `amount`가 나옵니다(1번 줄은 헤더).

잘못된 행은 빼고 읽은 뒤 따로 확인합니다.

```sql
SELECT * FROM read_csv('bad.csv',
    columns = {'id': 'INT', 'amount': 'INT', 'sold_on': 'DATE'},
    store_rejects = true);

SELECT line, column_name, error_type, csv_line FROM reject_errors;
```

정상 2행이 나오고, `reject_errors`에 `3 | amount | CAST | 2,abc,2024-01-02`가 남습니다. 운영에서는 이 테이블을 보고 원본 제공자에게 수정을 요청합니다.

타입을 지정하지 않으면 어떻게 될까요?

```sql
DESCRIBE SELECT * FROM 'bad.csv';
```

`amount`가 `VARCHAR`로 추측됩니다. **조용히 문자열이 되어** 나중에 `sum(amount)`에서 오류가 나는 흔한 원인입니다.

### LAB 4-3. Parquet 내부 들여다보기

```sql
COPY (FROM orders ORDER BY order_date) TO 'orders.parquet'
    (FORMAT parquet, ROW_GROUP_SIZE 100000);

SELECT row_group_id, path_in_schema, stats_min, stats_max, compression
FROM parquet_metadata('orders.parquet')
WHERE path_in_schema = 'order_date'
ORDER BY row_group_id
LIMIT 3;

SELECT name, type FROM parquet_schema('orders.parquet');
```

row group마다 `order_date`의 min/max가 이어지는 기간(2024-01-01 ~ 2024-03-14, …)으로 나뉘어 있습니다. 정렬해서 썼기 때문입니다.

```sql
EXPLAIN ANALYZE
SELECT sum(amount) FROM 'orders.parquet' WHERE order_date >= DATE '2025-06-01';
```

`Row Groups Scanned: 3 / 10`, `Data Read`가 전체 파일보다 훨씬 작은 것을 확인합니다.

### LAB 4-4. hive 파티션으로 쓰고 읽기

```sql
COPY orders TO 'orders_by_city' (FORMAT parquet, PARTITION_BY (city), OVERWRITE_OR_IGNORE);
SELECT * FROM glob('orders_by_city/*/*');
```

```bash
find "$DUCKDB_LAB/orders_by_city" -type f | sort    # city=busan/data_0.parquet ...
```

```sql
EXPLAIN ANALYZE
SELECT sum(amount) FROM read_parquet('orders_by_city/*/*.parquet')
WHERE city = 'busan';
```

`Scanning Files: 1/4`, `Total Files Read: 1`. 폴더 이름(`city=busan`)이 열로 인식되어 나머지 3개 폴더는 열지도 않았습니다. 파일 안에는 `city` 열이 저장되지 않으므로 그만큼 파일도 작아집니다.

### LAB 4-5. JSON의 중첩 구조

```sql
COPY (SELECT order_id, customer_id,
             {'city': city, 'amount': amount, 'tags': ['web', 'coupon']} AS payload
      FROM orders LIMIT 3)
TO 'events.json';

DESCRIBE SELECT * FROM 'events.json';
SELECT order_id, payload.city, payload.amount, payload.tags[1] AS first_tag
FROM 'events.json';
```

```bash
cat "$DUCKDB_LAB/events.json"    # 한 줄에 객체 하나 (newline-delimited JSON)
```

JSON 객체는 `STRUCT`, 배열은 `LIST`로 추측되고 점(`.`)과 `[번호]`로 꺼냅니다(목록 번호는 1부터).

### LAB 4-6. 가져올까, 그대로 둘까

```text
.timer on
```

```sql
SELECT city, sum(amount) FROM 'orders.parquet' GROUP BY city;   -- 파일 직접
CREATE OR REPLACE TABLE orders_from_pq AS FROM 'orders.parquet'; -- 가져오기
SELECT city, sum(amount) FROM orders_from_pq GROUP BY city;      -- 테이블
DROP TABLE orders_from_pq;
```

Parquet 직접 조회도 충분히 빠릅니다. 같은 데이터를 여러 번 고치거나(UPDATE/DELETE) 트랜잭션이 필요하면 가져오고, 한 번 쓰고 공유할 데이터는 Parquet로 둡니다.

### LAB 4-7. 원격 파일 (인터넷 필요, 선택)

<!-- lab: skip reason="인터넷·httpfs 확장 다운로드" -->
```sql
SELECT count(*) FROM 'https://blobs.duckdb.org/data/taxi_2019_04.parquet';
```

`httpfs` 확장이 자동으로 내려받아집니다. 원격 Parquet도 footer와 필요한 열 범위만 HTTP range 요청으로 받습니다. S3는 `CREATE SECRET (TYPE s3, PROVIDER credential_chain);`으로 AWS 자격 증명을 연결합니다(Amazon Linux EC2의 IAM 역할도 사용 가능).

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| CSV 추측은 앞부분 표본 기준 | 뒤쪽에 다른 형식 값이 있으면 그때 오류 | 반복 적재는 `columns`/`types`로 고정, `sniff_csv`의 `Prompt` 사용 |
| 잘못된 값은 문자열로 추측되기도 | 집계 단계에서 늦게 오류 | `DESCRIBE`로 타입 먼저 확인 |
| Parquet는 수정 불가 | 한 행만 고쳐도 파일을 다시 써야 함 | 자주 바뀌는 데이터는 `.duckdb` 테이블, 또는 DuckLake·Delta·Iceberg |
| 파티션 열 값이 너무 다양 | 작은 파일 수만 개 → 목록 조회·열기 비용 폭증 | 날짜·지역처럼 값 종류가 적은 열로 파티션 |
| 파티션 폴더는 같은 스키마 가정 | 폴더마다 열이 다르면 오류 | `union_by_name = true` |
| `OVERWRITE_OR_IGNORE` 없이 재실행 | 폴더가 이미 있으면 오류 | 옵션 명시, 또는 새 폴더 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `CSV Error on Line: n` | 오류의 `Original Line`, 해당 열 타입, `store_rejects`로 모아 보기 |
| 열이 하나로 붙어 나옴 | 구분자 추측 실패 → `sniff_csv`의 `Delimiter`, `delim = ';'` 지정 |
| 한글이 깨짐 | 파일 인코딩. `read_csv(..., encoding = 'utf-16')` 등, 또는 `iconv`로 UTF-8 변환 |
| Parquet 조건인데 전체 읽음 | 파일 정렬 여부, `parquet_metadata`의 min/max, `Row Groups Scanned` |
| 파티션 열이 안 보임 | 폴더 이름이 `열=값` 형식인지, `hive_partitioning = true` |

## 확인 문제

1. 매일 같은 형식으로 오는 CSV를 적재하는데 어느 날 갑자기 `amount`가 문자열로 읽혔습니다. 원인과 예방법은?
2. `city`로 파티션한 Parquet에서 `WHERE amount > 90000`만 걸면 몇 개 폴더를 읽을까요?
3. Parquet 파일의 row group 통계가 효과를 내려면 쓸 때 무엇을 해야 할까요?

<details><summary>답 보기</summary>

1. 그날 파일에 숫자가 아닌 값이 섞여 추측이 `VARCHAR`로 바뀌었습니다. `columns`로 타입을 고정하고 `store_rejects = true`로 잘못된 행을 따로 모읍니다.
2. 4개 모두 읽습니다. 폴더는 `city` 기준으로만 나뉘어 있어서 다른 열 조건으로는 폴더를 제외할 수 없습니다. 파일 안의 row group 통계로만 건너뜁니다.
3. 자주 거르는 열로 정렬해서 씁니다(`COPY (FROM t ORDER BY order_date) TO ...`). 뒤섞여 있으면 모든 row group의 min/max 범위가 넓어 건너뛰지 못합니다.

</details>

---

[← 03 트랜잭션·동시성](03-transactions.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [다음: 05 메모리·대용량 →](05-memory.md)
