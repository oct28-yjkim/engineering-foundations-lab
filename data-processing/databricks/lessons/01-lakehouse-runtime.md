# 01. 런타임과 실행 계층 딥다이브 — 같은 SQL이 어디서 어떻게 실행되나

[← 00 Databricks 한눈에](00-overview-first-table.md) · [학습 순서](../learning-path.md) · [다음: 02 Delta 트랜잭션 →](02-delta-transactions.md)

[용어 사전](../glossary.md) · [공식 문서: 컴퓨트](https://docs.databricks.com/aws/en/compute/) · [DBR 18 릴리스 노트](https://docs.databricks.com/aws/en/release-notes/runtime/18)

<a id="d01"></a><a id="d02"></a>

같은 SQL을 두 곳에서 실행했는데 결과가 달라졌습니다. 우선 **런타임**을 비교합니다. Spark와 라이브러리 버전, 시간대, 숫자 처리 방식이 같은지 확인한 뒤 드라이버가 세운 계획을 워커가 어떻게 나눠 실행하는지 따라갑니다.

이 강의를 마치면:

- 클러스터·SQL 웨어하우스·서버리스 컴퓨트가 무엇이 같고 다른지 표로 설명합니다.
- 실행 지문(Spark·Delta 버전, ANSI, 시간대)을 SQL로 뽑아 기록합니다.
- `EXPLAIN` 물리 계획에서 스캔·조인·셔플(Exchange)을 찾고, 실행 후 읽은 파일 수를 확인합니다.
- 같은 입력이 설정에 따라 다른 결과(오류·NULL·다른 날짜)를 내는 경우를 재현합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Databricks Runtime(DBR) | 공장 표준 장비 세트 | Spark·Delta·Python·라이브러리를 고정한 실행 이미지. LTS는 3년 지원 |
| 드라이버(driver) | 작업 반장 | SQL을 받아 계획을 세우고 태스크를 나눠 주는 프로세스 |
| 워커·실행기(worker·executor) | 작업자 | 워커는 계산을 맡은 컴퓨터입니다. 그 안에서 실행기가 파일을 읽고 드라이버가 배정한 작업을 처리합니다. |
| 논리 계획(logical plan) | 무엇을 할지 적은 메모 | 테이블·필터·조인·집계를 나타낸 트리. 아직 실행 방법 없음 |
| 물리 계획(physical plan) | 실제 작업 지시서 | 조인 방식(브로드캐스트·정렬 병합), 스캔 방법이 정해진 트리 |
| 셔플(shuffle) | 작업자끼리 재료 주고받기 | 키별로 행을 다시 나눠 다른 워커로 보내는 단계. 계획에서 `Exchange` |
| AQE(Adaptive Query Execution) | 중간 점검 후 계획 수정 | 셔플 결과 크기를 보고 실행 중에 조인 방식·파티션 수를 바꿈 |
| Photon | 고속 전용 엔진 | Databricks의 C++ 벡터화 실행 엔진. 지원 안 되는 연산은 Spark로 되돌아감 |
| ANSI 모드 | 엄격한 문법 선생님 | 잘못된 형 변환·오버플로를 NULL 대신 오류로. Spark 4·DBR 17+ 기본 켬 |
| 실행 지문(fingerprint) | 실험 조건 기록표 | 런타임·컴퓨트 종류·설정·시간대 등 결과에 영향을 주는 값 묶음 |

## 2. 구조

**사용자와 실행 환경**

| 컴퓨트 종류 | 누가 쓰나 | 런타임 |
| --- | --- | --- |
| 범용 클러스터(all-purpose) | 사람이 노트북에서 대화형으로 | DBR 버전을 직접 고름 |
| 작업 클러스터(job) | 예약 작업 하나 | 작업 정의에 고정 |
| SQL 웨어하우스 | SQL 편집기·BI·대시보드 | 채널(current·preview)만 고름 |
| 서버리스 노트북·작업 | 노트북·작업 | 환경 버전(environment version) |

**시작 시간과 과금**

| 컴퓨트 종류 | 시작 시간 | 과금 |
| --- | --- | --- |
| 범용 클러스터(all-purpose) | 클래식 수 분 | 켜져 있는 동안 DBU + VM(클래식) |
| 작업 클러스터(job) | 작업마다 새로 | 작업 실행 시간만 |
| SQL 웨어하우스 | 서버리스 수 초 | 크기별 DBU/시간(2X-Small 4) |
| 서버리스 노트북·작업 | 수 초 | 사용량 DBU |

**그림 1-1. 물리 구조: 클러스터 한 개의 프로세스 배치**

```mermaid
flowchart TB
    CLIENT["노트북·SQL 편집기·Databricks Connect"]
    subgraph CL["클러스터 (같은 DBR 이미지)"]
        subgraph DVM["드라이버 VM"]
            DRV["드라이버 JVM<br/>계획·스케줄링"]
            PHD["Photon 라이브러리<br/>(DBR만)"]
        end
        subgraph W1["워커 VM 1"]
            E1["실행기 JVM<br/>태스크 2개 동시"]
        end
        subgraph W2["워커 VM 2"]
            E2["실행기 JVM<br/>태스크 2개 동시"]
        end
    end
    STORE[("객체 스토리지<br/>Parquet + _delta_log")]
    CLIENT -->|"SQL·DataFrame"| DRV
    DRV -->|"태스크"| E1
    DRV -->|"태스크"| E2
    E1 -->|"셔플 블록"| E2
    E1 -->|"읽기"| STORE
    E2 -->|"읽기"| STORE
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class DRV,E1,E2,PHD proc
    class STORE store
    class CLIENT ext
```

LAB의 Spark Connect 서버는 `local[2]`로 띄워서 **드라이버와 실행기가 JVM 하나 안에** 있고 태스크를 2개씩 동시에 돌립니다. 그래서 LAB 0-3에서 INSERT 결과 파일이 2개였습니다.

**그림 1-2. 논리 구조: SQL 한 줄이 태스크가 되기까지**

```mermaid
flowchart LR
    SQL["SQL 문자열"] -->|"파싱"| UNRES["해석 전 논리 계획"]
    UNRES -->|"카탈로그로 이름 해석"| LOG["논리 계획"]
    LOG -->|"Catalyst 최적화<br/>필터 내리기·열 줄이기"| OPT["최적화된 논리 계획"]
    OPT -->|"조인·스캔 방식 선택"| PHY["물리 계획"]
    PHY -->|"Exchange마다 나눔"| STG["스테이지"]
    STG -->|"파티션마다 1개"| TSK["태스크"]
    AQE["AQE"] -.->|"실행 중 다시 계획"| PHY
```

## 3. 동작 흐름

**그림 1-3a. 동작 흐름: 조인과 집계의 실행 계획 세우기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트 (dsql)
    participant D as 드라이버
    participant UC as 카탈로그
    participant S as 스토리지
    C->>D: SELECT … JOIN … GROUP BY
    D->>UC: 테이블 이름 → 위치·스키마
    D->>S: _delta_log 읽어 파일 목록 확정
    D->>D: 논리 계획 → 물리 계획 (작은 쪽 브로드캐스트)
```

계획이 정해지면 첫 스테이지가 파일을 읽습니다. 다음 작업의 크기는 실제 셔플 결과에 따라 달라집니다.

**그림 1-3b. 동작 흐름: 셔플 결과에 맞춰 다음 작업 조정**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트 (dsql)
    participant D as 드라이버
    participant E as 실행기
    participant S as 스토리지
    D->>E: 스테이지 1 태스크: 스캔 + 부분 집계
    E->>S: Parquet 읽기 (필요한 열만)
    E-->>D: 셔플 출력 크기 보고
    D->>D: AQE: 파티션 합치기·조인 방식 재결정
    D->>E: 스테이지 2 태스크: 최종 집계
    E-->>D: 결과 행
    D-->>C: 결과
```

- 2~4단계는 드라이버 혼자 하므로 파일 수가 많으면 계획 시간이 깁니다(05 강의 작은 파일 문제).
- 7~8단계가 AQE입니다. 계획을 실행 전에 한 번만 세우지 않고 셔플 경계마다 다시 봅니다.
- Photon이 켜진 DBR에서는 5·9단계의 연산자가 Photon 버전으로 바뀝니다. 쿼리 프로필에서 "Photon" 접두어가 없는 연산자가 Spark로 되돌아간 구간입니다.

## 4. 기능 한눈에

| 확인할 것 | 명령 |
| --- | --- |
| Spark 버전 | `SELECT version()` |
| Delta 버전 | `DESCRIBE HISTORY t`의 `engineInfo` (예: `Apache-Spark/4.1.1 Delta-Lake/4.2.0`) |
| DBR 버전(Databricks만) | `SELECT current_version()` 또는 `spark.conf.get("spark.databricks.clusterUsageTags.sparkVersion")` |
| 설정값 하나 | `SET spark.sql.ansi.enabled` |
| 물리 계획 | `EXPLAIN SELECT …`, 자세히 `EXPLAIN FORMATTED` |
| 형 변환 실패를 NULL로 | `try_cast(x AS INT)` |
| 세션 시간대 바꾸기 | `SET TIME ZONE 'Asia/Seoul'` |
| 실행 후 지표 | Databricks 쿼리 프로필, LAB `dprof` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　작업의 실행 위치와 런타임 → 선택된 실행 계획과 처리 범위

1. **Skydive에 요청** “이 실습에서 ‘작업의 실행 위치와 런타임’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 실행 지문 뽑기’입니다.
3. **결과 확인** **선택된 실행 계획과 처리 범위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** SQL 웨어하우스와 범용 클러스터 중 "DBR 버전을 직접 고정"할 수 있는 것은 무엇이고, 고정할 수 없는 쪽에서 재현성을 위해 무엇을 기록하나요?

실행기 계획 · 출력 대조 7 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-table.md#lab-0-1-세-층-띄우기)처럼 `source data-processing/databricks/labs/env.sh`와 `lab_up`을 실행한 터미널에서 진행합니다.

### LAB 1-1. 실행 지문 뽑기

```sql
DROP SCHEMA IF EXISTS rt CASCADE;
CREATE SCHEMA rt;
CREATE TABLE rt.sales USING DELTA AS SELECT id, id % 100 AS cust, id % 7 AS amt FROM range(100000);
CREATE TABLE rt.cust USING DELTA AS SELECT id AS cust, concat('c', id) AS name FROM range(100);
SELECT version() AS spark, current_timezone() AS tz;
```

예상 출력:

<!-- lab: expect -->
```text
spark | tz
4.1.1 c0690c763bafabd08e7079d1137fa0a769a05bae | UTC
```

```bash
dsql --cols version,engineInfo "DESCRIBE HISTORY rt.sales"
dsql "SET spark.sql.ansi.enabled; SET spark.sql.adaptive.enabled"
```

예상 출력:

<!-- lab: expect -->
```text
version | engineInfo
0 | Apache-Spark/4.1.1 Delta-Lake/4.2.0
key | value
spark.sql.ansi.enabled | true
key | value
spark.sql.adaptive.enabled | true
```

이 네 줄(Spark 4.1.1, Delta 4.2.0, ANSI 켬, AQE 켬, UTC)이 이 LAB의 실행 지문입니다. Databricks에서 같은 실험을 하면 여기에 DBR 버전, 컴퓨트 종류(클러스터·웨어하우스·서버리스), 접근 모드, Photon 여부를 더 적습니다. DBR 18.x LTS는 Spark 4.1.0 + Delta 4.2.0이라 Delta 동작은 이 LAB과 같지만 Photon과 Databricks 전용 최적화는 없습니다.

### LAB 1-2. 물리 계획 읽기

```bash
dsql "EXPLAIN SELECT c.name, sum(s.amt) AS total FROM rt.sales s JOIN rt.cust c ON s.cust = c.cust GROUP BY c.name" \
  | sed -n '/Physical Plan/,/^$/p' | sed 's/#[0-9]*L\?//g; s/plan_id=[0-9]*/plan_id=N/g' | cut -c1-110
```

예상 출력:

<!-- lab: expect -->
```text
== Physical Plan ==
AdaptiveSparkPlan isFinalPlan=false
+- HashAggregate(keys=[name], functions=[sum(amt)])
   +- Exchange hashpartitioning(name, 200), ENSURE_REQUIREMENTS, [plan_id=N]
      +- HashAggregate(keys=[name], functions=[partial_sum(amt)])
         +- Project [amt, name]
            +- BroadcastHashJoin [cust], [cust], Inner, BuildRight, false
               :- Filter isnotnull(cust)
               :  +- FileScan parquet spark_catalog.rt.sales[cust,amt] Batched: true, DataFilters: [isnotnull(
               +- BroadcastExchange HashedRelationBroadcastMode(List(input[0, bigint, false]),false), [plan_id
                  +- Filter isnotnull(cust)
                     +- FileScan parquet spark_catalog.rt.cust[cust,name] Batched: true, DataFilters: [isnotnu
```

아래에서 위로 읽습니다.

1. `FileScan parquet spark_catalog.rt.sales` / `rt.cust`: 두 테이블 스캔. `ReadSchema`에 필요한 열만 있습니다(열 줄이기).
2. `BroadcastExchange` + `BroadcastHashJoin`: `rt.cust`(100행)가 작아서 통째로 모든 태스크에 보내고 셔플 없이 조인합니다.
3. `HashAggregate` → `Exchange hashpartitioning(name, 200)` → `HashAggregate`: 부분 집계 → 셔플 → 최종 집계. `Exchange`가 스테이지 경계입니다.
4. 맨 위 `AdaptiveSparkPlan isFinalPlan=false`: 실행 전 계획이라는 뜻입니다. 실행하면 AQE가 200개 셔플 파티션을 실제 크기에 맞춰 합칩니다.

### LAB 1-3. 실행하고 지표 보기

```bash
dsql "SELECT c.name, sum(s.amt) AS total FROM rt.sales s JOIN rt.cust c ON s.cust = c.cust GROUP BY c.name ORDER BY c.name LIMIT 3"
dprof
```

예상 출력:

<!-- lab: expect -->
```text
name | total
c0 | 2998
c1 | 2997
c10 | 3002
scan spark_catalog.rt.cust: files_read=2 size_of_files_read=2.2 KiB output_rows=100 metadata_time=0 ms
scan spark_catalog.rt.sales: files_read=2 size_of_files_read=403.3 KiB output_rows=100,000 metadata_time=0 ms
```

`dprof`는 마지막 쿼리의 스캔 연산자 지표를 Spark UI REST API에서 읽습니다. Databricks 쿼리 프로필의 "읽은 파일·바이트·행"과 같은 값입니다. 정답(`c0 | 2998` 등)을 먼저 확인하고, 그다음에 시간과 바이트를 비교하는 순서를 지킵니다.

### LAB 1-4. 같은 입력, 다른 결과

ANSI 모드에서는 잘못된 형 변환이 오류입니다.

<!-- lab: expect-fail -->
```sql
SELECT CAST('12a' AS INT) AS bad;
```

<!-- lab: expect -->
```text
ERROR [CAST_INVALID_INPUT] The value '12a' of the type "STRING" cannot be cast to "INT" because it is malformed. Correct the value as per the syntax, or change its target type. Use `try_cast` to tolerate malformed input and return NULL instead. SQLSTATE: 22018
```

`try_cast`는 NULL을 돌려줍니다. 소수 리터럴 `0.1`은 DECIMAL이라 정확하지만 DOUBLE로 바꾸면 오차가 생깁니다.

```sql
SELECT try_cast('12a' AS INT) AS t, 0.1 + 0.2 AS dec_sum, CAST(0.1 AS DOUBLE) + CAST(0.2 AS DOUBLE) AS dbl_sum;
```

예상 출력:

<!-- lab: expect -->
```text
t | dec_sum | dbl_sum
NULL | 0.3 | 0.30000000000000004
```

같은 순간(UTC 23:30)도 세션 시간대에 따라 날짜가 바뀝니다. 일별 매출 집계가 서울 기준인지 UTC 기준인지 정하지 않으면 자정 근처 주문이 다른 날로 갑니다.

```sql
SELECT CAST(TIMESTAMP '2026-12-06 23:30:00 UTC' AS DATE) AS d_utc;
SET TIME ZONE 'Asia/Seoul';
SELECT CAST(TIMESTAMP '2026-12-06 23:30:00 UTC' AS DATE) AS d_seoul;
```

예상 출력:

<!-- lab: expect -->
```text
d_utc
2026-12-06
key | value
spark.sql.session.timeZone | Asia/Seoul
d_seoul
2026-12-07
```

### LAB 1-5. (선택) Databricks에서 실행 지문 비교

<!-- lab: paid tier=cloud -->
```bash
# Free Edition 또는 학습용 작업 공간의 SQL 웨어하우스 ID가 있을 때(databricks auth login 필요)
export DATABRICKS_WAREHOUSE_ID=<웨어하우스 ID>
dbx_cloud_sql "SELECT version() AS spark, current_version() AS dbr, current_timezone() AS tz"
dbx_cloud_sql "SELECT try_cast('12a' AS INT) AS t, 0.1 + 0.2 AS dec_sum"
```

웨어하우스의 Spark 버전 문자열과 `current_version()`의 `dbsql_version`을 LAB 1-1 표 옆에 적습니다. 같은 SQL의 결과가 LAB과 같으면 Delta·SQL 의미는 같고, 다른 점은 실행 엔진(Photon)과 관리 기능뿐입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 로컬 Spark는 Photon이 아님 | Photon은 Databricks 독점 C++ 엔진 | 성능 결론은 Databricks 쿼리 프로필로만. 로컬은 정답과 계획 구조 확인용 |
| SQL 웨어하우스는 DBR 버전을 고를 수 없음(채널만) | 관리형 서비스가 버전을 올림 | 결과가 바뀌면 `current_version()` 기록을 비교 |
| ANSI 모드 기본 켬(Spark 4.0+, DBR 17+) | SQL 표준 맞춤 | 옛 코드의 `CAST` 실패가 NULL에서 오류로 바뀜 → `try_cast`로 의도 표시 |
| DOUBLE 합계는 순서에 따라 값이 달라질 수 있음 | 부동소수점 덧셈 결합 법칙 불성립 + 태스크 순서 비결정 | 금액은 `DECIMAL(p,s)` 또는 정수 최소 단위(원·센트) |
| 세션 시간대 기본은 클러스터 설정(LAB은 UTC) | `spark.sql.session.timeZone` | 날짜 경계 집계는 시간대를 SQL에 명시 |
| 셔플 파티션 기본 200 | `spark.sql.shuffle.partitions` | AQE가 합쳐 주지만 아주 큰 데이터는 직접 조정 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 로컬과 Databricks 결과가 다름 | ANSI·시간대·DBR 버전 차이 | LAB 1-1 지문 두 환경 비교 |
| `CAST_INVALID_INPUT` | ANSI 모드에서 잘못된 문자열 | `SET spark.sql.ansi.enabled`, `try_cast`로 불량 행 찾기 |
| 조인이 예상보다 느림, 계획에 `SortMergeJoin` | 작은 테이블 통계 없음 → 브로드캐스트 안 함 | `EXPLAIN`, `ANALYZE TABLE t COMPUTE STATISTICS` |
| 같은 쿼리 두 번째가 훨씬 빠름 | 결과 캐시·디스크 캐시 | 비교 실험 때 캐시 상태를 지문에 기록 |
| 쿼리 프로필에 Photon 없는 연산자 | Photon 미지원 연산(일부 UDF 등) | 프로필 연산자 이름, Photon 지원 목록 문서 |

## 확인 문제

1. SQL 웨어하우스와 범용 클러스터 중 "DBR 버전을 직접 고정"할 수 있는 것은 무엇이고, 고정할 수 없는 쪽에서 재현성을 위해 무엇을 기록하나요?
2. LAB 1-2 계획에서 셔플이 일어나는 곳은 어디이고, 조인 쪽에는 왜 셔플이 없나요?
3. 같은 주문 데이터로 "12월 6일 매출"을 로컬과 Databricks에서 계산했더니 다릅니다. 성능을 보기 전에 확인할 실행 지문 세 가지는?

<details><summary>답</summary>

1. 범용(또는 작업) 클러스터입니다. 웨어하우스는 채널만 고르므로 실행 시점의 `current_version()`과 Spark 버전을 결과와 함께 기록합니다.
2. 집계 사이의 `Exchange hashpartitioning(name, 200)`입니다. 조인은 `rt.cust`가 작아 브로드캐스트 조인을 골랐기 때문에 셔플이 없습니다.
3. 세션 시간대, ANSI 모드(형 변환 실패 처리), 금액 열의 형(DECIMAL·DOUBLE). 그다음 런타임 버전입니다.

</details>

---

[← 00 Databricks 한눈에](00-overview-first-table.md) · [학습 순서](../learning-path.md) · [다음: 02 Delta 트랜잭션 →](02-delta-transactions.md)
