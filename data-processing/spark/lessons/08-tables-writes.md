# 08. Spark로 테이블 쓰기 — 날짜는 셋인데 파일은 왜 열두 개일까?

[← 07 연구·캡스톤](07-research-capstone.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)

사흘치 주문을 날짜별로 저장했습니다. 폴더를 열어 보니 12월 1일, 2일, 3일이 하나씩 있습니다. 여기까지는 예상대로입니다. 그런데 각 폴더 안에 파일이 네 개씩, 모두 **열두 개**가 생겼습니다. 날짜별로 나눠 달라고 했는데 왜 하루치가 또 나뉜 걸까요?

저장 직전의 작업을 들여다보면 이유가 보입니다. Spark가 주문을 네 묶음으로 나눠 쓰게 했고, 일을 맡은 각 **태스크**에 사흘치 주문이 조금씩 섞여 있었습니다. 각자 12월 1일 파일 하나, 2일 파일 하나, 3일 파일 하나를 쓴 겁니다. `partitionBy("dt")`는 각 행이 들어갈 날짜 폴더를 정합니다. 같은 폴더에 쓰더라도 태스크마다 자기 파일을 따로 만듭니다.

그렇다면 쓰기 전에 같은 날짜의 주문을 한곳에 모으면 어떨까요? [첫 실험](#lab-8-1-출력-파일-수-맞히기)에서 이 방법으로 파일 수를 줄여 보고, 그 대가로 어떤 작업이 늘어나는지도 짚어 봅니다. 이어서 12월 2일 주문만 다시 썼는데 1일과 3일 폴더까지 사라진 경우를 재현합니다.

[용어 사전](../glossary.md) · [공식 문서: 데이터 소스 저장(save modes·saveAsTable·버킷)](https://spark.apache.org/docs/4.3.0/sql-data-sources-load-save-functions.html) · [파일 소스 옵션](https://spark.apache.org/docs/4.3.0/sql-data-sources-generic-options.html) · [Hadoop FileOutputCommitter](https://hadoop.apache.org/docs/r3.5.0/api/org/apache/hadoop/mapreduce/lib/output/FileOutputCommitter.html) · [Hadoop 코스](../../hadoop/README.md)

[04 강의](04-memory-io.md)가 "읽을 때" 파일 배치의 효과를 봤다면, 이 강의는 그 배치를 "쓸 때" 어떻게 만드는지 다룹니다. HDFS·YARN 위에서 같은 쓰기가 어떻게 되는지는 [Hadoop 06 강의](../../hadoop/lessons/06-spark-on-yarn.md) LAB 6-4에서 봅니다.

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 쓰기 전에 출력 파일 수를 계산하고 `repartition`·`maxRecordsPerFile`로 조절합니다.
- 쓰는 도중의 `_temporary` 폴더와 끝난 뒤의 `_SUCCESS`로 커밋 과정을 설명하고, 실패한 쓰기가 남기는 것을 확인합니다.
- static·dynamic 파티션 덮어쓰기의 차이를 실행으로 확인하고, 사고를 막는 설정을 고릅니다.
- 관리형·외부 테이블의 저장 위치와 `DROP TABLE` 결과 차이를 설명합니다.
- 버킷 테이블 조인의 물리 계획에서 `Exchange`가 사라지는 것을 봅니다.

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 저장 모드(save mode) | 같은 이름 상자가 있을 때 규칙 | `errorifexists`(기본, 있으면 실패), `append`(덧붙임), `overwrite`(바꿈), `ignore`(있으면 아무것도 안 함) |
| 파티션 쓰기 | 날짜별 서랍에 나눠 넣기 | `partitionBy("dt")`. 열 값마다 `dt=2026-12-01/` 폴더를 만들고 그 열은 파일 안에 저장하지 않음 |
| 출력 파일 수 | 일꾼마다 따로 쓰는 공책 | 태스크마다 파티션 값별로 파일 하나. `maxRecordsPerFile`을 넘으면 파일을 더 나눔 |
| 출력 커미터(output committer) | 검수 후 진열 | 태스크가 임시 폴더에 쓴 파일 중 성공한 시도의 것만 최종 위치로 옮기는 부품. Hadoop `FileOutputCommitter` |
| `_temporary` | 작업대 | 쓰는 중인 파일이 있는 폴더. 작업이 끝나면(성공·실패 모두) 지움 |
| `_SUCCESS` | 완료 도장 | 작업을 끝내고 출력을 확정한 뒤 만드는 빈 파일. 다음 작업은 이 파일을 보고 결과를 읽어도 되는지 판단합니다. |
| static 덮어쓰기 | 서랍장 통째로 교체 | `overwrite` 기본. 대상 폴더(또는 테이블) 아래를 모두 지우고 새로 씀 |
| dynamic 덮어쓰기 | 쓴 서랍만 교체 | `spark.sql.sources.partitionOverwriteMode=dynamic`. 이번에 쓴 파티션 값의 폴더만 바꿈 |
| 카탈로그(catalog) | 도서 목록 | 테이블 이름 → 위치·스키마·형식. 기본 `spark_catalog`(이 LAB은 세션 메모리, 운영은 Hive 메타스토어·Unity Catalog) |
| 관리형 테이블(managed table) | 도서관 소유 책 | 위치를 지정하지 않은 테이블. 웨어하우스 폴더에 저장, `DROP`하면 데이터도 삭제 |
| 외부 테이블(external table) | 빌려 온 책 | `path`를 지정한 테이블. `DROP`하면 목록에서만 빠지고 파일은 남음 |
| 버킷(bucket) | 손님 번호 끝자리로 나눈 상자 | `bucketBy(N, 열)`. 열의 해시로 N개 버킷 파일에 나눠 씀. 같은 버킷끼리 조인하면 셔플 불필요 |

## 2. 구조

**그림 8-1. 물리 구조: 태스크 2개가 날짜 3개를 쓸 때의 폴더와 파일**

```mermaid
flowchart TB
    subgraph EXEC["실행기 (local[2] = 태스크 슬롯 2개)"]
        T0["태스크 0<br/>행 60,000개, 날짜 3종"]
        T1["태스크 1<br/>행 60,000개, 날짜 3종"]
    end
    subgraph OUT["출력 폴더 out/"]
        D1["dt=2026-12-01/<br/>part-00000 · part-00001"]
        D2["dt=2026-12-02/<br/>part-00000 · part-00001"]
        D3["dt=2026-12-03/<br/>part-00000 · part-00001"]
        S["_SUCCESS"]
    end
    T0 --> D1
    T0 --> D2
    T0 --> D3
    T1 --> D1
    T1 --> D2
    T1 --> D3
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class T0,T1 proc
    class D1,D2,D3,S store
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 쓰기 태스크 | 자기 파티션의 행을 파티션 값별로 나눠 파일에 씀. 파일 이름 `part-<태스크 번호>-<작업 UUID>.c000.snappy.parquet` |
| 출력 커미터 | Spark `HadoopMapReduceCommitProtocol`이 Hadoop `FileOutputCommitter`(알고리즘 v1)를 감싸 태스크·작업 커밋을 수행 |
| 카탈로그 | `saveAsTable`이면 테이블 이름·위치·형식·버킷 정보를 기록 |
| 웨어하우스 폴더 | 관리형 테이블 기본 위치. `spark.sql.warehouse.dir`(이 LAB `lab-workspaces/spark/warehouse`) |

**그림 8-2. 논리 구조: 쓰기 방식 선택**

```mermaid
flowchart LR
    W["df.write"]
    P["path로 저장<br/>.parquet(경로)"]
    T["테이블로 저장<br/>.saveAsTable(이름)"]
    M["관리형<br/>웨어하우스 위치, DROP = 삭제"]
    E["외부<br/>option path, DROP = 목록만"]
    B["버킷 테이블<br/>bucketBy는 saveAsTable만"]
    OW["overwrite<br/>static: 전체 교체<br/>dynamic: 쓴 파티션만"]
    W --> P
    W --> T
    T --> M
    T --> E
    T --> B
    P -.->|"mode"| OW
    T -.->|"mode"| OW
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class W proc
    class P,T,M,E,B store
    class OW ctrl
```

## 3. 동작 흐름

**그림 8-3. 동작 흐름: 파일 쓰기와 커밋(FileOutputCommitter v1)**

```mermaid
sequenceDiagram
    autonumber
    participant D as 드라이버
    participant T as 태스크 시도
    participant FS as 파일 시스템
    D->>FS: 작업 준비: out/_temporary/0/ 생성
    T->>FS: out/_temporary/0/_temporary/attempt_.../part-... 쓰기
    T->>D: 태스크 커밋 요청 (OutputCommitCoordinator가 시도 하나만 허가)
    D-->>T: 허가
    T->>FS: attempt_... → _temporary/0/task_.../ 로 이름 바꾸기
    Note over T,FS: 실패·투기 실행 중복 시도는 허가를 못 받아 버려짐
    D->>FS: 작업 커밋: task_.../ 아래 파일을 out/ 으로 이동
    D->>FS: _temporary 삭제, _SUCCESS 생성
```

1. 태스크는 자기 시도(attempt) 폴더에만 씁니다. 같은 태스크가 재시도·투기 실행으로 두 번 돌아도 서로 덮어쓰지 않습니다.
2. 드라이버의 `OutputCommitCoordinator`가 태스크마다 시도 하나만 커밋을 허가합니다. 그래서 같은 데이터가 두 번 들어가지 않습니다.
3. 작업 커밋은 파일 이름 바꾸기입니다. HDFS·로컬 디스크에서는 빠르지만 S3 같은 객체 저장소는 이름 바꾸기가 "복사 + 삭제"라 느리고 원자적이지 않습니다. 그래서 객체 저장소에서는 S3A 커미터(magic·staging)나 Delta·Iceberg 같은 테이블 형식을 씁니다.
4. 작업이 실패하면 드라이버가 `_temporary`를 지웁니다. 최종 폴더에는 아무 파일도 생기지 않고 `_SUCCESS`도 없습니다(LAB 8-2).

## 4. 기능 한눈에

| 하고 싶은 것 | 코드·설정 |
| --- | --- |
| 저장 모드 | `.mode("append" / "overwrite" / "ignore" / "errorifexists")` |
| 파티션 폴더로 쓰기 | `.partitionBy("dt")` |
| 파티션 값마다 파일 1개 | `df.repartition("dt").write.partitionBy("dt")` |
| 파일당 최대 행 수 | `.option("maxRecordsPerFile", 1_000_000)` 또는 `spark.sql.files.maxRecordsPerFile` |
| 쓴 파티션만 덮어쓰기 | `spark.sql.sources.partitionOverwriteMode=dynamic`, SQL `INSERT OVERWRITE ... PARTITION` |
| 테이블로 저장 | `.saveAsTable("이름")`, 외부 테이블은 `.option("path", 경로)` 추가 |
| 테이블 정보 | `DESCRIBE TABLE EXTENDED 이름`(Type·Location·Bucket) |
| 버킷 테이블 | `.bucketBy(4, "cust").sortBy("cust").saveAsTable(...)` |
| 버킷 조인 사용 여부 | `spark.sql.sources.bucketing.enabled`(기본 true), 계획에 `Exchange` 없음 확인 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　쓰기 작업 수와 날짜 분할 → 날짜별 파일 수와 전체 데이터 건수

1. **Skydive에 요청** “이 실습에서 ‘쓰기 작업 수와 날짜 분할’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 8-1. 출력 파일 수 맞히기’입니다.
3. **결과 확인** **날짜별 파일 수와 전체 데이터 건수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 쓰기 스테이지 태스크가 50개이고, 각 태스크가 날짜 30개를 모두 만나면 partitionBy("dt")의 출력 파일은 몇 개인가요? 날짜마다 파일 2개로 줄이려면?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의](00-overview-first-job.md)의 `lab_up`이 끝난 상태에서 저장소 루트에서 실행합니다. 모든 LAB은 로컬(`local[2]`)이라 비용 $0입니다.

```bash
source data-processing/spark/labs/env.sh
```

### LAB 8-1. 출력 파일 수 맞히기

주문 12만 건을 날짜별로 똑같이 나눠 하루에 4만 건씩 준비했습니다. 아래에서 `src`는 매번 같습니다. 달라지는 부분은 `write`가 있는 세 줄입니다.

| 결과 폴더 | 이번에 바꾸는 조건 | 실행 전에 떠올려 볼 질문 |
| --- | --- | --- |
| `rr4` | 네 태스크에 주문을 고루 나눕니다 | 네 태스크가 모두 사흘치를 받으면 하루 폴더에 파일이 몇 개 생길까요? |
| `bydt` | 같은 날짜의 주문을 같은 태스크로 모읍니다 | 하루 폴더에 쓰는 태스크가 하나라면요? |
| `maxrec` | 원래 두 태스크를 쓰고 한 파일에 최대 5천 건만 넣습니다 | 태스크마다 하루치 2만 건을 몇 파일로 나눠야 할까요? |

```bash
spy <<'PY'
import os
from pyspark.sql import functions as F
from lab_session import session, workdir
d = workdir("l08")
spark = session()
src = spark.range(0, 120_000, 1, 2).select(
    F.date_add(F.lit("2026-12-01").cast("date"), (F.col("id") % 3).cast("int")).alias("dt"),
    (F.col("id") % 1000).alias("cust"), (F.col("id") % 97).alias("amt"))
src.repartition(4).write.partitionBy("dt").parquet(str(d / "rr4"))
src.repartition("dt").write.partitionBy("dt").parquet(str(d / "bydt"))
src.write.option("maxRecordsPerFile", 5000).partitionBy("dt").parquet(str(d / "maxrec"))
for name in ["rr4", "bydt", "maxrec"]:
    parts = [os.path.join(r, f) for r, _, fs in os.walk(d / name) for f in fs if f.startswith("part-")]
    dirs = {os.path.basename(os.path.dirname(p)) for p in parts}
    print(f"{name:7s} part 파일 {len(parts):2d}개 | 폴더 {len(dirs)}개 | _SUCCESS {'있음' if (d / name / '_SUCCESS').exists() else '없음'}")
print("파일 안의 열:", spark.read.parquet(next(str(p) for p in (d / "bydt").glob("dt=*/part-*.parquet"))).columns)
PY
```

예상 출력:

<!-- lab: expect -->
```text
rr4     part 파일 12개 | 폴더 3개 | _SUCCESS 있음
bydt    part 파일  3개 | 폴더 3개 | _SUCCESS 있음
maxrec  part 파일 24개 | 폴더 3개 | _SUCCESS 있음
파일 안의 열: ['cust', 'amt']
```

세 줄 모두 폴더는 세 개인데 파일 수는 다릅니다. **폴더는 날짜 종류를 세고, 파일은 각 태스크가 그 폴더에 쓴 개수를 더하면** 됩니다.

- ① 태스크 4개가 모두 날짜 3종을 만나므로 4 × 3 = 12개입니다. 만약 어느 태스크가 이틀치만 받았다면 그 태스크가 쓰는 파일은 두 개로 줄어듭니다.
- ② `repartition("dt")`는 같은 날짜를 한 태스크로 모으므로 날짜마다 파일 하나, 3개입니다. 대신 같은 날짜의 주문을 모으는 과정에서 데이터가 이동합니다. 하루에 주문이 몰린다면 그 날짜를 맡은 태스크 하나가 늦게 끝날 수도 있습니다([03강](03-shuffle-joins.md)).
- ③ 태스크 2개 × 날짜 3개 × (20,000행 ÷ 5,000행) = 24개입니다. `maxRecordsPerFile`은 큰 파일을 쪼갤 뿐 작은 파일을 합치지는 않습니다.
- 파티션 열 `dt`는 파일 안에 없고 폴더 이름에만 있습니다. 읽을 때 폴더 이름에서 다시 붙입니다.

### LAB 8-2. 쓰는 중의 `_temporary`와 실패한 쓰기

첫 행에서 4초 쉬는 UDF로 쓰기를 느리게 만들고, 그동안 출력 폴더를 0.2초마다 들여다봅니다. 그다음 중간에 실패하는 쓰기를 해 봅니다.

```bash
spy <<'PY'
import os, re, threading, time
from pyspark.sql import functions as F
from lab_session import session, workdir
d = workdir("l08")
spark = session()

@F.udf("long")
def slow(x):
    if x == 0:
        time.sleep(4)
    return x

def mask(p):
    p = re.sub(r"attempt_\w+", "attempt_<ID>", p)
    p = re.sub(r"task_\d+_\d+_m_0*(\d+)", r"task_<ID>_m_\1", p)
    return re.sub(r"part-(\d+)-[0-9a-f-]+-c000", r"part-\1-<UUID>", p)

job = threading.Thread(target=lambda: spark.range(0, 1000, 1, 2).select(slow("id").alias("id")).write.parquet(str(d / "out")))
job.start()
seen = set()
while job.is_alive():
    for r, _, fs in os.walk(d / "out"):
        seen |= {mask(os.path.relpath(os.path.join(r, f), d / "out")) for f in fs if not f.endswith(".crc")}
    time.sleep(0.2)
job.join()
print("쓰는 중에 보인 파일:")
for p in sorted({re.sub(r"part-(\d+)-<UUID>", r"part-<N>-<UUID>", p) if "attempt_" in p else p for p in seen}):
    print(" ", p)
print("끝난 뒤:", [mask(f) for f in sorted(os.listdir(d / "out")) if not f.endswith(".crc")])

@F.udf("long")
def boom(x):
    if x == 100_000:
        raise ValueError("의도한 실패")
    return x

try:
    spark.range(0, 120_000, 1, 2).select(boom("id").alias("id")).write.parquet(str(d / "failed"))
except Exception as e:
    print("쓰기 실패:", "의도한 실패" in str(e))
print("실패한 폴더 내용:", sorted(os.listdir(d / "failed")))
PY
```

예상 출력:

<!-- lab: expect -->
```text
쓰는 중에 보인 파일:
  _temporary/0/_temporary/attempt_<ID>/part-<N>-<UUID>.snappy.parquet
  _temporary/0/task_<ID>_m_1/part-00001-<UUID>.snappy.parquet
끝난 뒤: ['_SUCCESS', 'part-00000-<UUID>.snappy.parquet', 'part-00001-<UUID>.snappy.parquet']
쓰기 실패: True
실패한 폴더 내용: []
```

- 0.2초 간격으로 보므로 태스크 0이 커밋된 직후의 `task_<ID>_m_0/` 줄이 함께 보일 때도 있습니다(예상 출력은 빠져도 통과).
- 쓰는 동안 파일은 `_temporary/0/_temporary/attempt_.../`(시도 폴더)에 먼저 생기고, 태스크가 커밋되면 `_temporary/0/task_.../`로 옮겨집니다. 태스크 1은 금방 끝나 커밋됐고, 태스크 0은 4초 동안 시도 폴더에 머물렀습니다.
- 작업 커밋이 끝나야 `part-*`가 최종 폴더에 나타나고 `_SUCCESS`가 생깁니다. 다른 작업이 이 폴더를 읽을 때 `_temporary`와 `_`로 시작하는 파일은 무시합니다.
- 실패한 작업은 `_temporary`까지 지워 **빈 폴더**만 남깁니다. 이미 끝난 태스크 0의 파일도 최종 폴더로 옮겨지지 않았습니다. 반쪽 결과가 보이지 않는다는 뜻이지만, `append` 중에 실패한 경우 폴더에 원래 있던 파일은 그대로입니다.

### LAB 8-3. static vs dynamic 덮어쓰기

12월 2일의 금액을 모두 0으로 정정해야 한다고 가정합니다. 2일 주문만 골라 같은 경로에 덮어쓰면 될 것 같습니다. 그런데 2일만 골랐다는 건 **쓰려는 데이터의 범위**입니다. Spark가 기존 데이터를 어디까지 지울지는 별도 설정이 정합니다.

실습 전용 폴더에서 두 설정을 비교합니다. 출력에서 2일 합계가 0인지 확인한 뒤, 1일과 3일 폴더도 그대로 남았는지 꼭 확인하세요.

```bash
spy <<'PY'
import os
from pyspark.sql import functions as F
from lab_session import session, workdir
d = workdir("l08")
spark = session()
src = spark.range(0, 120_000, 1, 2).select(
    F.date_add(F.lit("2026-12-01").cast("date"), (F.col("id") % 3).cast("int")).alias("dt"),
    (F.col("id") % 97).alias("amt"))
fix = src.where("dt = DATE'2026-12-02'").withColumn("amt", F.lit(0))   # 12-02만 다시 계산했다고 가정
for mode in ["static", "dynamic"]:
    src.write.mode("overwrite").partitionBy("dt").parquet(str(d / "t"))
    spark.conf.set("spark.sql.sources.partitionOverwriteMode", mode)
    fix.write.mode("overwrite").partitionBy("dt").parquet(str(d / "t"))
    rows = spark.read.parquet(str(d / "t")).groupBy("dt").agg(F.sum("amt").alias("s")).orderBy("dt").collect()
    print(f"{mode:7s} 남은 폴더: {sorted(x for x in os.listdir(d / 't') if x.startswith('dt='))}")
    print(f"{'':7s} 날짜별 합: {[(str(r.dt), r.s) for r in rows]}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
static  남은 폴더: ['dt=2026-12-02']
        날짜별 합: [('2026-12-02', 0)]
dynamic 남은 폴더: ['dt=2026-12-01', 'dt=2026-12-02', 'dt=2026-12-03']
        날짜별 합: [('2026-12-01', 1919871), ('2026-12-02', 0), ('2026-12-03', 1919846)]
```

- 기본(static)에서는 **12-01·12-03 폴더가 사라졌습니다.** 하루치를 고치려다 테이블 전체를 지운 것입니다. 운영 사고로 가장 흔한 쓰기 실수입니다.
- dynamic에서는 이번에 쓴 12-02 폴더만 바뀌고 나머지는 그대로입니다. 매일 그날 파티션만 다시 쓰는 배치라면 세션이나 작업 설정에 dynamic을 켜 둡니다.
- dynamic 덮어쓰기는 커밋 때 파티션 폴더를 통째로 바꾸므로, 같은 파티션을 동시에 두 작업이 쓰면 결과가 섞일 수 있습니다. 동시 쓰기와 원자적 교체가 필요하면 Delta·Iceberg의 `replaceWhere`·`MERGE`를 씁니다([Databricks 코스](../../databricks/README.md)).

### LAB 8-4. 관리형 테이블과 외부 테이블

```bash
spy <<'PY'
from pyspark.sql import functions as F
from lab_session import session, workdir, WORK
d = workdir("l08")
spark = session()
import shutil
for t in ["sales_managed", "sales_ext"]:   # 다시 실행할 때 정리(이 LAB 카탈로그는 세션마다 비어 있고 폴더만 남음)
    spark.sql(f"DROP TABLE IF EXISTS {t}")
    shutil.rmtree(WORK / "warehouse" / t, ignore_errors=True)
src = spark.range(0, 1000, 1, 2).select((F.col("id") % 10).alias("cust"), F.col("id").alias("amt"))
src.write.saveAsTable("sales_managed")
src.write.option("path", str(d / "ext")).saveAsTable("sales_ext")
for t in ["sales_managed", "sales_ext"]:
    info = {r.col_name: r.data_type for r in spark.sql(f"DESCRIBE TABLE EXTENDED {t}").collect()}
    print(f"{t:13s} Type={info['Type']:8s} Location={info['Location'].replace(WORK.as_uri().rstrip('/'), '<WORK>').replace('file:' + str(WORK), '<WORK>')}")
spark.sql("DROP TABLE sales_managed")
spark.sql("DROP TABLE sales_ext")
print("DROP 뒤 관리형 폴더:", (WORK / "warehouse" / "sales_managed").exists())
print("DROP 뒤 외부 폴더:", (d / "ext").exists(), "| 다시 읽은 행:", spark.read.parquet(str(d / "ext")).count())
PY
```

예상 출력:

<!-- lab: expect -->
```text
sales_managed Type=MANAGED  Location=<WORK>/warehouse/sales_managed
sales_ext     Type=EXTERNAL Location=<WORK>/l08/ext
DROP 뒤 관리형 폴더: False
DROP 뒤 외부 폴더: True | 다시 읽은 행: 1000
```

- 위치를 주지 않은 테이블은 웨어하우스 폴더 아래 테이블 이름 폴더에 저장되는 관리형(`MANAGED`)입니다. `DROP TABLE`하면 카탈로그 항목과 함께 **파일도 삭제**됩니다.
- `path`를 준 테이블은 외부(`EXTERNAL`)입니다. `DROP TABLE` 뒤에도 파일이 남아 경로로 다시 읽을 수 있습니다. 여러 엔진(Spark·Trino·Hive)이 같은 파일을 공유하거나, 테이블을 실수로 지워도 데이터는 지켜야 할 때 씁니다.
- 이 LAB의 카탈로그는 세션 메모리(`spark.sql.catalogImplementation=in-memory`)라 세션이 끝나면 테이블 목록도 사라집니다. 운영에서는 Hive 메타스토어(`enableHiveSupport()`)나 Unity Catalog가 목록을 유지합니다.

### LAB 8-5. 버킷 테이블 조인에서 셔플이 사라진다

같은 데이터를 버킷 테이블 두 개와 일반 테이블 두 개로 저장하고, `cust`로 조인한 계획의 `Exchange`(셔플) 수를 셉니다. 브로드캐스트 조인을 꺼서 정렬 병합 조인을 강제합니다.

```bash
spy <<'PY'
import os
from pyspark.sql import functions as F
from lab_session import session, WORK
spark = session(conf={"spark.sql.autoBroadcastJoinThreshold": "-1"})
import shutil
for t in ["b1", "b2", "n1", "n2"]:   # 다시 실행할 때 정리
    spark.sql(f"DROP TABLE IF EXISTS {t}")
    shutil.rmtree(WORK / "warehouse" / t, ignore_errors=True)
src = spark.range(0, 120_000, 1, 2).select((F.col("id") % 1000).alias("cust"), (F.col("id") % 97).alias("amt"))
src.write.bucketBy(4, "cust").sortBy("cust").saveAsTable("b1")
src.write.bucketBy(4, "cust").saveAsTable("b2")
src.write.saveAsTable("n1")
src.write.saveAsTable("n2")

def ops(df):
    df.count()   # AQE 최종 계획을 얻으려고 한 번 실행
    text = df._jdf.queryExecution().executedPlan().toString()
    return text.count("Exchange"), text.count("SortMergeJoin")

for a, b in [("b1", "b2"), ("n1", "n2")]:
    j = spark.table(a).join(spark.table(b), "cust")
    ex, smj = ops(j)
    print(f"{a}⋈{b}: Exchange {ex}개, SortMergeJoin {smj}개, 결과 {j.count()}행")
print("b1 버킷 파일:", sum(f.startswith("part-") for f in os.listdir(WORK / "warehouse" / "b1")))
print(spark.sql("DESCRIBE TABLE EXTENDED b1").where("col_name in ('Num Buckets', 'Bucket Columns', 'Sort Columns')").collect())
PY
```

예상 출력:

<!-- lab: expect -->
```text
b1⋈b2: Exchange 0개, SortMergeJoin 1개, 결과 14400000행
n1⋈n2: Exchange 2개, SortMergeJoin 1개, 결과 14400000행
b1 버킷 파일: 8
[Row(col_name='Num Buckets', data_type='4', comment=''), Row(col_name='Bucket Columns', data_type='[`cust`]', comment=''), Row(col_name='Sort Columns', data_type='[`cust`]', comment='')]
```

- 일반 테이블 조인은 양쪽을 `cust`로 셔플(`Exchange` 2개)한 뒤 정렬 병합합니다. 버킷 테이블은 이미 `cust` 해시로 4개 버킷에 나뉘어 있어 같은 번호 버킷끼리 바로 조인하므로 `Exchange`가 0개입니다. 결과 행 수는 같습니다.
- 버킷 파일은 쓰기 태스크 2개 × 버킷 4개 = 8개입니다. 버킷 수가 많고 쓰기 태스크도 많으면 파일이 곱으로 늘어나므로, 쓰기 전에 `repartition(4, "cust")`로 태스크를 버킷 수에 맞추기도 합니다.
- 버킷 정보는 카탈로그에만 있습니다. 같은 파일을 경로(`spark.read.parquet`)로 읽으면 버킷을 모르므로 다시 셔플합니다. 그래서 `bucketBy`는 `saveAsTable`에서만 됩니다. Spark 버킷과 Hive 버킷은 해시 함수가 달라 서로 호환되지 않습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 출력 파일 수가 태스크 × 파티션 값으로 불어남 | 태스크가 만난 파티션 값마다 파일을 엶 | 쓰기 전 `repartition(파티션 열)` 또는 `repartition(N, 파티션 열)`, AQE가 합친 파티션 수 확인 |
| `overwrite` 기본이 폴더 전체 교체 | static 모드 | `partitionOverwriteMode=dynamic`, 또는 테이블 형식의 `replaceWhere` |
| 객체 저장소에서 커밋이 느리고 원자적이지 않음 | 이름 바꾸기 = 복사 + 삭제 | S3A 커미터, Delta·Iceberg 테이블 형식 |
| `append` 실패 시 재실행하면 중복 | 앞서 성공한 작업 파일은 남아 있음 | 멱등 쓰기(파티션 덮어쓰기), 테이블 형식 트랜잭션 |
| 관리형 테이블 `DROP` = 데이터 삭제 | 카탈로그가 파일 수명을 소유 | 중요한 데이터는 외부 테이블 또는 휴지통·스냅샷([Hadoop 07 강의](../../hadoop/lessons/07-operations-incidents.md)) |
| 버킷은 테이블로 읽을 때만 효과 | 버킷 정보가 카탈로그에만 있음 | 같은 카탈로그로 읽기. 버킷 수를 바꾸려면 다시 쓰기 |
| 파티션 열이 너무 다양하면 작은 파일·폴더 폭증 | 값마다 폴더 | 카디널리티 낮은 열(날짜)만 파티션, 나머지는 정렬·버킷·Z-order |

## 7. 문제 해결

| 증상 | 원인 | 확인 |
| --- | --- | --- |
| 출력 파일이 수만 개 | 태스크 수 × 파티션 값 | 쓰기 스테이지 태스크 수(UI), `repartition` 추가 |
| 하루치를 썼는데 다른 날짜가 사라짐 | static 덮어쓰기 | `spark.conf.get("spark.sql.sources.partitionOverwriteMode")` |
| 출력 폴더에 `_temporary`가 남아 있음 | 드라이버가 정리 전에 강제 종료 | 같은 경로로 다시 쓰기 전에 지움. 하류 작업은 `_SUCCESS`를 확인 |
| `path ... already exists` | 저장 모드 기본 `errorifexists` | `.mode("overwrite")` 또는 `append` |
| 버킷 조인인데 `Exchange`가 있음 | 버킷 수가 다름, 경로로 읽음, 조인 키가 버킷 열과 다름 | `DESCRIBE TABLE EXTENDED`의 `Num Buckets`, 계획의 `FileScan ... Bucketed: true` |
| `DROP TABLE` 뒤 데이터가 남음/사라짐 | 외부/관리형 | `DESCRIBE TABLE EXTENDED`의 `Type` |

## 확인 문제

1. 쓰기 스테이지 태스크가 50개이고, 각 태스크가 날짜 30개를 모두 만나면 `partitionBy("dt")`의 출력 파일은 몇 개인가요? 날짜마다 파일 2개로 줄이려면?
2. 작업이 중간에 실패했을 때 출력 폴더에 `_SUCCESS`가 없는 이유는?
3. 매일 그날 파티션만 다시 쓰는 배치에 `overwrite`를 기본 설정으로 쓰면 무슨 일이 생기나요?
4. 관리형 테이블과 외부 테이블 중 여러 엔진이 같은 데이터를 공유할 때 어느 쪽이 안전한가요?
5. 버킷 4개 테이블과 버킷 8개 테이블을 조인하면 셔플이 사라지나요?

<details><summary>답 보기</summary>

1. 50 × 30 = 1,500개입니다. `repartition(60, "dt")`처럼 날짜 해시로 나누면 날짜마다 태스크가 1~2개만 맡게 되고(해시 충돌에 따라 다름), 정확히 2개씩이 필요하면 `repartition("dt", 보조열)` 후 `maxRecordsPerFile`을 함께 씁니다.
2. `_SUCCESS`는 작업 커밋의 마지막 단계에서 만듭니다. 작업이 실패하면 작업 커밋 대신 중단(abort)이 실행되어 `_temporary`만 지웁니다.
3. static 모드라 그날 파티션을 제외한 모든 날짜 폴더가 지워집니다. `partitionOverwriteMode=dynamic`을 켜야 합니다.
4. 외부 테이블입니다. 한 엔진에서 `DROP TABLE`을 해도 파일이 남습니다.
5. 버킷 수가 다르면 Spark는 기본적으로 한쪽(또는 양쪽)을 다시 셔플합니다. 배수 관계일 때 버킷을 합쳐 쓰는 기능(`spark.sql.bucketing.coalesceBucketsInJoin.enabled`, 기본 false)을 켜면 8개 쪽을 4개로 합쳐 셔플 없이 조인할 수 있습니다.

</details>

---

[← 07 연구·캡스톤](07-research-capstone.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)
