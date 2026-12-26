# 07. Spark 소스에서 실험 결과의 근거 찾기

[← 06 운영·배포](06-operations.md) · [학습 순서](../learning-path.md) · [다음: 08 테이블·쓰기 →](08-tables-writes.md)

[04강](04-memory-io.md)에서 메모리를 512MB로 정했는데 계산과 저장에 함께 쓰는 공간은 약 127MB만 보였습니다. 다른 컴퓨터에서도 같은 결과가 나올까요? 버전을 바꾸면 어떨까요?

관찰한 숫자 하나로는 어디까지 같은 결과를 기대해도 될지 알기 어렵습니다. 실행 중인 Spark와 같은 버전의 소스 코드에서 계산식을 찾아봅니다. 그 식으로 설정 하나를 바꿨을 때의 결과를 미리 계산해 두면, 다음 실험에서 설명이 맞았는지 확인할 수 있습니다.

[용어 사전](../glossary.md) · [소스·논문 지도](../source-reading.md) · [Apache Spark 소스(태그 v4.3.0)](https://github.com/apache/spark/tree/v4.3.0) · [RDD 논문(NSDI 2012)](https://www.usenix.org/conference/nsdi12/technical-sessions/presentation/zaharia) · [Spark SQL 논문(SIGMOD 2015)](https://people.csail.mit.edu/matei/papers/2015/sigmod_spark_sql.pdf) · [Structured Streaming 논문(SIGMOD 2018)](https://people.eecs.berkeley.edu/~matei/papers/2018/sigmod_structured_streaming.pdf)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 실행 중인 Spark 4.3.0과 같은 태그의 소스를 필요한 파일만 내려받아 규칙·기본값을 찾습니다.
- 소스에서 읽은 스큐 판정식으로 "분할된다/안 된다"를 예측하고 실험으로 확인합니다.
- 문서 말뭉치 중복 제거·분할 누수 검사 파이프라인을 오라클과 대조하는 캡스톤 뼈대를 실행합니다.
- 논문 주장을 원리 시연·선택 재현·전체 재현으로 나눠 완료 범위를 표시합니다.

<a id="sp13"></a>

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 고정 태그 소스 | 같은 판의 설계도 | 실행하는 JAR와 같은 릴리스 태그(`v4.3.0`)의 소스. 다른 버전 소스로 동작을 설명하면 틀릴 수 있음 |
| 희소 체크아웃(sparse checkout) | 설계도에서 필요한 장만 복사 | 리포지토리 전체 대신 지정한 파일만 내려받는 git 기능 |
| 오라클(oracle) | 정답지 | 최적화한 코드와 별개로 손으로 계산하거나 다른 방법으로 구해 둔 비교용 결과 |
| 반증 가능한 가설 | 틀리면 틀렸다고 알 수 있는 예측 | "X 조건이면 Y가 관측되고, 아니면 관측되지 않는다" 형태. 관측되지 않아야 할 것을 미리 적음 |
| 대조군(control) | 비교용 그대로 둔 반 | 바꾼 변수 하나 외에는 같은 실험. 효과가 그 변수 때문임을 보여 줌 |
| 회귀 테스트(regression test) | 고친 뒤 다시 깨지지 않는지 시험 | 수정 전에 실패하고 수정 후 통과해야 의미가 있는 테스트 |
| 지문(fingerprint) | 도장 | 입력·출력 내용의 해시. 같은 실험인지 확인하는 근거 |
| 분할 누수(split leakage) | 시험 문제가 연습 문제에 섞임 | 같은 내용의 문서가 학습 세트와 평가 세트에 동시에 들어가는 것 |
| 격리(quarantine) | 검수 보류 창고 | 규칙 위반 입력을 버리지 않고 따로 모아 개수·이유를 남기는 것 |
| 매니페스트(manifest) | 실험 명세서 | 코드·Spark·Java·Python 버전, 설정, 입력 지문을 적은 파일 |

## 2. 구조

**그림 7-1. 물리 구조: 연구 실험 한 건이 쓰는 위치(한 호스트)**

```mermaid
flowchart TB
    subgraph HOST["호스트"]
        subgraph WS["lab-workspaces/"]
            SRC[("spark/src<br/>태그 v4.3.0 희소 체크아웃")]
            VENV[("spark-venv<br/>pyspark 4.3.0 JAR")]
            RUN[("spark/l07<br/>입력 · 출력 · manifest.json")]
        end
        PY["실험 코드 (spy)<br/>가설 · 대조군 · 오라클"]
        JVM["Spark JVM (local 모드, 스레드 2개)"]
    end
    GH["GitHub apache/spark"]
    GH -->|"git clone --filter=blob:none --sparse"| SRC
    PY -->|"규칙·기본값 읽기"| SRC
    PY -->|"실행"| JVM
    VENV -.->|"같은 버전인지 확인"| SRC
    JVM -->|"결과 쓰기"| RUN
    PY -->|"오라클 대조"| RUN
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class PY,JVM proc
    class SRC,VENV,RUN store
    class GH ext
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 희소 체크아웃 | 설명할 클래스만 내려받음(수 MB). 커밋 해시를 기록 |
| venv의 JAR | 실제로 실행되는 코드. 소스 태그와 버전이 같아야 소스로 동작을 설명할 수 있음 |
| 실행 폴더 | 실행마다 새로 만들고 입력·출력·매니페스트를 함께 보관 |

**그림 7-2. 논리 구조: 현상 → 가설 → 소스 → 실험 → 결론**

```mermaid
flowchart LR
    OBS["관찰한 현상<br/>예: 스큐 분할 1개"] -->|"최소 재현으로 줄이기"| FIX["고정 입력 + 기대값"]
    FIX -->|"진입점부터 추적"| SRC["소스의 조건<br/>getSkewThreshold"]
    SRC -->|"틀릴 수 있는 예측"| HYP["가설 + 관측되지 않아야 할 것"]
    HYP -->|"변수 하나만 바꿈"| EXP["실험군 · 대조군"]
    EXP -->|"정답 불변 확인"| ORA[("오라클 대조")]
    EXP -->|"예측과 비교"| CON["채택 · 기각 · 범위 표시"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class ORA store
```

## 3. 동작 흐름

### 3-1. 소스에서 규칙을 찾아 실험하기까지

**그림 7-3. 동작 흐름: 연구 한 건의 순서**

```mermaid
sequenceDiagram
    autonumber
    participant R as 연구자
    participant S as 소스 (v4.3.0)
    participant X as Spark 실행
    participant O as 오라클
    R->>X: 현상 재현 (03 LAB 3-5: 스큐 분할 1개)
    R->>S: 공개 진입점부터 추적 (AQE 규칙 목록 → OptimizeSkewedJoin)
    S-->>R: 판정식: 크기 > max(임계값, 중앙값 × 계수)
    R->>R: 예측: 계수를 100으로 올리면 분할 0개
    R->>X: 실험군(계수 100) · 대조군(계수 5)
    X-->>R: 분할 수 · 결과 합계
    R->>O: 결과 합계 대조
    O-->>R: 두 조건 모두 정답 동일
    R->>R: 가설 채택, 적용 범위(이 버전·이 조인 형태) 기록
```

### 3-2. 논문 주장을 다루는 세 단계

**이 실습에서 확인하는 주장**

| 논문 | 읽을 주장 | ① 원리 시연(이 코스 LAB) |
| --- | --- | --- |
| [RDD, NSDI 2012](https://www.usenix.org/conference/nsdi12/technical-sessions/presentation/zaharia) | 계보로 잃은 파티션을 재계산 | [01 LAB 1-6](01-execution-model.md#lab-1-6-재계산과-부수-효과-누산기와-태스크-재시도), [06 LAB 6-3](06-operations.md#lab-6-3-작업-중-실행기-하나를-강제-종료) |
| [Spark SQL, SIGMOD 2015](https://people.csail.mit.edu/matei/papers/2015/sigmod_spark_sql.pdf) | 규칙 기반 확장 가능한 최적화기 | [02 LAB 2-1](02-sql-catalyst.md#lab-2-1-네-단계-계획에서-규칙이-바꾼-곳-찾기) |
| [Structured Streaming, SIGMOD 2018](https://people.eecs.berkeley.edu/~matei/papers/2018/sigmod_structured_streaming.pdf) | 증분 실행 + 오프셋·커밋 로그로 정확히 한 번 | [05 LAB 5-4](05-structured-streaming.md#lab-5-4-foreachbatch-재실행-중복과-멱등-쓰기) |

**논문을 더 재현하려면**

| 논문 | ② 선택 재현 | ③ 전체 재현 |
| --- | --- | --- |
| [RDD, NSDI 2012](https://www.usenix.org/conference/nsdi12/technical-sessions/presentation/zaharia) | 다중 노드에서 노드 장애 후 재계산 시간 | 논문의 클러스터·작업 부하 |
| [Spark SQL, SIGMOD 2015](https://people.csail.mit.edu/matei/papers/2015/sigmod_spark_sql.pdf) | 사용자 규칙 추가(`spark.sql.extensions`) | TPC-DS 비교 |
| [Structured Streaming, SIGMOD 2018](https://people.eecs.berkeley.edu/~matei/papers/2018/sigmod_structured_streaming.pdf) | Kafka 소스 + 트랜잭션 싱크 재시작 | 논문의 처리량 비교 |

로컬 LAB은 ①입니다. ②·③을 하지 않았다면 결과 보고서에 "원리 시연까지"라고 적습니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 명령 |
| --- | --- |
| 같은 태그 소스, 필요한 파일만 | `git clone --depth 1 --branch v4.3.0 --filter=blob:none --sparse ...` + `git sparse-checkout set --no-cone <경로>` |
| 설정 기본값 찾기 | `SQLConf.scala`에서 `buildConf("키")` … `createWithDefault` |
| AQE 규칙 찾기 | `sql/core/.../execution/adaptive/` (`OptimizeSkewedJoin`, `CoalesceShufflePartitions`) |
| 최적화 규칙 찾기 | `sql/catalyst/.../optimizer/` (`EliminateOuterJoin`은 `joins.scala`) |
| 실행 중인 버전 확인 | `spark.version`, `pyspark.__version__` |
| 결과 양방향 비교 | `a.exceptAll(b).count() == 0 and b.exceptAll(a).count() == 0` |
| 내용 지문 | `F.sha2(F.col("content"), 256)` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　실행 계획의 연산자 이름 → 해당 연산을 구현한 소스와 관찰한 동작

1. **Skydive에 요청** “이 실습에서 ‘실행 계획의 연산자 이름’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 7-1. 실행 중인 버전의 소스에서 규칙 찾기’입니다.
3. **결과 확인** **해당 연산을 구현한 소스와 관찰한 동작**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** LAB 7-1에서 소스 커밋과 실행 중인 PySpark 버전을 같은 줄에 남기는 이유는?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-job.md#lab-0-1-환경-준비)의 터미널에서 시작합니다. LAB 7-1은 GitHub에서 파일 4개(수 MB)를 내려받습니다.

### LAB 7-1. 실행 중인 버전의 소스에서 규칙 찾기

```bash
SRC=lab-workspaces/spark/src
[ -d "$SRC/.git" ] || git clone -q --depth 1 --branch v4.3.0 --filter=blob:none --sparse \
  https://github.com/apache/spark "$SRC" 2>/dev/null
git -C "$SRC" sparse-checkout set --no-cone \
  /sql/core/src/main/scala/org/apache/spark/sql/execution/adaptive/OptimizeSkewedJoin.scala \
  /sql/catalyst/src/main/scala/org/apache/spark/sql/internal/SQLConf.scala \
  /sql/catalyst/src/main/scala/org/apache/spark/sql/catalyst/optimizer/joins.scala \
  /core/src/main/scala/org/apache/spark/memory/UnifiedMemoryManager.scala
echo "소스 커밋: $(git -C "$SRC" rev-parse --short=12 HEAD) | 실행 중인 PySpark: $(sparkpy -c 'import pyspark; print(pyspark.__version__)')"
echo "== 스큐 판정 임계값 (03 LAB 3-5)"
grep -n -A3 "def getSkewThreshold" "$SRC/sql/core/src/main/scala/org/apache/spark/sql/execution/adaptive/OptimizeSkewedJoin.scala"
grep -n -A8 'skewJoin.skewedPartitionFactor"' "$SRC/sql/catalyst/src/main/scala/org/apache/spark/sql/internal/SQLConf.scala" | grep -E "buildConf|createWithDefault"
echo "== outer → inner 규칙 (02 LAB 2-1)"
grep -n "^object EliminateOuterJoin" "$SRC/sql/catalyst/src/main/scala/org/apache/spark/sql/catalyst/optimizer/joins.scala"
echo "== 예약 메모리 (04 LAB 4-1)"
grep -n "RESERVED_SYSTEM_MEMORY_BYTES = " "$SRC/core/src/main/scala/org/apache/spark/memory/UnifiedMemoryManager.scala"
```

예상 출력:

<!-- lab: expect -->
```text
소스 커밋: 98bc0212c947 | 실행 중인 PySpark: 4.3.0
== 스큐 판정 임계값 (03 LAB 3-5)
65:  def getSkewThreshold(medianSize: Long): Long = {
66-    conf.getConf(SQLConf.SKEW_JOIN_SKEWED_PARTITION_THRESHOLD).max(
67-      (medianSize * conf.getConf(SQLConf.SKEW_JOIN_SKEWED_PARTITION_FACTOR)).toLong)
68-  }
1455:    buildConf("spark.sql.adaptive.skewJoin.skewedPartitionFactor")
1462-      .createWithDefault(5.0)
== outer → inner 규칙 (02 LAB 2-1)
158:object EliminateOuterJoin extends Rule[LogicalPlan] with PredicateHelper {
== 예약 메모리 (04 LAB 4-1)
264:  private val RESERVED_SYSTEM_MEMORY_BYTES = 300 * 1024 * 1024
```

- 커밋 해시(태그 `v4.3.0`)와 실행 중인 PySpark 버전을 같은 줄에 남깁니다. 버전이 다르면 아래 해석은 근거가 되지 않습니다.
- 스큐 판정 임계값은 `max(skewedPartitionThresholdInBytes, 중앙값 × skewedPartitionFactor)`입니다. 파티션 크기가 이 값보다 커야 스큐로 봅니다. 03 강의에서 "두 조건을 모두 넘어야 한다"고 한 근거입니다.
- 02 강의의 outer → inner 변환은 `EliminateOuterJoin` 규칙, 04 강의의 300MB는 `UnifiedMemoryManager`의 상수입니다.

### LAB 7-2. 소스의 조건으로 예측하고 대조군과 실험하기

**가설:** 임계값을 256KB로 낮춘 상태에서 계수를 100으로 올리면 `중앙값 × 100`이 가장 큰 파티션보다 커져 **분할이 0개**가 된다. 계수 5(기본)인 대조군은 분할 1개(03 LAB 3-5와 같음). **관측되지 않아야 할 것:** 계수 100에서의 분할, 두 조건의 합계 차이.

```bash
spy <<'PY'
from pyspark.sql import functions as F
from lab_session import session, workdir, sql_metrics
d = workdir("l07")
spark = session(ui=True, conf={"spark.sql.shuffle.partitions": "8", "spark.sql.autoBroadcastJoinThreshold": "-1",
                               "spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes": "256KB",
                               "spark.sql.adaptive.advisoryPartitionSizeInBytes": "128KB"})
spark.range(200_000).select(F.col("id").alias("order_id"),
    F.when(F.col("id") % 10 < 7, F.lit(0)).otherwise(F.col("id") % 1000).alias("cust"),
    (F.col("id") % 97).alias("amt")).write.parquet(str(d / "orders"))
spark.range(1000).select(F.col("id").alias("cust"), F.concat(F.lit("name-"), F.col("id")).alias("name")).write.parquet(str(d / "customers"))
o, c = spark.read.parquet(str(d / "orders")), spark.read.parquet(str(d / "customers"))
oracle = o.agg(F.sum("amt")).first()[0]                       # 조인 없이 계산한 독립 정답(모든 cust가 customers에 있음)
for label, factor in [("대조군 계수 5  ", "5"), ("실험군 계수 100", "100")]:
    spark.conf.set("spark.sql.adaptive.skewJoin.skewedPartitionFactor", factor)
    total = o.join(c, "cust").groupBy("name").agg(F.sum("amt").alias("s")).agg(F.sum("s")).first()[0]
    splits = [m.get("number of skewed partitions", "0") for _, m in
              sql_metrics(spark, ("number of skewed partitions", "number of partitions"), ops=("AQEShuffleRead",))]
    print(f"{label}: 스큐 파티션 {max(splits, key=int)}개 | 합계 {total} | 오라클과 같음 {total == oracle}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
대조군 계수 5  : 스큐 파티션 1개 | 합계 9599419 | 오라클과 같음 True
실험군 계수 100: 스큐 파티션 0개 | 합계 9599419 | 오라클과 같음 True
```

예측대로 계수 100에서는 분할이 사라졌고, 두 조건 모두 오라클(조인 없이 계산한 합계)과 같습니다. 이 결과가 말하는 범위는 "Spark 4.3.0, sort-merge inner join, 이 데이터 분포"까지입니다. 다른 조인 형태(예: 지원하지 않는 outer 쪽)나 다른 버전으로 일반화하려면 그 조건에서 다시 실험합니다.

<a id="sp14"></a>

### LAB 7-3. 캡스톤 뼈대: 말뭉치 중복 제거와 분할 누수 검사

문서 8개를 손으로 만듭니다. d2·d5는 내용이 같고 ID가 다른 **중복**, 일곱 번째 문서는 d1과 ID가 같은데 내용이 다른 **충돌**입니다. 오라클(손 계산): 충돌한 ID 1개의 행 2개를 격리, 남은 6행 중 고유 내용 5개.

```bash
spy <<'PY'
from pyspark.sql import functions as F, Window
from lab_session import session
spark = session()
docs = spark.createDataFrame([
    ("d1", "spark shuffles data between stages"), ("d2", "watermarks bound late data"),
    ("d3", "parquet stores columns"), ("d4", "aqe splits skewed partitions"),
    ("d5", "watermarks bound late data"), ("d6", "executors run tasks"),
    ("d1", "a different text with the same id"), ("d8", "drivers plan jobs")], "doc_id STRING, content STRING")
ORACLE = {"quarantined": 2, "kept": 6, "unique_content": 5}
h = docs.withColumn("h", F.sha2("content", 256))
conflict_ids = h.groupBy("doc_id").agg(F.countDistinct("h").alias("n")).filter("n > 1").select("doc_id")
quarantine = h.join(conflict_ids, "doc_id")
kept = h.join(conflict_ids, "doc_id", "left_anti")
dedup = kept.withColumn("r", F.row_number().over(Window.partitionBy("h").orderBy("doc_id"))).filter("r = 1")
got = {"quarantined": quarantine.count(), "kept": kept.count(), "unique_content": dedup.count()}
print("결과:", got, "| 오라클과 같음:", got == ORACLE)
print("격리된 ID:", sorted({r.doc_id for r in quarantine.collect()}), "| 중복으로 빠진 ID:", sorted({r.doc_id for r in kept.collect()} - {r.doc_id for r in dedup.collect()}))
def leakage(df, split_col):
    s = df.groupBy("h").agg(F.countDistinct(split_col).alias("n"))
    return s.filter("n > 1").count()
by_id = kept.withColumn("split", F.when(F.substring("doc_id", 2, 1).cast("int") >= 5, "eval").otherwise("train"))   # 뒤쪽 ID를 평가로
by_content = kept.withColumn("split", F.when(F.conv(F.substring("h", 1, 2), 16, 10).cast("int") % 4 == 0, "eval").otherwise("train"))
print("ID로 분할한 경우 누수 내용 수:", leakage(by_id, "split"), "| 내용 해시로 분할한 경우:", leakage(by_content, "split"))
print("결과 지문:", sorted(r.h[:8] for r in dedup.collect()))
PY
```

예상 출력:

<!-- lab: expect -->
```text
결과: {'quarantined': 2, 'kept': 6, 'unique_content': 5} | 오라클과 같음: True
격리된 ID: ['d1'] | 중복으로 빠진 ID: ['d5']
ID로 분할한 경우 누수 내용 수: 1 | 내용 해시로 분할한 경우: 0
결과 지문: ['2a528b29', '31991404', '70f38fc5', 'd02025d0', 'de8e9daf']
```

- 충돌한 `d1` 두 건은 어느 쪽이 맞는지 알 수 없으므로 둘 다 격리했습니다. 조용히 버리지 않고 개수와 ID를 남깁니다.
- `d5`는 `d2`와 내용이 같아 빠졌습니다(같은 내용 중 ID가 작은 것을 남김). 선택 규칙을 정해 두지 않으면 실행마다 다른 문서가 남을 수 있습니다.
- 누수 검사는 중복 제거 **전** 데이터(`kept`)로 합니다. "뒤쪽 ID(d5 이후)를 평가 세트로"처럼 ID로 나누면 같은 내용인 d2(학습)와 d5(평가)가 갈라져 누수 1건이 생깁니다. 내용 해시로 나누면 같은 내용은 항상 같은 쪽이라 누수가 구조적으로 0입니다.
- 결과 지문(내용 해시 앞 8자리)은 다음 실행과 비교할 근거입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 다른 버전 소스로 설명하면 틀림 | 기본값·규칙이 버전마다 바뀜(예: ANSI 기본값 4.0에서 변경, Python UDF Arrow 기본값) | 실행 JAR와 같은 태그, 커밋 해시 기록 |
| 비슷한 이름을 찾은 것 ≠ 호출 경로 증명 | 같은 이름의 다른 클래스·죽은 코드가 있음 | 진입점부터 호출 관계를 따라가고, 실험으로 확인 |
| 로컬 결과로 논문 수치를 재현했다고 할 수 없음 | 클러스터 규모·네트워크·작업 부하가 다름 | ①·②·③ 범위를 보고서에 표시 |
| 오라클을 최적화 코드로 만들면 같은 버그를 공유 | 같은 로직이면 같은 실수 | 손 계산·조인 없는 계산 등 독립 경로 |
| 합계만 비교하면 누락 + 중복이 상쇄될 수 있음 | 하나 빠지고 하나 두 번이면 합계가 같을 수 있음 | ID 단위 `exceptAll` 양방향 비교 |
| 행 순서는 계약이 아님 | 분산 실행은 순서를 보장하지 않음 | 정렬하거나 집합·멀티셋으로 비교 |
| 단일 실행 시간은 근거가 약함 | JIT·캐시·셔플 재사용 영향 | 새 DataFrame으로 여러 번, 최솟값·중앙값 |
| 큰 소스 빌드는 이 코스 범위 밖 | 전체 빌드에 수십 GB·시간 | 희소 체크아웃으로 읽기, 필요하면 별도 BUILD 환경 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `git clone`이 느리거나 큼 | `--filter=blob:none --sparse` 누락 | `du -sh lab-workspaces/spark/src` |
| 소스의 기본값과 실측이 다름 | 버전 불일치, 세션에서 덮어쓴 설정 | `spark.version`, `spark.conf.get(키)` |
| 실험군·대조군 차이가 없음 | 바꾼 변수가 그 경로에 닿지 않음(조건 미충족) | 소스의 조건식에 실제 값 대입, 계획의 해당 연산자 확인 |
| 오라클과 결과가 다름 | 정의 차이(NULL·중복 처리) 또는 실제 버그 | 작은 입력으로 줄여 행 단위 비교 |
| 실행마다 남는 문서가 다름 | 중복 중 하나를 고르는 규칙이 없음 | `row_number().over(... orderBy(...))`의 정렬 키 |

## 확인 문제

1. LAB 7-1에서 소스 커밋과 실행 중인 PySpark 버전을 같은 줄에 남기는 이유는?
2. 스큐 판정식이 `max(임계값, 중앙값 × 계수)`일 때, 임계값을 아주 낮추면 무엇이 판정을 좌우하나요?
3. 결과 합계가 오라클과 같으면 파이프라인이 맞다고 할 수 있나요?
4. 말뭉치를 학습·평가로 나눌 때 문서 ID 대신 내용 해시로 나누는 이유는?

<details><summary>답 보기</summary>

1. 소스로 동작을 설명하려면 실행되는 코드와 같은 버전이어야 합니다. 둘을 함께 기록해야 나중에 근거를 검증할 수 있습니다.
2. `중앙값 × 계수`가 더 커지므로 계수(와 중앙값)가 판정을 좌우합니다. LAB 7-2에서 계수 100이 분할을 없앤 이유입니다.
3. 아닙니다. 누락과 중복이 상쇄될 수 있으므로 ID 단위로 양방향 비교해야 합니다.
4. 같은 내용이 다른 ID로 여러 번 있을 수 있어 ID 분할은 같은 내용을 양쪽에 넣을 수 있습니다. 내용 해시로 나누면 같은 내용은 항상 같은 쪽에 들어가 누수가 구조적으로 0이 됩니다.

</details>

---

[← 06 운영·배포](06-operations.md) · [학습 순서](../learning-path.md) · [다음: 08 테이블·쓰기 →](08-tables-writes.md)
