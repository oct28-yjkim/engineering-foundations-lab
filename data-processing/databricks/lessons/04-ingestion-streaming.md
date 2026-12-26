# 04. 수집과 스트리밍 딥다이브 — 파일 한 번, 이벤트 한 번, 업무 결과 한 번은 다르다

[← 03 Unity Catalog](03-unity-catalog.md) · [학습 순서](../learning-path.md) · [다음: 05 성능과 비용 →](05-performance-cost.md)

[용어 사전](../glossary.md) · [공식 문서: Auto Loader](https://docs.databricks.com/aws/en/ingestion/cloud-object-storage/auto-loader) · [Lakeflow 선언형 파이프라인](https://docs.databricks.com/aws/en/ldp/) · [Spark 선언형 파이프라인](https://spark.apache.org/docs/4.1.1/declarative-pipelines-programming-guide.html)

<a id="d07"></a><a id="d08"></a>

서로 다른 파일에 같은 주문이 들어 있으면 어떻게 될까요? **체크포인트**는 어디까지 읽었는지 기록합니다. 같은 주문을 두 번 세지 않으려면 주문 번호를 기준으로 중복도 따로 처리해야 합니다.

이 강의를 마치면:

- 파일 → 브론즈 스트리밍을 실행하고, 다시 실행해도 행이 늘지 않는 이유를 체크포인트 폴더에서 찾습니다.
- 같은 이벤트가 두 파일에 있을 때 "파일 수·읽은 행 수·고유 이벤트 수"를 따로 셉니다.
- `foreachBatch` + MERGE로 실버 테이블을 멱등하게 만듭니다.
- 선언형 파이프라인으로 브론즈 → 실버·격리 → 골드를 한 번에 실행합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 구조적 스트리밍(Structured Streaming) | 끝없는 표를 조금씩 처리 | 계속 들어오는 데이터를 작은 묶음으로 나눠 처리하는 Spark의 기능 |
| 체크포인트(checkpoint) | 책갈피 + 작업 일지 | `offsets/`(이번 배치 범위), `commits/`(끝난 배치), `sources/`(처리한 파일 목록) |
| 마이크로 배치(micro-batch) | 한 번에 나르는 수레 | 새로 들어온 데이터를 한 번에 처리할 분량으로 나눈 묶음. 실패하면 같은 번호로 다시 실행합니다. |
| `availableNow` 트리거 | 쌓인 것만 치우고 퇴근 | 지금까지 도착한 입력을 다 처리하고 멈춤. 예약 작업으로 스트리밍을 돌릴 때 |
| Auto Loader(`cloudFiles`) | 자동 택배 접수대 | Databricks의 증분 파일 수집기. 발견 목록을 RocksDB에, 스키마를 따로 추적 |
| 메달리온(브론즈·실버·골드) | 원재료·손질·완제품 창고 | 원본 그대로 → 정리·중복 제거 → 업무 집계. 이름일 뿐 정확성 보장은 아님 |
| 정확히 한 번(exactly-once) | 영수증 한 장에 결제 한 번 | 체크포인트 + 멱등 싱크(Delta)로 "같은 배치를 두 번 반영하지 않음" |
| 업무 키 중복 제거 | 같은 주문서 두 장 거르기 | `event_id` 같은 업무 키로 MERGE. 파일 수준 약속과 별개 |
| 격리(quarantine) | 불량품 보관함 | 형식이 깨진 행을 버리지 않고 따로 모아 원인과 함께 남김 |
| 선언형 파이프라인 | 요리법만 적으면 주방이 순서 정함 | 테이블·뷰 정의로 데이터 흐름 그래프를 만들고 엔진이 실행. Databricks는 Lakeflow, OSS는 Spark 4.1+ |
| 구체화된 뷰(materialized view) | 미리 만들어 둔 요약표 | 쿼리 결과를 테이블로 저장하고 갱신 때 다시 계산(가능하면 증분) |

## 2. 구조

| 구성 | 하는 일 | LAB에서 |
| --- | --- | --- |
| 착륙 지점(landing) | 원본 파일이 떨어지는 경로 | `$DBX_STORAGE/landing/orders/` |
| 스트리밍 쿼리 | 새 파일 발견 → 읽기 → 싱크에 쓰기 | `dpy`로 실행하는 Python 스크립트 |
| 체크포인트 | 진행 상황 기록 | `$DBX_STORAGE/landing/_chk/<쿼리>/` |
| 싱크 테이블 | 결과 Delta 테이블. 배치 번호를 커밋에 같이 기록 | `ingest.bronze`, `ingest.silver` |
| 파이프라인 정의 | 테이블 정의 파일 + 사양(YAML) | `spark-pipeline.yml`, `transformations/` |

**그림 4-1. 물리 구조: 파일 수집 스트리밍이 쓰는 경로**

```mermaid
flowchart TB
    SRC["원본 시스템<br/>주문 서비스"]
    subgraph STORE["객체 스토리지"]
        LAND[("landing/orders/<br/>f1.json f2.json …")]
        CHK[("landing/_chk/bronze/<br/>offsets · commits · sources")]
        BR[("ingest.bronze 폴더<br/>Parquet + _delta_log")]
        SV[("ingest.silver 폴더")]
    end
    subgraph COMP["컴퓨트 (드라이버 + 실행기)"]
        Q1["스트리밍 쿼리 1<br/>파일 → 브론즈"]
        Q2["스트리밍 쿼리 2<br/>브론즈 → 실버 MERGE"]
    end
    SRC -->|"파일 업로드"| LAND
    Q1 -->|"새 파일 목록·읽기"| LAND
    Q1 -->|"배치 범위·완료 기록"| CHK
    Q1 -->|"append 커밋"| BR
    Q2 -->|"Delta 변경 읽기"| BR
    Q2 -->|"MERGE 커밋"| SV
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class Q1,Q2 proc
    class LAND,CHK,BR,SV store
    class SRC ext
```

**그림 4-2. 논리 구조: 세 가지 원장**

```mermaid
flowchart LR
    FILES["파일 원장<br/>f1 f2 (2개)"] -->|"파일마다 행"| ROWS["읽은 행<br/>4행"]
    ROWS -->|"event_id로 중복 제거"| EVENTS["고유 이벤트<br/>3개"]
    EVENTS -->|"order_id별 최신·합계"| STATE["업무 상태<br/>주문 3건"]
    CHK["체크포인트"] -.->|"파일 한 번 보장"| FILES
    MERGE["MERGE ON event_id"] -.->|"이벤트 한 번 보장"| EVENTS
```

## 3. 동작 흐름

**그림 4-3. 동작 흐름: 마이크로 배치 하나와 재시작**

```mermaid
sequenceDiagram
    autonumber
    participant Q as 스트리밍 쿼리
    participant C as 체크포인트
    participant L as landing 폴더
    participant T as Delta 싱크
    Q->>C: 마지막 commits 번호 읽기 (예: 0)
    Q->>L: 새 파일 찾기 (sources에 없는 것)
    Q->>C: offsets/1 기록 (배치 1 = f2)
    Q->>L: f2 읽기
    Q->>T: append 커밋 (txn appId=쿼리ID, version=1)
    Q->>C: commits/1 기록
    Note over Q,T: 5와 6 사이에 죽으면?
    Q->>C: 재시작: offsets/1은 있고 commits/1은 없음
    Q->>T: 커밋 기록에 txn version=1이 이미 있음 → 쓰기 건너뜀
    Q->>C: commits/1 기록
```

- 3단계 덕분에 재시작해도 배치 1의 범위가 바뀌지 않습니다.
- 5·9단계의 `txn`(앱 ID + 배치 번호)이 Delta 싱크를 멱등하게 만듭니다. 그래서 "파일 → Delta" 구간은 정확히 한 번입니다.
- 이 약속은 **체크포인트를 지우거나 새 경로로 바꾸면 사라집니다.** 새 체크포인트는 모든 파일을 처음 보는 것으로 여기고 다시 넣습니다(07 강의 사고 훈련).

## 4. 기능 한눈에

| 하고 싶은 것 | OSS Spark(LAB) | Databricks |
| --- | --- | --- |
| 파일 증분 읽기 | `spark.readStream.format("json").schema(…).load(경로)` | `spark.readStream.format("cloudFiles").option("cloudFiles.format","json")` |
| 스키마 추론·진화 | 스키마 직접 지정 | `cloudFiles.schemaLocation`, `schemaEvolutionMode` |
| 형식 깨진 행 | `columnNameOfCorruptRecord` | `_rescued_data` 열 자동 |
| 쌓인 것만 처리 | `.trigger(availableNow=True)` | 같음 |
| 업무 키 MERGE | `.foreachBatch(함수)` 안에서 `MERGE INTO` | 같음, 또는 `AUTO CDC` 흐름 |
| 선언형 정의 | `from pyspark import pipelines as dp`, `CREATE MATERIALIZED VIEW` | `CREATE OR REFRESH STREAMING TABLE … FROM STREAM read_files(…)` |
| 파이프라인 실행 | `spark-pipelines run` | 파이프라인 UI·`databricks pipelines start-update` |
| 데이터 품질 규칙 | (WHERE로 분리) | `CONSTRAINT … EXPECT (…) ON VIOLATION DROP ROW` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 입력 배치의 재처리 → 진행 위치와 실제 추가된 행 수

1. **Skydive에 요청** “이 실습에서 ‘같은 입력 배치의 재처리’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. 파일 → 브론즈 스트리밍’입니다.
3. **결과 확인** **진행 위치와 실제 추가된 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 4-3에서 체크포인트가 있는데도 e2가 브론즈에 두 번 들어간 이유는?

실행기 계획 · 출력 대조 8 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-table.md#lab-0-1-세-층-띄우기)처럼 `source data-processing/databricks/labs/env.sh`와 `lab_up`을 실행한 터미널에서 진행합니다.

### LAB 4-1. 파일 → 브론즈 스트리밍

착륙 폴더에 파일 하나(이벤트 2개)를 놓고, 스트리밍 쿼리 스크립트를 만듭니다.

```bash
dsql "DROP SCHEMA IF EXISTS ingest CASCADE; CREATE SCHEMA ingest"
L=$DBX_STORAGE/landing && rm -rf "$L" && mkdir -p "$L/orders"
printf '%s\n' '{"event_id":"e1","order_id":"A","amount":100}' '{"event_id":"e2","order_id":"B","amount":200}' > "$L/orders/f1.json"
cat > "$DBX_WORK/bronze.py" <<'PY'
import os
from pyspark.sql import SparkSession
spark = SparkSession.builder.remote(os.environ["DBX_REMOTE"]).getOrCreate()
land = os.environ["DBX_STORAGE"] + "/landing"
q = (spark.readStream.format("json")
     .schema("event_id STRING, order_id STRING, amount BIGINT")
     .load(land + "/orders")
     .writeStream.format("delta")
     .option("checkpointLocation", land + "/_chk/bronze")
     .trigger(availableNow=True)
     .toTable("ingest.bronze"))
q.awaitTermination()
PY
dpy "$DBX_WORK/bronze.py"
dsql "SELECT * FROM ingest.bronze ORDER BY event_id"
```

예상 출력:

<!-- lab: expect -->
```text
event_id | order_id | amount
e1 | A | 100
e2 | B | 200
```

### LAB 4-2. 다시 실행해도 늘지 않는다

```bash
dpy "$DBX_WORK/bronze.py"
dsql "SELECT count(*) AS rows FROM ingest.bronze"
ls "$L/_chk/bronze" "$L/_chk/bronze/commits"
tail -1 "$L/_chk/bronze/sources/0/0" | jq -c '{path: (.path | sub(".*/storage/"; "")), batchId}'
```

예상 출력:

<!-- lab: expect -->
```text
rows
2
<REPO>/lab-workspaces/databricks/storage/landing/_chk/bronze:
commits
metadata
offsets
sources

<REPO>/lab-workspaces/databricks/storage/landing/_chk/bronze/commits:
0
{"path":"landing/orders/f1.json","batchId":0}
```

두 번째 실행은 `sources/0/0`에 f1이 이미 있어서 새 배치를 만들지 않았습니다. `commits/0`이 "배치 0 끝남" 표시입니다.

브론즈 테이블의 커밋 기록에도 배치 번호가 남습니다.

```bash
dlog "$(dbx_tbl ingest.bronze)" | sed 's/app=[0-9a-f-]*/app=<쿼리ID>/'
```

예상 출력:

<!-- lab: expect -->
```text
v0: op=CREATE TABLE ; metaData cols=event_id,order_id,amount ; protocol r1/w2
v1: op=STREAMING UPDATE ; txn app=<쿼리ID> v=0 ; add part-00000 rows=2
```

`txn app=<쿼리ID> v=0`이 "이 쿼리의 배치 0은 이 커밋으로 반영됨"입니다. 재시작한 쿼리가 배치 0을 다시 쓰려 하면 Delta가 이 기록을 보고 건너뜁니다.

### LAB 4-3. 다른 파일에 같은 이벤트

주문 서비스가 재전송해서 f2에 e2가 다시 들어 있고, 새 이벤트 e3가 함께 왔습니다.

```bash
printf '%s\n' '{"event_id":"e2","order_id":"B","amount":200}' '{"event_id":"e3","order_id":"C","amount":50}' > "$L/orders/f2.json"
dpy "$DBX_WORK/bronze.py"
echo "파일 $(ls "$L/orders" | wc -l)개"
dsql "SELECT count(*) AS rows, count(DISTINCT event_id) AS unique_events FROM ingest.bronze"
```

예상 출력:

<!-- lab: expect -->
```text
파일 2개
rows | unique_events
4 | 3
```

파일 2개, 읽은 행 4개, 고유 이벤트 3개. 체크포인트는 **파일을** 한 번씩만 처리했고, 업무 중복(e2 두 번)은 그대로 들어왔습니다. Auto Loader도 똑같습니다.

### LAB 4-4. 실버: 업무 키로 MERGE

브론즈를 스트리밍으로 읽어 배치마다 `event_id` 기준 MERGE를 합니다.

```bash
cat > "$DBX_WORK/silver.py" <<'PY'
import os
from pyspark.sql import SparkSession
spark = SparkSession.builder.remote(os.environ["DBX_REMOTE"]).getOrCreate()
spark.sql("CREATE TABLE IF NOT EXISTS ingest.silver (event_id STRING, order_id STRING, amount BIGINT) USING DELTA")

def upsert(batch, batch_id):
    batch.dropDuplicates(["event_id"]).createOrReplaceTempView("incoming")
    batch.sparkSession.sql("""
        MERGE INTO ingest.silver t USING incoming s ON t.event_id = s.event_id
        WHEN NOT MATCHED THEN INSERT *""")

q = (spark.readStream.table("ingest.bronze").writeStream
     .foreachBatch(upsert)
     .option("checkpointLocation", os.environ["DBX_STORAGE"] + "/landing/_chk/silver")
     .trigger(availableNow=True).start())
q.awaitTermination()
PY
dpy "$DBX_WORK/silver.py"
dsql "SELECT * FROM ingest.silver ORDER BY event_id"
```

예상 출력:

<!-- lab: expect -->
```text
event_id | order_id | amount
e1 | A | 100
e2 | B | 200
e3 | C | 50
```

`foreachBatch`는 Delta의 `txn` 멱등 기록을 자동으로 쓰지 않습니다. 대신 `WHEN NOT MATCHED THEN INSERT`만 있는 MERGE라서 같은 배치를 두 번 실행해도 결과가 같습니다. 배치를 다시 실행했을 때 결과가 바뀌는 로직(예: `amount = amount + s.amount`)이라면 배치 번호를 따로 기록해야 합니다.

같은 이벤트가 또 와도 실버는 그대로입니다.

```bash
printf '%s\n' '{"event_id":"e1","order_id":"A","amount":100}' > "$L/orders/f3.json"
dpy "$DBX_WORK/bronze.py" && dpy "$DBX_WORK/silver.py"
dsql "SELECT (SELECT count(*) FROM ingest.bronze) AS bronze_rows, (SELECT count(*) FROM ingest.silver) AS silver_rows"
```

예상 출력:

<!-- lab: expect -->
```text
bronze_rows | silver_rows
5 | 3
```

### LAB 4-5. 선언형 파이프라인: 브론즈 → 실버·격리 → 골드

Spark 4.1의 선언형 파이프라인(Lakeflow 선언형 파이프라인의 오픈 소스 버전)으로 같은 흐름을 정의만 하고 실행은 엔진에 맡깁니다. 이번 원본에는 금액이 문자열인 행과 JSON이 아닌 줄이 섞여 있습니다.

```bash
P=$DBX_WORK/orders_pipeline && rm -rf "$P" "$DBX_WORK/pipeline-storage" "$DBX_STORAGE/landing2" && mkdir -p "$P/transformations" "$DBX_STORAGE/landing2/orders"
printf '%s\n' '{"event_id":"e1","order_id":"A","amount":100}' '{"event_id":"e2","order_id":"B","amount":200}' \
  '{"event_id":"e3","order_id":"A","amount":"abc"}' 'not json' > "$DBX_STORAGE/landing2/orders/f1.json"
cat > "$P/spark-pipeline.yml" <<YAML
name: orders_pipeline
storage: file://$DBX_WORK/pipeline-storage
database: ingest_p
configuration:
  spark.sql.sources.default: delta
libraries:
  - glob:
      include: transformations/**
YAML
cat > "$P/transformations/bronze.py" <<PY
from pyspark import pipelines as dp
from pyspark.sql import SparkSession
spark = SparkSession.active()

@dp.table(comment="원본 JSON을 그대로 쌓는 스트리밍 테이블")
def orders_bronze():
    return (spark.readStream.format("json")
            .schema("event_id STRING, order_id STRING, amount BIGINT, _corrupt_record STRING")
            .option("columnNameOfCorruptRecord", "_corrupt_record")
            .load("$DBX_STORAGE/landing2/orders"))
PY
cat > "$P/transformations/silver_gold.sql" <<'SQL'
CREATE MATERIALIZED VIEW orders_silver AS
SELECT event_id, order_id, amount FROM orders_bronze WHERE _corrupt_record IS NULL;
CREATE MATERIALIZED VIEW orders_quarantine AS
SELECT _corrupt_record FROM orders_bronze WHERE _corrupt_record IS NOT NULL;
CREATE MATERIALIZED VIEW order_totals AS
SELECT order_id, sum(amount) AS total, count(*) AS n FROM orders_silver GROUP BY order_id;
SQL
dsql "DROP SCHEMA IF EXISTS ingest_p CASCADE; CREATE SCHEMA ingest_p"
(cd "$P" && SPARK_REMOTE=$DBX_REMOTE dpy -m pyspark.pipelines.cli run 2>&1 | grep -E 'Flow .* (COMPLETED|FAILED)|Run is' | sed 's/^[0-9: -]*//')
```

예상 출력:

<!-- lab: expect match=lines -->
```text
Flow spark_catalog.ingest_p.orders_bronze has COMPLETED.
Flow spark_catalog.ingest_p.orders_quarantine has COMPLETED.
Flow spark_catalog.ingest_p.orders_silver has COMPLETED.
Flow spark_catalog.ingest_p.order_totals has COMPLETED.
Run is COMPLETED.
```

엔진이 정의를 읽고 의존 관계(브론즈 → 실버·격리 → 골드)대로 실행했습니다. 실행 순서를 코드에 적지 않았다는 점이 선언형의 핵심입니다.

```sql
SELECT * FROM ingest_p.order_totals ORDER BY order_id;
SELECT * FROM ingest_p.orders_quarantine;
```

예상 출력:

<!-- lab: expect -->
```text
order_id | total | n
A | 100 | 1
B | 200 | 1
_corrupt_record
{"event_id":"e3","order_id":"A","amount":"abc"}
not json
```

`input 4행 = 정상 2행 + 격리 2행`. 깨진 행을 버리지 않고 원문 그대로 보관했으므로 원인 확인과 재처리가 가능합니다.

### LAB 4-6. (선택) Databricks에서 Auto Loader + Lakeflow

<!-- lab: paid tier=cloud -->
```sql
-- Free Edition SQL 편집기 또는 파이프라인 편집기. 볼륨 경로는 자기 카탈로그·스키마로 바꿈
CREATE OR REFRESH STREAMING TABLE orders_bronze AS
SELECT * FROM STREAM read_files('/Volumes/workspace/default/landing/orders', format => 'json');

CREATE OR REFRESH MATERIALIZED VIEW order_totals (
  CONSTRAINT valid_amount EXPECT (amount IS NOT NULL) ON VIOLATION DROP ROW
) AS SELECT order_id, sum(amount) AS total FROM orders_bronze GROUP BY order_id;
```

Free Edition은 파이프라인 종류마다 동시에 하나만 돌릴 수 있습니다. 파이프라인 화면의 "데이터 품질" 탭에서 `valid_amount`로 떨어진 행 수를 확인하고, `_rescued_data` 열에 깨진 값이 어떻게 남는지 LAB 4-5의 격리 테이블과 비교합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 체크포인트를 지우거나 경로를 바꾸면 처음부터 다시 수집 | 처리 기록이 체크포인트에만 있음 | 체크포인트는 쿼리마다 하나, 소유자 명시. "재시작"을 체크포인트 삭제로 하지 않음 |
| 체크포인트 하나를 두 쿼리가 공유하면 안 됨 | 배치 번호·오프셋이 섞임 | 쿼리 이름별 체크포인트 경로 |
| 파일 수준 정확히 한 번 ≠ 업무 중복 제거 | 체크포인트는 파일 경로를 셈 | 업무 키 MERGE(LAB 4-4) |
| `foreachBatch`는 자동 멱등이 아님 | 사용자 코드가 싱크에 씀 | 결과가 배치 재실행에 안전한 MERGE로, 아니면 배치 번호를 함께 기록 |
| 외부 API 호출 같은 부작용은 다시 일어날 수 있음 | 재시작 시 배치 재실행 | 받는 쪽에서 멱등 키로 중복 거름 |
| OSS 선언형 파이프라인에는 기대치(EXPECT)·AUTO CDC가 없음 | Lakeflow 관리형 확장 | WHERE로 분리·격리 테이블, Databricks에서는 EXPECT |
| 구체화된 뷰는 증분 갱신이 보장되지 않음 | 쿼리 형태에 따라 전체 재계산 | 큰 테이블은 갱신 방식(이벤트 로그의 `planning_information`)을 확인 |
| 원본 보존 기간이 지나면 전체 재계산 불가 | 원본 파일이 사라짐 | 원본 보존 기간을 재처리 계약에 적음 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 다시 실행했더니 행이 두 배 | 체크포인트 경로가 바뀌었거나 지워짐 | 쿼리 코드의 `checkpointLocation`, `ls 체크포인트/commits` |
| 새 파일을 안 읽음 | 같은 이름 파일 덮어쓰기(이미 처리한 경로) | `tail 체크포인트/sources/0/*`에 그 경로가 있는지 |
| 실버에 중복 | 원본 배치 안 중복 + MERGE 전 `dropDuplicates` 없음 | `SELECT event_id, count(*) … HAVING count(*) > 1` |
| `MERGE` 원본 키 중복 오류 | 한 배치에 같은 키가 둘 | 배치 안에서 키별로 하나 남기기 |
| 깨진 행이 조용히 NULL로 들어감 | 스키마 지정 + 손상 열 미지정 | `columnNameOfCorruptRecord` 또는 Auto Loader `_rescued_data` 확인 |
| 파이프라인이 `FAILED` | 정의 오류·순환 의존 | 실행 로그의 첫 오류 Flow, `spark-pipelines dry-run` |

## 확인 문제

1. LAB 4-3에서 체크포인트가 있는데도 e2가 브론즈에 두 번 들어간 이유는?
2. 스트리밍 작업이 "Delta 커밋 성공 후, 체크포인트 commits 기록 전"에 죽었습니다. 재시작하면 같은 데이터가 두 번 들어가나요?
3. 실버의 MERGE를 `WHEN MATCHED THEN UPDATE SET amount = t.amount + s.amount`로 바꾸면 무엇이 위험한가요?

<details><summary>답</summary>

1. 체크포인트는 파일 경로 단위로 처리 여부를 기록합니다. f2는 처음 보는 파일이므로 전부 읽었고, 그 안의 e2가 업무상 중복인지는 체크포인트가 모릅니다.
2. 아닙니다. 커밋에 `txn`(쿼리 ID, 배치 번호)이 남아 있어 같은 배치를 다시 쓰려 하면 Delta가 건너뜁니다.
3. 배치가 다시 실행되면 같은 금액이 또 더해집니다. 결과가 재실행에 따라 바뀌므로 배치 번호를 기록해 이미 반영한 배치를 건너뛰거나, 덮어쓰기 방식으로 바꿔야 합니다.

</details>

---

[← 03 Unity Catalog](03-unity-catalog.md) · [학습 순서](../learning-path.md) · [다음: 05 성능과 비용 →](05-performance-cost.md)
