# 06. Python 연동과 운영·장애 훈련 — 실제로 쓰다 막히는 지점들

[← 05 메모리·대용량](05-memory.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [코스 개요](../README.md) · [다음 07 파일 세대 →](07-objects-and-files.md)

[용어 사전](../glossary.md) · [공식 문서: Python API](https://duckdb.org/docs/2.0/clients/python/overview) · [Python 2.0 마이그레이션](https://duckdb.org/docs/2.0/clients/python/migration)

Python의 DataFrame을 파일로 저장하지 않고도 DuckDB에서 SQL로 조회할 수 있습니다. pandas와 Arrow 데이터를 읽어 결과를 다시 DataFrame으로 받고, 같은 파일을 다른 프로세스가 열었을 때의 잠금 오류를 재현합니다.

이 강의를 마치면:

- pandas DataFrame을 테이블처럼 조인하고, 2.0에서 바뀐 Python API를 피해 갑니다.
- 장애 5개를 재현하고 증상 → 원인 → 조치 → 확인 순서로 기록합니다.
- `EXPORT DATABASE`로 백업하고 새 파일에 복원해 행 수를 대조합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Replacement scan | 이름표만 붙이면 표로 인식 | SQL의 `FROM targets`에서 테이블이 없으면 같은 이름의 Python 변수(DataFrame 등)를 찾아 읽음 |
| Arrow | 프로그램끼리 쓰는 공용 표 형식 | 여러 프로그램이 열별로 정리한 데이터를 공유할 수 있는 메모리 형식. pandas·Polars·Spark 등에서 지원합니다. |
| Relation | 아직 실행 안 한 쿼리 | `con.sql(...)`이 돌려주는 객체. 읽을 때마다 다시 실행됨 |
| Appender | 한 번에 쏟아붓기 | 행 묶음을 SQL 해석 없이 빠르게 넣는 API |
| EXPORT DATABASE | 이삿짐 싸기 | 스키마(SQL)와 데이터(Parquet/CSV)를 폴더로 내보내는 논리 백업 |
| Storage version | 파일 양식 버전 | 2.0이 기본으로 쓰는 파일은 1.5 이하에서 못 읽음 |

## 2. 구조

**그림 6-1. 물리 구조: Python 프로세스 안 DataFrame·Arrow·DuckDB**

```mermaid
flowchart LR
    subgraph PY["Python 프로세스"]
        DF["pandas DataFrame<br/>targets"]
        AR["Arrow Table"]
        CON["duckdb.connect(<br/>'shop.duckdb')"]
        CON -- "FROM targets<br/>(replacement scan)" --> DF
        CON -- ".df() / .to_arrow_table()" --> OUT["결과 DataFrame / Arrow"]
        CON --> AR
    end
    CON <--> DB[("shop.duckdb")]
    CON <--> PQ[("Parquet·CSV")]
```

**그림 6-2. 논리 구조: FROM 이름을 찾는 순서**

```mermaid
flowchart LR
    Q["FROM targets"] --> C1{"카탈로그에<br/>테이블·뷰 targets?"}
    C1 -->|"있음"| T["테이블 읽기"]
    C1 -->|"없음"| C2{"같은 이름의 Python 변수?<br/>DataFrame · Arrow · Polars"}
    C2 -->|"있음"| Z["replacement scan으로 바로 읽기"]
    C2 -->|"없음"| C3{"파일 이름처럼 보이나?"}
    C3 -->|"예"| F["파일 reader"]
    C3 -->|"아니오"| E["Catalog Error"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class T,Z,F proc
```

| API | 돌려주는 것 | 쓰는 곳 |
| --- | --- | --- |
| `con.sql(q)` | Relation (지연 실행) | 결과를 `.df()`, `.fetchall()`, `.to_arrow_table()`로 받을 때, 메서드 체인 |
| `con.execute(q)` | 실행된 결과 커서 | `fetchone()`/`fetchmany()` 반복, DDL·DML, 파라미터 바인딩 |
| `con.cursor()` | 같은 DB의 새 연결 | 스레드마다 하나씩(03강) |
| `con.appender(t)` | Appender | 대량 행 삽입 |

### 2.0에서 바뀐 Python API (자주 걸리는 것)

| 1.x 코드 | 2.0에서 | 바꾸는 법 |
| --- | --- | --- |
| `con.sql(q).fetchone()` | `AttributeError` | `con.execute(q).fetchone()` |
| `con.execute(q).df()` 뒤 바로 다른 쿼리 | 결과를 다 읽기 전엔 `ResourceInUseException` | 결과를 끝까지 읽거나 `con.sql(q).df()` 사용 |
| 연결 하나를 여러 스레드가 공유 | `ResourceInUseException` | 스레드마다 `con.cursor()` |
| Python 3.10 이하 | 설치 불가 | Python 3.11 이상 (Amazon Linux 2023은 `python3.11` 패키지) |

## 3. 동작 흐름: `FROM orders JOIN targets`

**그림 6-3. 동작 흐름: `FROM orders JOIN targets`**

```mermaid
sequenceDiagram
    autonumber
    participant P as Python 코드
    participant D as DuckDB
    participant V as Python 변수들
    P->>D: con.sql("... JOIN targets ...").df()
    D->>D: Binder: targets라는 테이블이 DB에 없음
    D->>V: 호출한 곳의 변수 중 targets 찾기
    V-->>D: pandas DataFrame의 열
    D->>D: DataFrame 열을 vector로 직접 읽어 조인·집계
    D-->>P: 결과를 새 DataFrame으로
```

DataFrame을 미리 테이블로 복사하지 않고 SQL에서 참조합니다. 열의 타입과 물리적 표현에 따라 읽는 중 값 변환이 필요할 수 있습니다.

### Python에서 읽고 쓰는 경계 찾기

LAB 6-1의 `targets`는 도시별 목표액 네 건을 담은 pandas 객체입니다. `orders` 100만 건과 어디서 만나고, 어떤 결과가 Python에 돌아오는지 따라가 보세요.

| 단계 | 어떤 일이 일어나나요? | 확인 방법 |
| --- | --- | --- |
| 입력 연결 | replacement scan은 SQL에서 찾지 못한 이름을 Python 변수에서 찾습니다. `con.register('goals', targets)`로 이름을 명시할 수도 있습니다. | `con.unregister('goals')`로 등록을 해제하면 그 이름으로 조회할 수 있는지 확인합니다. |
| 엔진 안에서 처리 | DuckDB가 주문과 목표액을 도시로 조인하고 집계합니다. pandas·Arrow의 데이터 형식에 따라 버퍼를 공유하거나 변환합니다. | 조인 전 목표액이 도시별 한 건인지 확인하세요. 중복 키가 있으면 매출도 중복될 수 있습니다. |
| 결과 받기 | `.df()`와 `.to_arrow_table()`은 전체 결과를 받습니다. `.to_arrow_reader()`로 배치별 소비도 가능합니다. | 매출표는 네 행이고 별도 gold 고객 조회는 333행입니다. 입력 100만 행을 Python으로 옮길 필요가 없습니다. |
| 결과 보존 | `CREATE TABLE saved_goals AS SELECT * FROM goals`를 등록 해제 전에 실행하면 현재 DB에 값이 복사됩니다. | 파일 DB에서 연결을 닫고 다시 연 뒤 `saved_goals`를 조회합니다. |

**여러 행을 쓸 때**는 이미 표 형태인 입력을 `INSERT INTO … SELECT`로 한 번에 넘길 수 있습니다. 앱에서 한 행씩 도착하면 Appender가 모아서 보냅니다. 버퍼를 비우는 `flush`와 명시적 트랜잭션을 확정하는 `COMMIT`은 역할이 다릅니다. 다른 연결의 관측 시점은 [03강](03-transactions.md)과 같습니다.

**어디로 연결할까요?** Python·JDBC·ODBC는 응용 프로그램이 DuckDB를 호출하는 방법입니다. DuckDB가 다른 DB의 데이터를 읽게 하려면 [08강의 SQLite 연결과 분리](08-connectors.md)를 실습하세요. `unregister`와 `DETACH` 후에도 어떤 사본이 남는지 같은 원리로 설명할 수 있습니다.

[Python의 SQL 입력과 출력](https://duckdb.org/docs/2.0/clients/python/overview) · [Appender](https://duckdb.org/docs/current/data/appender)

## 4. 기능 한눈에

| 기능 | 코드 / 명령 |
| --- | --- |
| 연결 | `con = duckdb.connect("shop.duckdb")`, 읽기 전용 `read_only=True` |
| DataFrame 조회 | `con.sql("SELECT * FROM df_var").df()` |
| 파라미터 | `con.execute("SELECT * FROM orders WHERE city = ?", ["busan"]).fetchall()` |
| DataFrame을 테이블로 저장 | `con.execute("CREATE TABLE t AS FROM df_var")` |
| 논리 백업·복원 | `EXPORT DATABASE 'dir' (FORMAT parquet);` / `IMPORT DATABASE 'dir';` |
| 구버전 호환 파일 | `ATTACH 'x.duckdb' AS x (STORAGE_VERSION 'v1.5.0');` |
| 파일 버전 확인 | `SELECT database_name, tags FROM duckdb_databases();` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　Python에서 결과를 가져오는 방식 → 반환 형식과 소비한 행 수

1. **Skydive에 요청** “이 실습에서 ‘Python에서 결과를 가져오는 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** Bash에서 실습 파일을 준비한 뒤 DuckDB 입력창에서 쿼리를 하나씩 실행하세요. 입력 조건과 결과를 한 쌍씩 기록하세요. 첫 실습은 ‘LAB 6-1. pandas·Arrow와 주고받기’입니다.
3. **결과 확인** **반환 형식과 소비한 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** con.sql("SELECT ...")를 변수에 담아 두고 .df()를 두 번 호출하면 쿼리는 몇 번 실행될까요?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 14 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
cd "$DUCKDB_LAB" && ls pandas_arrow.py    # lab_up이 복사해 둔 스크립트
```

### LAB 6-1. pandas·Arrow와 주고받기

```bash
python3 pandas_arrow.py
```

예상 출력:

<!-- lab: expect -->
```text
      city      revenue       target    pct
0    seoul  12488110764  12000000000  104.1
1  incheon  12507548839  12400000000  100.9
2    daegu  12496981154  12500000000  100.0
3    busan  12501562921  12600000000   99.2

[('busan', 2504), ('daegu', 2451), ('incheon', 2454), ('seoul', 2447)]

arrow rows: 333 schema: ['customer_id', 'name', 'grade']

execute().fetchone(): (1000000,)
relation.fetchone(): Relations no longer have fetchone()
events: [(1, 'signup'), (2, 'login'), (3, 'purchase')]
after unregister: ['saved_goals']
saved goals: (4, 49500000000)
```

[pandas_arrow.py](../labs/pandas_arrow.py)에서 `targets`는 Python 변수로 조인됩니다. 마지막 실험은 별도 임시 DB에 `goals`를 등록한 뒤 `saved_goals`로 복사합니다. 등록을 해제하면 `SHOW TABLES`에 사본만 남습니다. 파일을 닫고 읽기 전용으로 다시 열어 네 도시의 목표액 합계 49,500,000,000을 검산합니다.

### 장애 훈련

각 사건마다 아래 표를 채웁니다. 양식은 [사건 보고서](../../../foundations/templates/incident-report.md)를 써도 됩니다.

| 항목 | 내용 |
| --- | --- |
| 증상 | 사용자가 본 오류·현상 |
| 확인한 것 | 명령과 결과 |
| 원인 | 한 문장 |
| 조치 | 명령 |
| 회복 확인 | 같은 입력으로 다시 실행한 결과 |

### LAB 6-2. 사건 1 — "DB가 안 열려요" (잠금)

<!-- lab: expect-fail -->
```bash
cd "$DUCKDB_LAB"
python3 -c "import duckdb, time; c = duckdb.connect('shop.duckdb'); time.sleep(600)" >/dev/null 2>&1 &   # 잊고 둔 스크립트
sleep 1
duckdb shop.duckdb -c "SELECT count(*) FROM orders"      # 증상
```

```bash
# 진단: 오류 메시지의 PID와 실제 프로세스
PID=$(duckdb shop.duckdb -c "SELECT 1" 2>&1 | grep -o 'PID [0-9]*' | cut -d' ' -f2)
ps -o pid,etime,cmd -p "$PID"
# 급한 조회는 읽기 전용으로? → 쓰기 프로세스가 있으면 이것도 실패
duckdb -readonly shop.duckdb -c "SELECT 1"
# 조치
kill "$PID"; sleep 1
duckdb shop.duckdb -c "SELECT count(*) FROM orders"      # 회복 확인
```

원인은 "다른 프로세스가 쓰기 모드로 열고 있음"입니다. 운영에서는 Jupyter 커널, cron 스크립트, 죽지 않은 웹 워커가 흔한 범인입니다. 강제 종료 후 남은 `.wal`은 다음에 열 때 자동으로 반영됩니다(03강).

### LAB 6-3. 사건 2 — "어제까지 되던 집계가 오늘 실패해요" (CSV 타입 변화)

```sql
COPY (SELECT order_id, amount::VARCHAR AS amount FROM orders LIMIT 5) TO 'daily_ok.csv' (HEADER);
COPY (SELECT * FROM (VALUES ('10', '500'), ('11', 'N/A'), ('12', '700')) t(order_id, amount))
  TO 'daily_bad.csv' (HEADER);

SELECT sum(amount) FROM 'daily_ok.csv';           -- 정상
```

<!-- lab: expect-fail -->
```sql
SELECT sum(amount) FROM 'daily_bad.csv';          -- 증상: 함수 타입 오류
```

```sql
-- 진단: 추측된 타입 비교
DESCRIBE SELECT * FROM 'daily_ok.csv';
DESCRIBE SELECT * FROM 'daily_bad.csv';           -- amount가 VARCHAR

-- 조치: 타입 고정 + 잘못된 행 격리
SELECT sum(amount) FROM read_csv('daily_bad.csv',
    columns = {'order_id': 'INT', 'amount': 'INT'}, store_rejects = true);
SELECT line, column_name, csv_line FROM reject_errors;
```

회복 확인: 합계 1200(500 + 700), `reject_errors`에 `N/A` 줄 하나.

### LAB 6-4. 사건 3 — "큰 집계에서 Out of Memory" (메모리)

<!-- lab: expect-fail -->
```sql
-- 증상 재현: 임시 저장을 명시적으로 끔 + 작은 한도
SET temp_directory = '';
SET memory_limit = '100MB';
SELECT k, sum(amount) AS s FROM (SELECT order_id + i * 1000000 AS k, amount FROM orders, range(10) r(i))
GROUP BY k ORDER BY s DESC LIMIT 3;
```

조치는 CLI를 새로 열어 오류 메시지의 해결책 순서대로 적용합니다.

```sql
SET temp_directory = 'shop.duckdb.tmp';   -- 1) spill 허용
SET memory_limit = '100MB';
SET threads = 2;                          -- 2) 스레드 줄이기
SET preserve_insertion_order = false;     -- 3) 순서 보존 끄기
SELECT k, sum(amount) AS s FROM (SELECT order_id + i * 1000000 AS k, amount FROM orders, range(10) r(i))
GROUP BY k ORDER BY s DESC LIMIT 3;       -- 회복 확인: 3행 반환
```

### LAB 6-5. 사건 4 — "다른 서버에서 파일이 안 열려요" (버전 호환)

다른 팀이 아직 DuckDB 1.5를 쓴다고 가정합니다.

```sql
SELECT database_name, tags FROM duckdb_databases() WHERE NOT internal;
```

`shop`의 `storage_version=v2.0.0+`는 **1.5 이하에서 열 수 없다**는 뜻입니다. 공유용 파일은 호환 버전으로 따로 만듭니다.

```sql
ATTACH 'shared_v15.duckdb' AS shared (STORAGE_VERSION 'v1.5.0');
CREATE OR REPLACE TABLE shared.customers AS FROM customers;
SELECT database_name, tags FROM duckdb_databases() WHERE database_name = 'shared';
DETACH shared;
```

`storage_version=v1.5.0+`로 만들어진 것을 확인합니다. 버전과 상관없이 주고받으려면 Parquet가 가장 안전합니다.

### LAB 6-6. 사건 5 — "실수로 테이블을 지웠어요" (백업·복원)

```sql
EXPORT DATABASE 'backup_today' (FORMAT parquet);
```

```bash
ls "$DUCKDB_LAB/backup_today"      # schema.sql, load.sql, 테이블별 .parquet
head -5 "$DUCKDB_LAB/backup_today/schema.sql"
```

```sql
DROP TABLE customers;                              -- 사고
```

`.exit`로 CLI를 닫고 bash에서 복원합니다.

```bash
cd "$DUCKDB_LAB"
rm -f restored.duckdb
duckdb restored.duckdb -c "IMPORT DATABASE 'backup_today'; SELECT count(*) FROM customers; SELECT count(*) FROM orders;"
# 필요한 테이블만 원래 DB로 되돌리기
duckdb shop.duckdb -c "CREATE TABLE customers AS FROM read_parquet('backup_today/customers.parquet'); SELECT count(*) FROM customers;"
```

예상 출력:

<!-- lab: expect -->
```text
┌──────────────┐
│ count_star() │
│    int64     │
├──────────────┤
│         1000 │
└──────────────┘
┌──────────────┐
│ count_star() │
│    int64     │
├──────────────┤
│      1000000 │
└──────────────┘
┌──────────────┐
│ count_star() │
│    int64     │
├──────────────┤
│         1000 │
└──────────────┘
```

회복 확인: `customers` 1,000행, `orders` 1,000,000행이 백업과 일치. 파일 복사 백업(`cp shop.duckdb`)은 **모든 프로세스를 닫은 뒤**에만 안전합니다.

### LAB 6-7. 사건 6 — "날짜 조회가 느려요" (정렬, 선택)

날짜를 기준으로 정렬한 사본에서 읽는 행 그룹 수가 줄어드는지 확인합니다. 실행 계획에서 `Row Groups Scanned`를 비교하세요.

같은 `shop.duckdb`에서 실행합니다. 정렬 비용과 조회 비용을 섞지 않도록 테이블을 만든 뒤 두 조회만 비교합니다.

```sql
CREATE TABLE lab67_sorted AS SELECT * FROM orders ORDER BY order_date;
CHECKPOINT;
EXPLAIN ANALYZE SELECT sum(amount) FROM orders WHERE order_date >= DATE '2025-06-01';
EXPLAIN ANALYZE SELECT sum(amount) FROM lab67_sorted WHERE order_date >= DATE '2025-06-01';
WITH a AS (
  SELECT count(*) n, sum(amount) s FROM orders WHERE order_date >= DATE '2025-06-01'
), b AS (
  SELECT count(*) n, sum(amount) s FROM lab67_sorted WHERE order_date >= DATE '2025-06-01'
)
SELECT a.n > 0 AND a.n = b.n AND a.s = b.s AS same_result FROM a, b;
DROP TABLE lab67_sorted;
```

`same_result`가 참일 때만 결과를 비교하세요. 필터를 `2024-01-01`로 바꿔 다시 실행하면 거의 모든 행이 필요합니다. 이때도 정렬 효과가 남는지 확인하세요. 스캔 수가 표시되지 않는 버전에서는 [01강의 통계 조회](01-storage.md)로 날짜 범위를 대조합니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 웹 서버 워커 여러 개 | 잠금 오류 | 한 프로세스가 소유, 또는 Quack 서버(03강) |
| 연결 하나를 여러 스레드가 공유 (2.0) | `ResourceInUseException` | 스레드마다 `con.cursor()` |
| 결과를 pandas로 크게 받기 | DuckDB 한도 밖에서 메모리 폭증 | SQL에서 줄인 뒤 받기, Arrow 배치로 받기(`to_arrow_reader()`) |
| replacement scan은 변수 이름 의존 | 같은 이름의 테이블이 있으면 테이블이 우선 | 헷갈리면 `con.register('name', df)`로 명시 |
| `EXPORT DATABASE`는 시점 백업 | 이후 변경은 포함 안 됨 | 주기적으로 실행, 또는 원본 Parquet를 보존 |
| 2.0 파일은 1.5 이하에서 못 읽음 | 다른 팀·서버에서 열기 실패 | `STORAGE_VERSION 'v1.5.0'`, 또는 Parquet로 공유 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `Could not set lock on file` | 오류 속 PID, `ps -p <PID> -o pid,etime,cmd` |
| `No function matches ... sum(VARCHAR)` | `DESCRIBE`로 열 타입, CSV 추측 결과 |
| `Out of Memory Error` | `temp_directory`, `threads`, `preserve_insertion_order`, `memory_limit` |
| `Serialization Error` / 파일 버전 오류 | `duckdb_databases()`의 `storage_version`, 상대 DuckDB 버전 |
| `AttributeError: Relations no longer have fetchone()` | 2.0 API 변경 → `con.execute(...).fetchone()` |
| `ResourceInUseException` | 다 읽지 않은 결과, 스레드 간 연결 공유 |

## 확인 문제

1. `con.sql("SELECT ...")`를 변수에 담아 두고 `.df()`를 두 번 호출하면 쿼리는 몇 번 실행될까요?
2. 1.5를 쓰는 팀에 매일 데이터를 넘겨야 합니다. 가장 버전 문제가 적은 방법은?
3. 운영 중인 DB를 `cp`로 복사했더니 최근 데이터가 빠졌습니다. 이유는?

<details><summary>답 보기</summary>

1. 두 번입니다. Relation은 결과를 보관하지 않고 읽을 때마다 다시 실행합니다. 한 번만 계산하려면 `.df()` 결과를 변수에 담거나 `rel.materialize()`를 씁니다.
2. Parquet 파일로 내보내 넘깁니다. `.duckdb` 파일이 꼭 필요하면 `STORAGE_VERSION 'v1.5.0'`으로 만든 파일을 씁니다.
3. 최근 커밋은 아직 `.wal`에만 있고 본 파일에 체크포인트되지 않았기 때문입니다. 프로세스를 닫거나 `CHECKPOINT` 후 복사하고, 평소에는 `EXPORT DATABASE`를 씁니다.

</details>

---

[← 05 메모리·대용량](05-memory.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [코스 개요](../README.md) · [다음 07 파일 세대 →](07-objects-and-files.md)

다음 강의는 [파일을 하나 더 썼더니 매출이 왜 늘었을까?](07-objects-and-files.md)입니다.
