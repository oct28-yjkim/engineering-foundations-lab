# 00. DuckDB 전체 구조와 첫 쿼리 — 서버 없이 도는 분석 DB

[코스 개요](../README.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [다음: 01 저장 구조 →](01-storage.md)

주문 내역을 파일로 받았다고 해 볼게요. 알고 싶은 건 한 가지입니다. **어느 도시에서 매출이 가장 많이 났을까요?** 주문 한 줄에 도시와 결제 금액이 적혀 있으니, 같은 도시끼리 모아서 금액을 더하면 됩니다.

그런데 파일에 담긴 주문이 100만 건입니다. 계산법은 그대로인데, 결과 네 줄을 보려고 이 파일을 어디에 올리고 어떻게 불러와야 할지부터 고민하게 됩니다. 이럴 때 DuckDB를 쓰면 내 컴퓨터에서 파일을 열고 바로 질문할 수 있습니다. 계산을 맡을 데이터베이스 서버를 따로 설치하거나 계정을 만들 필요도 없습니다.

[실습 준비](../labs/README.md)를 마치면 `shop.duckdb`라는 파일이 생깁니다. 먼저 그 안의 주문 표에서 도시별 매출을 구해 봅시다. 그다음 부산 주문 1,000건만 따로 꺼내 `busan.csv`로 저장합니다. 이 파일에는 정말로 주문 1,000건이 담겼을까요? 표에서 주문을 셀 때와 파일에서 셀 때 SQL 문장에서 **`FROM` 다음에 적힌 이름**이 어떻게 달라지는지 비교해 보세요.

[용어 사전](../glossary.md) · [공식 문서](https://duckdb.org/docs/2.0/)

이 강의를 마치면:

- DuckDB가 PostgreSQL·MySQL 같은 서버형 DB, SQLite 같은 임베디드 OLTP DB와 어디가 다른지 설명합니다.
- 쿼리 한 줄이 DuckDB 안에서 어떤 단계를 거치는지 그림으로 그립니다.
- CLI로 DB 파일을 만들고, 테이블과 CSV 파일을 SQL로 조회합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| In-process (임베디드) | 계산기 앱이 엑셀 안에 들어 있음 | 별도 서버를 띄울 필요 없이 DuckDB 엔진이 명령줄 도구나 Python 프로그램 안에서 실행되는 방식 |
| OLAP | 월말 결산 | 많은 행을 훑어서 합계·평균을 내는 분석 작업. 반대는 OLTP(주문 한 건 넣기·고치기) |
| 열 지향(Columnar) | 엑셀에서 열 하나만 골라 읽기 | 같은 열 값끼리 모아 저장해서 필요한 열만 읽음 |
| 데이터베이스 파일 | 엑셀 파일 하나 | `.duckdb` 파일 하나에 테이블·인덱스·메타데이터가 모두 들어감 |
| In-memory DB | 저장 안 한 새 문서 | 파일 없이 열면 프로그램을 끄는 순간 사라짐 |
| Extension | 브라우저 확장 | Parquet, JSON, S3(httpfs), PostgreSQL 연결 같은 기능을 필요할 때 로드 |

## 2. 구조

**그림 0-1. 물리 구조: 내 프로세스 안 DuckDB 계층과 파일**

```mermaid
flowchart LR
    subgraph P["내 프로세스 (duckdb CLI 또는 python)"]
        API["클라이언트 API<br/>CLI · Python · JDBC"] --> PARSER["Parser<br/>SQL → 구문 트리"]
        PARSER --> BINDER["Binder<br/>테이블·열 이름 확인"]
        BINDER --> OPT["Optimizer<br/>필터 내리기·조인 순서"]
        OPT --> EXEC["Execution<br/>벡터 단위 파이프라인 · 멀티스레드"]
        EXEC <--> BM["Buffer Manager<br/>메모리 한도 · 디스크 spill"]
    end
    BM <--> DBF[("shop.duckdb<br/>+ shop.duckdb.wal")]
    EXEC <--> EXT[("CSV · Parquet · JSON<br/>S3 · 다른 DB")]
```

**그림 0-2. 논리 구조: 연결에서 보이는 카탈로그·스키마·테이블**

```mermaid
flowchart LR
    CON["연결"] --> CAT1["카탈로그 shop<br/>shop.duckdb 파일"]
    CON --> CAT2["카탈로그 temp<br/>임시 테이블"]
    CON --> CAT3["ATTACH한 다른 DB<br/>예: scratch"]
    CAT1 --> S1["스키마 main"]
    S1 --> T1["테이블 orders · customers"]
    S1 --> V1["뷰 · 매크로 · 시퀀스"]
    CON -. "FROM 'x.parquet'<br/>테이블 없이 바로 조회" .-> F["외부 파일"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CON proc
    class CAT1,CAT2,CAT3,S1 ctrl
    class T1,V1 store
    class F ext
```

| 구성 | 하는 일 | 확인 방법 |
| --- | --- | --- |
| Parser·Binder | SQL 문법 해석, 이름을 실제 테이블·열·타입에 연결 | 오타가 있으면 `Binder Error` |
| Optimizer | 필요 없는 열 빼기, 필터를 스캔까지 내리기, 조인 순서 결정 | `EXPLAIN` |
| Execution | 최대 2,048행 묶음(vector)으로 연산, 가용 스레드에 작업 분배 | `EXPLAIN ANALYZE` |
| Buffer Manager | 메모리 한도 안에서 블록을 올리고 내림, 넘치면 임시 파일로 | `duckdb_memory()`, `memory_limit` |
| Storage | 단일 파일 + 변경 기록(WAL) | `PRAGMA database_size` |

내장 모드에서는 **같은 프로세스 안에서 엔진에 연결**합니다. 네트워크 서버를 띄울 필요가 없습니다. 한 프로세스에서 여러 연결을 열고 각각 트랜잭션을 시작할 수 있습니다. 같은 파일을 쓰기 모드로 여는 프로세스는 한 번에 하나입니다(03강에서 실험).

### 다른 DB와 비교

| | DuckDB | SQLite | PostgreSQL | ClickHouse |
| --- | --- | --- | --- | --- |
| 실행 형태 | 내 프로세스 안 | 내 프로세스 안 | 별도 서버 | 별도 서버 |
| 잘하는 일 | 분석(OLAP) | 작은 트랜잭션(OLTP) | 범용 OLTP | 대규모 분석, 여러 노드 |
| 저장 | 열 지향 단일 파일 | 행 지향 단일 파일 | 행 지향(heap) 디렉터리 | 열 지향 part 디렉터리 |
| 동시 쓰기 | 한 프로세스 안에서 여러 스레드 | 한 번에 하나 | 많은 세션 | 많은 세션 |
| 파일 직접 조회 | CSV·Parquet·JSON을 테이블처럼 | 확장 필요 | `COPY`/FDW 필요 | table function |

## 3. 동작 흐름: `SELECT city, sum(amount) FROM orders GROUP BY city`

**그림 0-3. 동작 흐름: `SELECT city, sum(amount) FROM orders GROUP BY city`**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자 (CLI)
    participant P as Parser·Binder
    participant O as Optimizer
    participant E as 실행 스레드들
    participant B as Buffer Manager
    participant F as shop.duckdb
    U->>P: SQL 문자열
    P->>O: 논리 계획 (orders 테이블, city·amount 열)
    O->>E: 물리 계획: Scan(city, amount) → Hash Group By
    loop 스레드마다 row group 하나씩
        E->>B: city·amount 열 블록 요청
        B->>F: 필요한 블록만 읽기 (다른 열은 안 읽음)
        B-->>E: 필요한 열의 vector(최대 2,048행)
        E->>E: 스레드별 부분 합계
    end
    E->>E: 부분 합계 합치기
    E-->>U: 결과 4행
```

- 3단계에서 **필요한 열 두 개만** 계획에 남습니다. 나머지 열(order_id, order_date 등)은 디스크에서 읽지도 않습니다.
- 스캔과 부분 집계는 여러 스레드가 나눠 맡습니다. 동시에 처리할 구간이 얼마나 남았는지와 `threads` 설정에 따라 실제 병렬도가 달라집니다.

### 같은 SQL에서 읽기와 쓰기는 어디서 갈릴까요?

[브라우저의 집계 실습](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#group)에서 **데이터 준비 SQL**과 **실행할 SQL**을 나란히 봅니다. 앞에서 만든 표를 뒤에서 읽습니다. 어떤 단계에서 새 데이터가 생길까요?

1. **이름 확인**. 파서는 SQL의 구조를 읽고 바인더는 `orders`를 실제 표에 연결합니다. `city`와 `amount`가 있는지, 금액을 더할 수 있는 타입인지 확인합니다. 열 이름이 틀렸다면 행을 읽기 전에 여기서 실패합니다.
2. **계획 만들기**. 옵티마이저가 필요한 열을 추리고 물리 계획에서 스캔과 집계 방법을 정합니다. 도시별 합계에는 주문 번호가 필요 없습니다.
3. **읽고 계산하기**. 스캔이 열별 값 묶음을 넘깁니다. 집계 연산자는 도시를 키로 삼아 누적합을 갱신합니다. 서울의 세 값 120, 200, 90이 한 결과 410으로 합쳐집니다.
4. **결과 보내기**. 마지막 명령이 결과의 목적지를 정합니다. 조회 결과를 화면에 표시하는 것과 다음 쿼리에서 쓸 표를 저장하는 것은 별개의 단계입니다.

| 명령의 모양 | 어디서 읽나요? | 실행 뒤 어디서 찾나요? |
| --- | --- | --- |
| `SELECT … FROM read_csv('orders.csv')` | CSV를 해석해 읽습니다. | 호출한 프로그램의 결과에서 봅니다. |
| `CREATE TABLE orders AS SELECT …` | SELECT가 만든 행을 받습니다. | 현재 DB의 `orders`에 독립된 값이 생깁니다. |
| `COPY orders TO 'out.parquet' (FORMAT PARQUET)` | 실행 시점의 표를 읽습니다. | 출력 파일을 별도로 열어 봅니다. |

브라우저에서는 실행할 때마다 같은 여섯 주문으로 시작합니다. 이 강의의 로컬 LAB에서는 `shop.duckdb`를 닫았다가 같은 경로로 다시 열어 영속성까지 확인합니다. [08강](08-connectors.md)에서는 원본 파일과 사본의 값이 언제 달라지는지 실험합니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| DB 파일 열기 (없으면 생성) | `duckdb shop.duckdb` |
| 메모리 DB | `duckdb` (파일 이름 없이) |
| 파일 바로 조회 | `SELECT * FROM 'data.csv';`, `FROM 'data.parquet';` |
| 테이블 목록·구조 | `SHOW TABLES;`, `DESCRIBE orders;` |
| 요약 통계 | `SUMMARIZE orders;` |
| 결과를 파일로 | `COPY (SELECT ...) TO 'out.parquet' (FORMAT parquet);` |
| 다른 DB 파일 붙이기 | `ATTACH 'other.duckdb' AS other;` |
| CLI 명령 | `.tables`, `.timer on`, `.mode line`, `.exit` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 같은 도시의 주문을 묶으면 결과 한 줄의 단위가 주문 한 건에서 도시 하나로 바뀝니다.

1. **Skydive에 요청** “주문 100만 행이 네 줄로 줄어든 이유는 무엇일까요? 우선 비교할 두 조건만 화면에서 짚고 내 예측을 기다려 줘.”
2. **직접 실습** 아래 준비 절차를 마치고 첫 결과를 확인하세요. LAB 0-2에서 도시별 건수와 합계를 확인하세요. LAB 0-3에서 부산 1,000건을 CSV에 저장해 다시 셉니다. LAB 0-5에서 GROUP BY를 뺐다가 복구합니다.
3. **결과 확인** 도시 4개에 각각 250,000건으로 합계 100만 건입니다. 부산 CSV는 1,000건입니다. 잘못된 쿼리에서 Binder 오류가 발생하고 그룹을 지정하면 4행으로 회복됩니다. Skydive에 판단의 근거가 된 줄을 짚어 달라고 하세요.

**마무리 질문** 실행마다 매출액이 달라져도 데이터가 빠지지 않았는지 어떻게 검증할 수 있을까요?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 5 / 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

모든 LAB은 Ubuntu 또는 Amazon Linux의 bash에서 실행합니다. 설치가 아직이면 [LAB 환경 준비](../labs/README.md)를 먼저 끝냅니다.

<!-- lab: skip reason="러너는 env.sh와 lab_up을 미리 실행" -->
```bash
cd ~/engineering-foundations-lab          # 저장소를 받은 곳
source databases/duckdb/labs/env.sh       # DUCKDB_LAB=~/duckdb-lab, lab_up/lab_check/lab_down
lab_up                                    # ~/duckdb-lab에 shop.duckdb 생성(주문 100만 건, 고객 1,000명, 수 초)
cd "$DUCKDB_LAB"
```

<!-- lab: skip reason="대화형 CLI" -->
```bash
duckdb shop.duckdb                        # 이후 SQL 블록은 이 프롬프트(D)에 붙여 넣기
```

### LAB 0-1. 무엇이 만들어졌나

```sql
SHOW TABLES;
DESCRIBE orders;
SELECT * FROM orders LIMIT 5;
SUMMARIZE orders;
```

예상 출력(앞부분):

<!-- lab: expect -->
```text
┌───────────┐
│   name    │
│  varchar  │
├───────────┤
│ customers │
│ orders    │
└───────────┘
┌─────────────────────┐
│       orders        │
│                     │
│ order_id    bigint  │
│ customer_id bigint  │
│ order_date  date    │
│ city        varchar │
│ amount      integer │
└─────────────────────┘
...
```

`SUMMARIZE`는 열마다 최솟값·최댓값·고유값 추정·NULL 비율을 한 번에 보여 줍니다. 처음 보는 데이터의 모양을 파악할 때 가장 먼저 씁니다.

### LAB 0-2. 첫 집계와 실행 시간

도시별 매출을 비교하려면 주문을 도시별로 모으고, 각 묶음에서 금액을 더하면 됩니다. 첫 쿼리를 읽을 때는 가운데 있는 `FROM orders`(주문에서)와 `GROUP BY city`(도시별로 묶어)를 먼저 보세요. 맨 위의 `count(*)`는 각 묶음에 들어간 주문 수를, `sum(amount)`는 그 주문들의 합계를 구합니다.

```text
.timer on
```

`.`으로 시작하는 줄은 SQL이 아니라 CLI 명령입니다. 이후 쿼리마다 실행 시간이 표시됩니다.

```sql
SELECT city, count(*) AS orders, sum(amount) AS revenue
FROM orders
GROUP BY city
ORDER BY revenue DESC;

SELECT c.grade, count(*) AS orders, round(avg(o.amount)) AS avg_amount
FROM orders o JOIN customers c USING (customer_id)
GROUP BY c.grade
ORDER BY c.grade;
```

첫 결과는 도시가 네 곳이라 **4행**입니다. 매출이 큰 순으로 정렬했으니 첫 줄의 `city`가 맨 처음 궁금했던 답입니다. 주문 수가 가장 많은 도시도 같은 곳인가요? 주문 한 건당 금액이 다르니 두 순위가 꼭 같을 필요는 없습니다.

두 번째 쿼리에서는 주문에 고객 정보를 붙인 뒤 등급별로 묶습니다. 등급이 세 가지라 결과는 **3행**입니다. 두 쿼리 모두 `Run Time`에서 걸린 시간을 확인할 수 있습니다. 수치는 컴퓨터마다 달라집니다.

### LAB 0-3. 파일을 테이블처럼

```sql
COPY (SELECT * FROM orders WHERE city = 'busan' LIMIT 1000) TO 'busan.csv';
COPY (SELECT * FROM orders) TO 'orders.parquet' (FORMAT parquet);

SELECT count(*), min(order_date), max(order_date) FROM 'busan.csv';
SELECT city, count(*) FROM 'orders.parquet' GROUP BY city ORDER BY city;
```

```bash
ls -lh "$DUCKDB_LAB"      # 다른 터미널에서: shop.duckdb, busan.csv, orders.parquet 크기 비교
```

방금 `FROM orders`라고 썼던 자리에 이번에는 `FROM 'busan.csv'`라고 썼습니다. `count(*)`가 1,000이면 앞에서 골라 내보낸 주문 수와 맞습니다. 파일을 따로 등록하는 명령은 없었죠. DuckDB가 CSV의 일부를 읽고 열 이름과 자료형을 추론해 바로 계산한 겁니다.

여기서 구한 첫날과 마지막 날은 **파일 안에 담긴 1,000건의 범위**입니다. 부산 전체 주문에서 가장 오래된 주문을 고른다는 조건은 없으니, 두 날짜를 부산의 전체 영업 기간으로 해석할 수는 없습니다. 파일을 읽을 때 생기는 다른 함정은 [04강](04-external-data.md)에서 다룹니다.

### LAB 0-4. 메모리 DB와 파일 DB의 차이

```sql
ATTACH ':memory:' AS scratch;
CREATE TABLE scratch.tmp AS SELECT 42 AS answer;
SELECT * FROM scratch.tmp;
SHOW DATABASES;
```

CLI를 끄고(`.exit`) 다시 `duckdb shop.duckdb`로 열면 `orders`는 남아 있지만 `scratch.tmp`는 사라졌습니다.

### LAB 0-5. 일부러 틀려 보기

<!-- lab: expect-fail -->
```sql
SELECT citty FROM orders;
```

예상 출력:

<!-- lab: expect -->
```text
Binder Error: Referenced column "citty" not found in FROM clause!
Candidate bindings: "city", "customer_id"

LINE 1: SELECT citty FROM orders;
               ^^^^^
```

<!-- lab: expect-fail -->
```sql
SELECT city, sum(amount) FROM orders;
```

예상 출력:

<!-- lab: expect -->
```text
Binder Error: column "city" must appear in the GROUP BY clause or must be part of an aggregate function.
Either add it to the GROUP BY list, or use ANY_VALUE("city") if the exact value of "city" is not important.

LINE 1: SELECT city, sum(amount) FROM orders;
               ^^^^
```

첫 번째는 `Binder Error: Referenced column "citty" not found` 와 비슷한 후보(`city`)를 알려 줍니다. 두 번째는 `GROUP BY` 없이 일반 열과 집계를 섞어서 생기는 오류입니다. `GROUP BY ALL`을 붙이면 집계가 아닌 열을 자동으로 묶습니다.

```sql
SELECT city, sum(amount) FROM orders GROUP BY ALL ORDER BY city;
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 쓰기 프로세스는 파일당 하나 | 두 번째 프로세스가 같은 파일을 열면 `Could not set lock on file` | 한 프로세스에서 여러 스레드로 쓰기, 또는 2.0의 Quack 서버 모드(03강) |
| OLTP용이 아님 | 한 행씩 수만 번 `INSERT`하면 느림 | 묶어서 넣기(`INSERT ... SELECT`, `COPY`, Appender) |
| 메모리 DB는 휘발성 | 프로세스가 끝나면 데이터 소실 | 남길 데이터는 파일 DB나 Parquet로 |
| 파일 형식 호환 | 2.0이 만든 파일은 1.5 이하에서 못 엶 | 섞어 써야 하면 `storage_compatibility_version` 지정(06강) |
| 사용자·권한 개념 없음 | 파일을 읽을 수 있으면 모든 데이터를 읽음 | OS 파일 권한으로 보호 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `duckdb: command not found` | 설치 경로(`~/.duckdb/cli/latest`)가 PATH에 있는지, 새 셸을 열었는지 |
| `Could not set lock on file` | 같은 파일을 연 다른 CLI·Python 프로세스(`ps aux | grep duckdb`) |
| `Catalog Error: Table ... does not exist` | 다른 파일을 열지 않았는지(`PRAGMA database_list;`), setup.sql 실행 여부 |
| 결과 한글이 깨짐 | 터미널 인코딩이 UTF-8인지(`locale`) |

## 확인 문제

1. DuckDB를 "설치"했는데 실행 중인 서버 프로세스가 없습니다. 정상인가요?
2. 열 10개짜리 테이블에서 열 2개만 집계할 때, 행 지향 DB보다 유리한 이유는?
3. 같은 `shop.duckdb`를 터미널 두 개에서 동시에 열면 어떻게 될까요?

<details><summary>답 보기</summary>

1. 정상입니다. DuckDB는 CLI·Python 같은 내 프로세스 안에서 도는 라이브러리라서, 쿼리를 실행하는 동안만 그 프로세스가 엔진 역할을 합니다.
2. 같은 열 값이 붙어 있어서 필요한 2개 열의 블록만 읽고, 비슷한 값끼리 모여 압축도 잘 됩니다. 행 지향은 행 전체를 읽은 뒤 열을 골라야 합니다.
3. 두 번째 프로세스는 잠금 오류로 열지 못합니다. 둘 다 `-readonly`로 열면 함께 읽을 수 있습니다(03강).

</details>

---

[코스 개요](../README.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [다음: 01 저장 구조 →](01-storage.md)
