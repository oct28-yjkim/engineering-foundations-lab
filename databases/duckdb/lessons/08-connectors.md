# 08. 커넥터를 쓰면 데이터는 어디에 남을까?

[← 07 파일 세대](07-objects-and-files.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [실습 준비](../labs/README.md) · [브라우저에서 시작](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#files)

주문 CSV의 합계가 680입니다. DuckDB로 불러와 한 주문의 금액을 50 올렸습니다. 동료가 원본 CSV를 열면 680일까요, 730일까요? 답은 **어떤 객체를 읽었고, 어디에 썼는가**에 달려 있습니다.

이번 강의에서는 주문 여섯 건으로 파일 조회, 데이터 복사, 데이터베이스 연결을 구분합니다. 마지막에는 SQLite의 고객 등급을 주문과 조인해 DuckDB에 결과를 저장하고 외부 연결을 끊어 봅니다.

## 1. 쉬운 말로 먼저

| 구분 | 누가 누구에게 요청하나요? | 데이터가 남는 곳 |
| --- | --- | --- |
| 클라이언트 | Python, JDBC, ODBC, 브라우저의 JS가 DuckDB에 SQL을 보냅니다. | 연결을 메모리로 열었는지 파일로 열었는지에 따라 달라집니다. |
| 파일 리더 | `read_csv`, `read_parquet`, `read_json`이 파일의 값을 SQL 열로 읽습니다. | 원본 파일입니다. 조회만으로 DuckDB에 영구 테이블이 생기지 않습니다. |
| 파일시스템 | 로컬 파일시스템이나 `httpfs`가 리더에 필요한 바이트를 공급합니다. | 경로 또는 URL이 가리키는 저장소입니다. |
| 외부 DB 연결 | `ATTACH`에 DB 종류를 지정합니다. SQLite·PostgreSQL·MySQL은 각 확장이 연결을 담당합니다. | 연결한 DB의 표는 그 DB에 남습니다. `READ_ONLY`로 쓰기를 막을 수 있습니다. |
| 적재와 내보내기 | `CREATE TABLE … AS SELECT`(CTAS), `INSERT INTO … SELECT`, `COPY`가 값을 옮깁니다. | CTAS와 INSERT는 지정한 테이블, `COPY … TO`는 지정한 출력 파일입니다. |

## 2. 구조

**그림 8-1. 물리 구조: 엔진과 파일의 위치**

```mermaid
flowchart LR
    A["Python 또는 CLI"] --> D["내 프로세스의 DuckDB"]
    D --> F["주문 CSV"]
    D --> S["SQLite 확장"]
    S --> M["members.sqlite"]
    D --> L["local.duckdb"]
    D --> P["내보낸 Parquet"]
```

**그림 8-2. 논리 구조: 조인과 결과 저장**

```mermaid
flowchart LR
    R["read_csv"] --> T["CTAS로 만든 orders"]
    C["crm.members"] --> J["customer_id로 조인"]
    T --> J
    J --> G["등급별 집계"]
    G --> V["뷰로 정의하면 조회할 때 원본 필요"]
    G --> B["테이블에 저장하면 사본 유지"]
```

커넥터를 고를 때 먼저 **누가 쿼리를 실행하는지** 정하세요. 예를 들어 Java에서 JDBC로 DuckDB를 열고, 그 DuckDB에서 PostgreSQL 확장으로 주문을 읽을 수 있습니다. JDBC는 애플리케이션과 DuckDB를 잇고, PostgreSQL 확장은 DuckDB와 원본 DB를 잇습니다.

## 3. 동작 흐름

**그림 8-3. 동작 흐름: SQLite와 로컬 테이블을 조인한 결과가 남는 과정**

```mermaid
sequenceDiagram
    participant P as Python
    participant D as DuckDB
    participant S as SQLite
    P->>D: ATTACH 'members.sqlite' AS crm (TYPE sqlite, READ_ONLY)
    P->>D: CREATE TABLE grade_sales AS SELECT ...
    D->>S: 고객 번호와 등급 조회
    S-->>D: 고객 3명
    D->>D: 주문 6건과 조인하고 등급별 합계 저장
    P->>D: DETACH crm
    P->>D: SELECT * FROM grade_sales
    D-->>P: basic 230, gold 450
```

1. **이름을 해석합니다.** `orders`는 현재 DuckDB의 표입니다. `crm.members`는 외부 DB에 등록된 표입니다. 별칭은 원본의 위치를 선택합니다.
2. **가져올 범위를 정합니다.** 필요한 열을 고르고 커넥터가 지원하는 필터를 원본 가까이 내립니다. 원격 DB에서는 지원 범위, 타입 변환, 통계에 따라 전송량이 달라집니다. `WHERE`가 있다고 원격 실행을 단정할 수 없습니다.
3. **키를 대조합니다.** 이 예제의 고객 번호는 유일합니다. 조인 전후에 주문이 6건인지 검사하면 누락이나 중복을 찾을 수 있습니다. 한 고객 번호에 등급이 두 개씩 붙으면 합계가 늘어날 수 있습니다.
4. **저장 위치를 확인합니다.** CTAS가 현재 DB에 두 행을 씁니다. `DETACH` 후 `crm.members`는 더 이상 조회할 수 없지만 `grade_sales`는 읽을 수 있습니다. 원본이 갱신되면 로컬 사본도 갱신할지 별도로 결정합니다.

## 4. 기능 한눈에

| 원하는 작업 | 선택할 연결과 명령 | 먼저 확인할 점 |
| --- | --- | --- |
| 같은 CSV를 한 번 분석 | `SELECT … FROM read_csv('orders.csv')` | 구분자, 헤더, 날짜·금액 타입을 확인합니다. |
| 대량 파일에서 몇 열만 반복 조회 | `read_parquet` 또는 DuckDB 테이블로 적재 | 계획에서 필요한 열, 조건과 읽은 파일 수를 봅니다. |
| 브라우저에 데이터 전달 | DuckDB-Wasm `registerFileText`, `registerFileBuffer` | 가상 파일 이름을 등록합니다. 브라우저와 CLI의 파일 경로는 별개입니다. |
| pandas·Arrow와 결합 | Python `con.register('src', obj)`, `con.unregister('src')` | 객체를 연결한 동안 조회할 수 있습니다. 사본이 필요하면 CTAS를 실행합니다. |
| 기존 DuckDB 파일의 표 읽기 | `ATTACH 'archive.duckdb' AS archive (READ_ONLY)` | `archive.saved`처럼 소속을 명시합니다. |
| SQLite·PostgreSQL·MySQL과 결합 | `ATTACH … AS crm (TYPE sqlite, READ_ONLY)` 등 | DB별 확장, 파일 접근 또는 네트워크 경로, 조회 권한이 필요합니다. |
| 다른 도구에서 SQL 호출 | [JDBC](https://duckdb.org/docs/2.0/clients/java) 또는 [ODBC](https://duckdb.org/docs/2.0/clients/odbc/overview) | 드라이버가 여는 DB 경로와 [프로세스 잠금](03-transactions.md)을 확인합니다. |

### 원격 DB라면 실행 계획에서 무엇을 찾을까요?

원본 DB로부터 표를 읽는 방식과, 원본 DB 자체에 SQL을 실행시켜 결과만 받는 방식이 있습니다. 예를 들어 PostgreSQL을 `pg`로 연결했다면 `pg.public.orders`를 읽는 쿼리에서 스캔에 어떤 열과 필터가 내려갔는지 봅니다. 원본에서 집계를 끝내려면 `postgres_query('pg', 'SELECT city, count(*) FROM orders GROUP BY city')`처럼 그 DB가 실행할 SQL을 명시할 수도 있습니다. 이때 내부 SQL은 PostgreSQL 문법을 따릅니다. 결과 행 수, 타입, 변환 비용을 대조하세요. 아래 실습에는 외부 서버나 계정이 필요 없습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 외부 원본을 읽는 경로와 데이터를 새로 저장하는 경로를 구분하고, 입력 조건에 따라 달라지는 실행 계획을 확인합니다.

1. **Skydive에 요청** “SQL에서 입력과 출력을 각각 짚어 줘. 내가 바뀔 파일과 그대로일 파일을 예측할 때까지 기다려 줘.”
2. **직접 실습** 브라우저의 커넥터 탭에서 내보내는 시점만 바꿔 두 번 실행합니다. 로컬에서는 아래 세 명령을 하나씩 실행하고 필요하면 SQLite 단계까지 진행하세요.
3. **결과 확인** “CSV와 DuckDB, 변경 전후 Parquet의 합계를 비교해 줘. 원본 연결을 끊은 뒤 남은 표를 근거로 사본을 만든 명령을 찾아 줘.”

**마무리 질문** 고객 등급이 바뀌면 언제부터 보고서에 새 값이 보이나요? 뷰와 테이블을 각각 설명해 보세요.

실행기 계획 · 출력 대조 3 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[브라우저 실습](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html)과 [로컬 검증 코드](../labs/connectors.py)가 같은 여섯 주문을 사용합니다. 00~06강의 100만 건 데이터와 구분하세요. [환경 준비](../labs/README.md) 후 새 스크립트를 받으려면 저장소 루트에서 `source databases/duckdb/labs/env.sh`와 `lab_up`을 실행하고 `cd "$DUCKDB_LAB"`으로 이동합니다. 각 명령은 임시 폴더를 새로 만들고 종료할 때 지웁니다.

| 주문 id | 고객 번호 | 도시 | 금액 | 고객 등급 |
| ---: | ---: | --- | ---: | --- |
| 1 | 1 | seoul | 120 | gold |
| 2 | 2 | busan | 80 | basic |
| 3 | 1 | seoul | 200 | gold |
| 4 | 3 | jeju | 40 | gold |
| 5 | 2 | busan | 150 | basic |
| 6 | 3 | seoul | 90 | gold |

### LAB 8-1. 그룹 키와 실제 연산자

[브라우저에서 집계](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#group)를 선택하고 도시 이름과 고객 번호로 각각 실행하세요. 둘 다 세 그룹입니다. 두 조건을 모두 실행하면 **두 조건의 실측값**이 나타납니다. **엔진은 어떻게 판단할까요?**에서 이유를 읽고 **실제 실행 계획 펼치기**에서 연산자 이름을 확인합니다. [02강](02-execution.md)의 키 범위와 해시 집계 설명을 대조합니다.

```bash
python3 connectors.py plans
```

<!-- lab: expect -->
```text
operator=Hash Group By
operator=Perfect Hash Group By
gold=[(1, 120), (3, 200), (4, 40), (6, 90)]
operator=Hash Join
top=[(3, 200), (5, 150)]
operator=Top N
```

2.0.1에서 도시명은 일반 해시, 고객 번호 1~3은 완전 해시 집계를 사용했습니다. `gold` 고객의 주문 네 건은 450입니다. 스크립트는 결과와 연산자 이름을 함께 검사합니다. 버전이 달라져 계획이 바뀌면 출력된 계획에서 먼저 연산자를 확인하세요.

### LAB 8-2. 쓰는 연결과 읽는 연결 분리하기

[쓰기 실습](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#write)에서 ROLLBACK을 먼저 실행한 뒤 COMMIT으로 바꿉니다. 각 줄의 숫자는 **변경한 A, 확정 전 B, 확정 또는 취소 뒤 B**가 읽은 1번 주문의 금액입니다.

```bash
python3 connectors.py writes
```

<!-- lab: expect -->
```text
ROLLBACK=(170, 120, 120)
COMMIT=(170, 120, 170)
reopened=730
```

B가 매번 새 쿼리를 열 때, 커밋 전에는 120만 보입니다. 로컬에서는 체크포인트 후 파일을 닫고 읽기 전용으로 다시 열어 전체 합계 730까지 검사합니다. 강제 종료는 [03강 LAB 3-4](03-transactions.md)에서 따로 실험합니다.

### LAB 8-3. 파일과 테이블의 값이 갈라지는 지점

[커넥터 실습](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#files)에서 변경 전 내보내기와 변경 후 내보내기를 비교하세요. 로컬 스크립트는 같은 실험에서 두 파일을 모두 보존해 각각 읽습니다.

```bash
python3 connectors.py files
```

<!-- lab: expect -->
```text
csv=(6, 680)
table=(6, 730)
before=(6, 680)
after=(6, 730)
reopened=730
```

한 파일당 행 수는 모두 6입니다. 원본 CSV와 먼저 쓴 Parquet는 680이고 테이블과 나중에 쓴 Parquet는 730입니다. 마지막에는 별도 DuckDB 파일에 저장한 사본을 분리한 뒤 읽기 전용으로 다시 연결합니다.

### LAB 8-4. SQLite를 읽기 전용으로 연결하고 결과만 저장하기

선택 실습입니다. 처음에 공식 SQLite 확장을 내려받을 인터넷 연결이 필요합니다. 강의의 DuckDB CLI와 Python 패키지는 같은 2.0.1 환경을 씁니다.

<!-- lab: skip reason="최초 1회 공식 SQLite 확장 다운로드 필요" -->
```bash
duckdb -no-agent -bail :memory: -c "INSTALL sqlite;"
python3 connectors.py sqlite
```

스크립트 안에서 진행하는 순서를 한 줄씩 확인하세요.

| 단계 | 실제 명령의 핵심 | 확인할 결과 |
| --- | --- | --- |
| 1 | Python `sqlite3`로 `members.sqlite` 생성 | 고객 번호를 기본 키로 사용해 세 사람을 넣습니다. |
| 2 | `LOAD sqlite` 후 `ATTACH 'members.sqlite' AS crm (TYPE sqlite, READ_ONLY)` | `crm.members`가 외부 표입니다. |
| 3 | `CREATE TABLE grade_sales AS SELECT grade, count(*), sum(amount) FROM orders JOIN crm.members USING (customer_id) GROUP BY grade` | 현재 DuckDB에 결과를 씁니다. |
| 4 | `DETACH crm` 후 `SELECT * FROM grade_sales ORDER BY grade` | `local_after_detach=[('basic', 2, 230), ('gold', 4, 450)]`가 나옵니다. |

기본 등급 두 건과 골드 네 건을 합치면 6건입니다. 두 금액을 더해 680이 되는지도 확인하세요.

## 6. 제약사항과 주의점

- 한 트랜잭션에서는 하나의 연결 대상 DB에만 씁니다. 두 DB에서 읽어 현재 DB에 쓰는 방식으로 적재 위치를 정하세요.
- `READ_ONLY`는 연결한 DB에 적용됩니다. 로컬 DB에 만든 사본과 외부 출력 파일은 따로 관리합니다.
- WASM의 파일 등록은 가상 파일 이름과 데이터의 연결입니다. 이 페이지를 새로 열면 초기화됩니다. 원격 URL을 읽으려면 브라우저의 CORS 정책도 충족해야 합니다.
- 웹 실습에 접속 문자열이나 운영 데이터를 넣지 마세요. SQLite 예제는 임시 합성 데이터만 사용합니다.

## 7. 문제 해결

| 증상 | 확인 순서 |
| --- | --- |
| `Table … does not exist` | `SHOW DATABASES`로 별칭 확인 → 원본 스키마·표 이름 확인 → 같은 연결에서 실행했는지 확인 |
| `sqlite` 로드 실패 | CLI와 Python의 `version()` 및 플랫폼 확인 → 다운로드 가능 여부 확인 → 같은 사용자 환경에서 설치 |
| 합계가 두 배로 증가 | 조인 전후 행 수와 `count(DISTINCT id)` 확인 → 고객 키 중복 확인 → [07강](07-objects-and-files.md)의 파일 세대 중복 확인 |
| 파일을 바꿨는데 표에 반영되지 않음 | 조회 대상이 파일을 읽는 뷰인지, CTAS가 만든 사본인지 구분한 뒤 갱신 시점 확인 |

## 확인 문제

1. 주문 CSV를 읽어 만든 테이블의 금액을 수정하면 어느 곳의 값이 바뀌나요?
2. `DETACH crm` 후에도 등급별 매출을 읽을 수 있었던 이유는 무엇인가요?
3. 도시명과 고객 번호의 그룹 수가 같은데 집계 연산자는 왜 달랐나요?

<details><summary>답 보기</summary>

1. 테이블만 바뀝니다. 이미 내보낸 파일은 다시 쓰기 전까지 그 시점의 값을 유지합니다.
2. CTAS로 결과를 현재 DB에 저장했습니다. 원본 표를 참조하는 뷰만 만들었다면 그 표를 다시 읽을 수 있어야 합니다.
3. 고객 번호는 작은 연속 정수 범위라 그룹의 위치를 바로 계산할 수 있습니다. 문자열 키는 이 예제에서 일반 해시 집계를 사용했습니다.

</details>

[ATTACH와 DETACH](https://duckdb.org/docs/2.0/sql/statements/attach) · [SQLite 확장](https://duckdb.org/docs/2.0/core_extensions/sqlite) · [PostgreSQL 확장](https://duckdb.org/docs/2.0/core_extensions/postgres) · [WASM 파일 등록](https://duckdb.org/docs/2.0/clients/wasm/data_ingestion)
