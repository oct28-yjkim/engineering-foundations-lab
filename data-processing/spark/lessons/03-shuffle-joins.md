# 03. 셔플과 조인 — 세 줄과 네 줄을 연결했는데 다섯 줄이 됐다

[← 02 SQL·Catalyst](02-sql-catalyst.md) · [학습 순서](../learning-path.md) · [다음: 04 메모리·I/O →](04-memory-io.md)

왼쪽 표는 세 줄, 오른쪽 표는 네 줄인데 두 표를 연결하니 다섯 줄이 됐습니다. 이때 메모리를 늘리거나 설정을 바꾸기 전에 먼저 해 볼 일이 있습니다. 두 표에서 같은 값에 줄을 그어 짝을 세어 보는 겁니다.

양쪽에 `A`가 두 개씩 있으면 `A`만으로 이미 네 쌍이 나옵니다. 이렇게 몇 쌍을 만들어야 하는지 정하고 나면, 서로 다른 곳에 있는 짝을 어떻게 만날 수 있게 할지 생각할 수 있습니다. 작은 표를 통째로 보내는 방법과, 같은 값을 가진 행끼리 모으는 **셔플**을 비교해 봅니다.

[용어 사전](../glossary.md) · [공식 문서: 조인 전략 힌트·AQE](https://spark.apache.org/docs/4.3.0/sql-performance-tuning.html) · [셔플 동작](https://spark.apache.org/docs/4.3.0/rdd-programming-guide.html#shuffle-operations)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- 키별 행 수로 조인 결과 행 수를 미리 계산하고 실행 결과와 맞춥니다.
- 같은 조인이 크기 임계값·힌트에 따라 세 가지 전략으로 바뀌는 것과 셔플 바이트 차이를 봅니다.
- AQE가 셔플 파티션 200개를 실제 크기에 맞게 합치는 것을 태스크 수로 확인합니다.
- 한 키에 70%가 몰린 데이터에서 AQE 스큐 조인 분할과 수동 솔팅(salting)을 실행하고 결과가 같음을 검증합니다.

<a id="sp05"></a>

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 셔플(shuffle) | 반 전체가 번호순으로 자리 바꾸기 | 각 파티션에 흩어진 같은 키의 행을 한곳에서 처리할 수 있게 다시 나눠 보내는 과정 |
| Exchange | 자리 바꾸기 지시 | 물리 계획에서 셔플을 뜻하는 연산자(`hashpartitioning(key, N)`) |
| 카디널리티(cardinality) | 짝지어질 수 있는 쌍의 수 | 조인 결과 행 수. 키 k의 왼쪽 Lk행, 오른쪽 Rk행이면 Σ Lk×Rk |
| Broadcast Hash Join | 작은 명단을 모두에게 복사해 주기 | 작은 쪽을 드라이버가 모아 모든 실행기에 보내고, 큰 쪽은 셔플 없이 조인. 임계값 `spark.sql.autoBroadcastJoinThreshold`(기본 10MB) |
| Sort Merge Join | 양쪽을 번호순 정렬 후 나란히 맞추기 | 양쪽을 키로 셔플·정렬한 뒤 병합. 큰 테이블끼리의 기본 전략 |
| Shuffled Hash Join | 셔플 후 한쪽으로 해시표 만들기 | 셔플은 하되 정렬 대신 파티션별 해시표. 힌트나 AQE가 선택 |
| AQE(Adaptive Query Execution) | 중간 성적을 보고 반 편성을 다시 하기 | 셔플 스테이지가 끝날 때마다 실제 통계로 나머지 계획을 다시 최적화(4.x 기본 켜짐) |
| 파티션 합치기(coalesce) | 빈자리 많은 반 합치기 | 작은 셔플 파티션을 목표 크기(`advisoryPartitionSizeInBytes`, 기본 64MB)까지 묶어 태스크 수를 줄임 |
| 스큐(skew) | 한 반에만 학생이 몰림 | 특정 키에 행이 몰려 한 태스크만 오래 걸리는 상태(긴 꼬리) |
| 스큐 조인 분할 | 몰린 반을 둘로 나누기 | AQE가 큰 파티션을 여러 조각으로 쪼개고 상대편 파티션을 복제해 조인 |
| 솔팅(salting) | 몰린 학생에게 임시 번호 부여 | 뜨거운 키에 보조 키(salt)를 붙여 여러 파티션으로 흩고, 나중에 원래 키로 다시 합치기 |

## 2. 구조

**그림 3-1. 물리 구조: 실행기 2개 사이의 셔플(sort-based shuffle)**

```mermaid
flowchart TB
    subgraph E1["실행기 A"]
        M1["맵 태스크 0<br/>키 해시로 분류·정렬"]
        F1[("shuffle_0_0.data / .index<br/>로컬 디스크")]
        R1["리듀스 태스크 0<br/>파티션 0 읽기"]
    end
    subgraph E2["실행기 B"]
        M2["맵 태스크 1"]
        F2[("shuffle_0_1.data / .index")]
        R2["리듀스 태스크 1<br/>파티션 1 읽기"]
    end
    DRV["드라이버<br/>MapOutputTracker"]
    M1 -->|"쓰기"| F1
    M2 -->|"쓰기"| F2
    M1 -.->|"출력 위치·크기 등록"| DRV
    M2 -.->|"출력 위치·크기 등록"| DRV
    R1 -->|"로컬 읽기"| F1
    R1 -->|"네트워크 fetch"| F2
    R2 -->|"네트워크 fetch"| F1
    R2 -->|"로컬 읽기"| F2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class M1,M2,R1,R2 proc
    class F1,F2 store
    class DRV ctrl
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 맵 태스크 | 행을 대상 파티션 번호로 분류·정렬해 `.data` 파일 하나에 쓰고 `.index`에 파티션 경계를 기록 |
| 리듀스 태스크 | 모든 맵 출력에서 자기 파티션 구간만 읽음(같은 실행기면 로컬, 아니면 네트워크) |
| MapOutputTracker | 맵 출력 위치와 **파티션별 크기**를 보관. AQE는 이 크기로 합치기·분할을 결정 |
| 로컬 디스크 | `spark.local.dir`. 셔플 파일은 실행기가 살아 있는 동안 남아 재사용됨([01 LAB 1-3](01-execution-model.md#lab-1-3-같은-action을-두-번-셔플-재사용과-캐시)) |

**그림 3-2. 논리 구조: 조인 전략 선택 규칙(정적 + AQE)**

```mermaid
flowchart LR
    Q["등가 조인 쿼리"] -->|"힌트 있음"| HINT["힌트 우선<br/>BROADCAST · SHUFFLE_HASH · MERGE"]
    Q -->|"한쪽 추정 크기 ≤ 10MB"| BHJ["Broadcast Hash Join<br/>셔플 없음"]
    Q -->|"둘 다 큼"| SMJ["Sort Merge Join<br/>양쪽 셔플 + 정렬"]
    SMJ -.->|"AQE: 셔플 후 실제 크기가 작음"| BHJ
    SMJ -.->|"AQE: 파티션 하나가 중앙값 5배 + 256MB 초과"| SKEW["스큐 파티션 분할"]
    SMJ -.->|"AQE: 작은 파티션 다수"| COAL["파티션 합치기"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class HINT ctrl
```

## 3. 동작 흐름

### 3-1. Sort Merge Join과 AQE 재계획

**그림 3-3. 동작 흐름: 셔플 스테이지 완료 → 통계 → 재계획**

```mermaid
sequenceDiagram
    autonumber
    participant D as 드라이버 (AdaptiveSparkPlanExec)
    participant M as 맵 스테이지 (orders, customers)
    participant T as MapOutputTracker
    participant R as 조인 스테이지
    D->>M: 양쪽 셔플 스테이지 제출 (Exchange마다 쿼리 스테이지)
    M->>T: 파티션별 출력 크기 등록
    T-->>D: 크기 통계 (예: 파티션 5만 146,600행)
    D->>D: 규칙 적용: 합치기 · 스큐 분할 · broadcast 전환
    D->>R: 바뀐 계획으로 조인 스테이지 제출 (AQEShuffleRead)
    R-->>D: 결과
    Note over D: 끝난 뒤 explain은 isFinalPlan=true와 Initial Plan을 함께 보여 줌
```

<a id="sp06"></a>

### 3-2. 스큐 조인 분할

AQE는 조인 스테이지를 시작하기 전에 각 셔플 파티션 크기를 봅니다. 크기가 **중앙값 × `skewedPartitionFactor`(5)** 보다 크고 **`skewedPartitionThresholdInBytes`(256MB)** 보다 크면 그 파티션을 목표 크기(`advisoryPartitionSizeInBytes`) 단위로 쪼개고, 상대편의 같은 파티션을 조각 수만큼 복제해 조인합니다. 두 조건을 모두 넘어야 하므로 작은 실습 데이터에서는 임계값을 낮춰야 동작합니다(LAB 3-5).

## 4. 기능 한눈에

| 하고 싶은 것 | API·설정 |
| --- | --- |
| 작은 테이블 broadcast 강제 | `big.join(F.broadcast(small), "k")`, SQL `/*+ BROADCAST(s) */` |
| 다른 전략 힌트 | `df.hint("shuffle_hash")`, `"merge"`, `"shuffle_replicate_nl"` |
| 자동 broadcast 끄기·바꾸기 | `spark.sql.autoBroadcastJoinThreshold`(기본 10MB, `-1`이면 끔) |
| AQE 켜기·끄기 | `spark.sql.adaptive.enabled`(기본 true) |
| 셔플 후 파티션 목표 크기 | `spark.sql.adaptive.advisoryPartitionSizeInBytes`(기본 64MB) |
| 스큐 판정 | `spark.sql.adaptive.skewJoin.skewedPartitionFactor`(5), `...ThresholdInBytes`(256MB) |
| 파티션별 행 수 보기 | `df.groupBy(F.spark_partition_id()).count()` |
| 실행 후 최종 계획 | action 뒤 `df.explain()` → `isFinalPlan=true` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　조인 키 분포와 조인 전략 → 셔플 전송량과 가장 느린 작업

1. **Skydive에 요청** “이 실습에서 ‘조인 키 분포와 조인 전략’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 3-1. 결과 행 수부터 계산한다’입니다.
3. **결과 확인** **셔플 전송량과 가장 느린 작업**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 왼쪽 키 분포가 A×3, B×1이고 오른쪽이 A×2, B×2, C×5일 때 inner join 결과는 몇 행인가요?

실행기 계획 · 출력 대조 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-job.md#lab-0-1-환경-준비)의 터미널에서 시작합니다. LAB 3-2가 만드는 Parquet 테이블(`lab-workspaces/spark/l03`)을 3-3~3-6이 다시 씁니다.

### LAB 3-1. 결과 행 수부터 계산한다

왼쪽 key `A,A,B`, 오른쪽 key `A,A,B,C`입니다. 손으로 세면 A: 2×2=4, B: 1×1=1, C: 왼쪽 없음 → **5쌍**입니다.

```bash
spy <<'PY'
from lab_session import session, show
spark = session()
left = spark.createDataFrame([("l1", "A"), ("l2", "A"), ("l3", "B")], "lid STRING, k STRING")
right = spark.createDataFrame([("r1", "A"), ("r2", "A"), ("r3", "B"), ("r4", "C")], "rid STRING, k STRING")
pairs = left.join(right, "k")
print("쌍 수:", pairs.count())
show(pairs.select("lid", "rid"))
print("오른쪽을 k로 dedup하면:", left.join(right.dropDuplicates(["k"]), "k").count())
PY
```

예상 출력:

<!-- lab: expect -->
```text
쌍 수: 5
l1 r1
l1 r2
l2 r1
l2 r2
l3 r3
오른쪽을 k로 dedup하면: 3
```

다대다(many-to-many) 조인은 셔플 설정으로 줄일 수 없습니다. 결과가 폭증하면 차원 테이블의 키가 정말 유일한지부터 확인합니다. 오른쪽을 임의로 dedup하면 행 수만이 아니라 **어느 rid와 짝지어지는지**라는 의미가 바뀝니다.

### LAB 3-2. 같은 조인, 세 가지 전략

주문 20만 행(고객 0번에 70% 몰림)과 고객 1,000행을 Parquet으로 만듭니다.

```bash
spy <<'PY'
import re
from pyspark.sql import functions as F
from lab_session import session, workdir, plan_text
d = workdir("l03")
spark = session()
spark.range(200_000).select(
    F.col("id").alias("order_id"),
    F.when(F.col("id") % 10 < 7, F.lit(0)).otherwise(F.col("id") % 1000).alias("cust"),
    (F.col("id") % 97).alias("amt")).write.parquet(str(d / "orders"))
spark.range(1000).select(F.col("id").alias("cust"),
    F.concat(F.lit("name-"), F.col("id")).alias("name")).write.parquet(str(d / "customers"))
o, c = spark.read.parquet(str(d / "orders")), spark.read.parquet(str(d / "customers"))
def strategy(df):
    return re.findall(r"(BroadcastHashJoin|SortMergeJoin|ShuffledHashJoin)", plan_text(df, "simple"))[0]
print("customers 추정 크기:", c._jdf.queryExecution().optimizedPlan().stats().sizeInBytes(), "바이트")
print("기본 (임계값 10MB)   :", strategy(o.join(c, "cust")))
spark.conf.set("spark.sql.autoBroadcastJoinThreshold", "-1")
print("임계값 -1            :", strategy(o.join(c, "cust")))
print("broadcast 힌트       :", strategy(o.join(F.broadcast(c), "cust")))
print("shuffle_hash 힌트    :", strategy(o.join(c.hint("shuffle_hash"), "cust")))
PY
```

예상 출력:

<!-- lab: expect -->
```text
customers 추정 크기: 9519 바이트
기본 (임계값 10MB)   : BroadcastHashJoin
임계값 -1            : SortMergeJoin
broadcast 힌트       : BroadcastHashJoin
shuffle_hash 힌트    : ShuffledHashJoin
```

- Parquet 파일 크기로 추정한 customers 크기가 10MB보다 작아 기본은 Broadcast Hash Join입니다.
- 자동 broadcast를 끄면 Sort Merge Join, 힌트를 주면 임계값과 상관없이 힌트가 이깁니다.
- 메모리에서 만든 DataFrame(`createDataFrame`)은 크기 통계가 없어 broadcast가 자동으로 고려되지 않습니다. 01·02 강의 계획에 `SortMergeJoin`만 보인 이유입니다.

### LAB 3-3. 셔플 바이트 비교: Sort Merge vs Broadcast

```bash
spy <<'PY'
from pyspark.sql import functions as F
from lab_session import session, workdir, stage_rows
d = workdir("l03", fresh=False)
spark = session(ui=True, conf={"spark.sql.adaptive.enabled": "false", "spark.sql.shuffle.partitions": "8",
                               "spark.sql.autoBroadcastJoinThreshold": "-1"})
o, c = spark.read.parquet(str(d / "orders")), spark.read.parquet(str(d / "customers"))
for label, df in [("SortMergeJoin", o.join(c, "cust")), ("BroadcastHashJoin", o.join(F.broadcast(c), "cust"))]:
    before = {s["stage"] for s in stage_rows(spark)}
    df.write.format("noop").mode("overwrite").save()
    new = [s for s in stage_rows(spark) if s["stage"] not in before]
    print(f"{label:17s} 스테이지 {len(new)}개, 셔플 쓰기 {sum(s['shuffle_write'] for s in new) // 1024} KiB")
PY
```

예상 출력:

<!-- lab: expect -->
```text
SortMergeJoin     스테이지 3개, 셔플 쓰기 1953 KiB
BroadcastHashJoin 스테이지 2개, 셔플 쓰기 0 KiB
```

Sort Merge Join은 20만 행 주문 전체를 셔플합니다. Broadcast는 고객 1,000행만 드라이버로 모아 복사하므로 셔플 쓰기가 0입니다. 대신 작은 쪽 전체가 **모든 실행기 메모리**에 올라가므로, 임계값 아래라도 압축 해제 후 크기·동시 태스크 수를 함께 봐야 합니다.

### LAB 3-4. AQE 파티션 합치기

```bash
spy <<'PY'
from pyspark.sql import functions as F
from lab_session import session, workdir, stage_rows, sql_metrics
d = workdir("l03", fresh=False)
spark = session(ui=True)
o = spark.read.parquet(str(d / "orders"))
print("spark.sql.shuffle.partitions =", spark.conf.get("spark.sql.shuffle.partitions"))
for aqe in ["false", "true"]:
    spark.conf.set("spark.sql.adaptive.enabled", aqe)
    before = {s["stage"] for s in stage_rows(spark)}
    o.groupBy("cust").agg(F.sum("amt")).write.format("noop").mode("overwrite").save()
    tasks = [s["tasks"] for s in stage_rows(spark) if s["stage"] not in before]
    read = dict(sql_metrics(spark, ("number of partitions",), ops=("AQEShuffleRead",)))
    print(f"AQE {aqe:5s}: 스테이지별 태스크 {tasks}, AQEShuffleRead {read.get('AQEShuffleRead', '-')}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
spark.sql.shuffle.partitions = 200
AQE false: 스테이지별 태스크 [2, 200], AQEShuffleRead -
AQE true : 스테이지별 태스크 [2, 1], AQEShuffleRead {'number of partitions': '1'}
```

AQE를 끄면 집계 스테이지가 셔플 파티션 수 그대로 200개 태스크를 만듭니다(대부분 빈 태스크). AQE는 맵 출력 크기 합계가 목표 64MB에 한참 못 미치는 것을 보고 1개로 합쳤습니다.

### LAB 3-5. AQE 스큐 조인 분할

고객 0번 파티션 하나가 전체의 70%입니다. 실습 데이터가 작으므로 스큐 판정 임계값을 256MB → 256KB로, 목표 크기를 128KB로 낮춥니다(운영 권장값이 아님).

```bash
spy <<'PY'
from pyspark.sql import functions as F
from lab_session import session, workdir, sql_metrics
d = workdir("l03", fresh=False)
spark = session(ui=True, conf={"spark.sql.shuffle.partitions": "8", "spark.sql.autoBroadcastJoinThreshold": "-1",
                               "spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes": "256KB",
                               "spark.sql.adaptive.advisoryPartitionSizeInBytes": "128KB"})
o, c = spark.read.parquet(str(d / "orders")), spark.read.parquet(str(d / "customers"))
names = ("number of skewed partitions", "number of skewed partition splits", "number of partitions")
for skew in ["false", "true"]:
    spark.conf.set("spark.sql.adaptive.skewJoin.enabled", skew)
    total = o.join(c, "cust").groupBy("name").agg(F.sum("amt").alias("s")).agg(F.sum("s")).first()[0]
    reads = [m for op, m in sql_metrics(spark, names, ops=("AQEShuffleRead",)) if "number of skewed partitions" in m]
    print(f"skewJoin {skew:5s}: 합계 {total}, 스큐 분할 {reads[0] if reads else '없음'}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
skewJoin false: 합계 9599419, 스큐 분할 없음
skewJoin true : 합계 9599419, 스큐 분할 {'number of skewed partitions': '1', 'number of skewed partition splits': '2', 'number of partitions': '4'}
```

스큐 조인을 켜면 큰 파티션 1개를 2조각으로 나눴습니다. 두 경우 합계가 같아야 하고 실제로 같습니다. 이 데이터처럼 한 **키** 자체가 70%이면 키 하나는 쪼갤 수 없으므로 파티션 분할이 줄일 수 있는 한도가 있습니다. 그다음 수단이 솔팅입니다.

### LAB 3-6. 솔팅으로 뜨거운 키 흩기와 결과 검증

```bash
spy <<'PY'
from pyspark.sql import functions as F
from lab_session import session, workdir
d = workdir("l03", fresh=False)
spark = session(conf={"spark.sql.adaptive.enabled": "false"})
o = spark.read.parquet(str(d / "orders"))
def spread(df, *keys):
    cnt = [r["count"] for r in df.repartition(8, *keys).groupBy(F.spark_partition_id().alias("p")).count().orderBy("p").collect()]
    return cnt, round(max(cnt) / (sum(cnt) / len(cnt)), 2)
print("cust 기준 8파티션      :", *spread(o, "cust"))
salted = o.withColumn("salt", F.when(F.col("cust") == 0, F.col("order_id") % 8).otherwise(F.lit(0)))
print("cust+salt 기준 8파티션 :", *spread(salted, "cust", "salt"))
plain = o.groupBy("cust").agg(F.sum("amt").alias("s"), F.count("*").alias("n"))
two_step = salted.groupBy("cust", "salt").agg(F.sum("amt").alias("s"), F.count("*").alias("n")) \
                 .groupBy("cust").agg(F.sum("s").alias("s"), F.sum("n").alias("n"))
print("고객 수:", plain.count(), "| 차이 행:", plain.exceptAll(two_step).count(), two_step.exceptAll(plain).count())
PY
```

예상 출력:

<!-- lab: expect -->
```text
cust 기준 8파티션      : [7400, 8400, 8000, 8600, 5800, 146600, 6400, 8800] 5.86
cust+salt 기준 8파티션 : [8400, 5200, 7800, 23400, 8400, 39600, 61400, 45800] 2.46
고객 수: 301 | 차이 행: 0 0
```

- 마지막 숫자는 가장 큰 파티션 ÷ 평균(1이면 균등)입니다. 고객 0번에만 salt 0~7을 붙여 8개 키로 흩자 쏠림이 크게 줄었습니다. 해시 충돌 때문에 완전히 균등하지는 않습니다.
- 집계는 `(cust, salt)`로 부분 합을 낸 뒤 `cust`로 다시 합칩니다. 합·개수처럼 다시 더할 수 있는 집계만 이렇게 됩니다. 평균은 (합, 개수)를 따로 모아야 하고, 중앙값·distinct는 이 방식으로 합칠 수 없습니다.
- `exceptAll` 양방향 차이가 0행이라 두 방식의 결과가 같습니다. 조인에 솔팅을 쓸 때는 뜨거운 키의 상대편 행을 salt 수만큼 복제해야 쌍이 빠지지 않습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| broadcast 임계값은 추정 크기 기준 | Parquet 파일 크기(압축)로 추정. 메모리에 풀면 몇 배 커지고 모든 실행기에 복사됨 | 메모리 여유 확인, 큰 차원은 SMJ로. `spark.sql.broadcastTimeout`(기본 300초) |
| 메모리 DataFrame은 크기 통계 없음 | `createDataFrame`·RDD 변환 결과는 크기를 모름 | 파일로 쓰거나 `F.broadcast` 힌트 |
| AQE 스큐 분할 조건 2개 | 중앙값 5배 **그리고** 256MB 초과일 때만 | 작은 데이터 실험에서는 임계값을 낮추되 운영값과 구분 |
| 한 키의 쏠림은 파티션 분할로 해결 안 됨 | 같은 키는 같은 파티션이어야 정확 | 솔팅·2단계 집계, 업무상 키를 더 잘게 |
| 솔팅은 다시 합칠 수 있는 집계만 | 합·개수·최대는 되고 중앙값·distinct는 안 됨 | (합, 개수)로 평균, 근사 함수(`approx_count_distinct`) 검토 |
| 셔플 파티션 기본 200 | AQE를 끄면 작은 데이터도 200 태스크 | AQE 켜 두기, 아주 큰 데이터는 값을 늘림 |
| 출력 행 수가 크면 어떤 전략도 느림 | 다대다 조인은 Σ Lk×Rk 행을 만듦 | 조인 전 키 유일성 검사, 필터·집계를 조인 앞으로 |
| 로컬 시간 측정은 분산 네트워크 비용을 대변 못 함 | 한 호스트에서는 셔플 fetch가 로컬 디스크 읽기 | 셔플 바이트·태스크 분포로 비교, 시간은 클러스터에서 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 스테이지 하나에서 태스크 1개만 오래 걸림 | 키 스큐 | Spark UI 스테이지 상세의 태스크 시간 분포, `groupBy(spark_partition_id()).count()` |
| `BroadcastExchange` 타임아웃·OOM | broadcast 대상이 예상보다 큼 | `explain("cost")`의 크기, `autoBroadcastJoinThreshold` 낮추기 |
| 조인 결과 행이 폭증 | 다대다 키 | 양쪽 `groupBy(k).count().filter("count > 1")` |
| AQE를 켰는데 스큐 분할이 안 일어남 | 임계값 미달, 지원 안 하는 조인 형태 | 최종 계획의 `AQEShuffleRead` 지표 `number of skewed partitions` |
| 셔플 쓰기가 입력보다 큼 | 조인 전에 열·행을 줄이지 않음 | 계획의 `Exchange` 아래 `Project`·`Filter` 위치 |

## 확인 문제

1. 왼쪽 키 분포가 A×3, B×1이고 오른쪽이 A×2, B×2, C×5일 때 inner join 결과는 몇 행인가요?
2. LAB 3-2에서 customers가 Broadcast Hash Join으로 선택된 근거는 무엇인가요?
3. AQE를 켠 뒤 집계 스테이지 태스크가 200개에서 1개가 됐습니다. 어떤 정보로 결정했나요?
4. 한 고객이 전체의 70%인 데이터에서 AQE 스큐 분할만으로는 부족한 이유와 다음 수단은?

<details><summary>답 보기</summary>

1. A: 3×2=6, B: 1×2=2, C: 0 → 8행입니다.
2. Parquet 파일 크기로 추정한 크기(약 9.5KB)가 `autoBroadcastJoinThreshold`(10MB)보다 작기 때문입니다.
3. 맵 스테이지가 끝난 뒤 MapOutputTracker에 등록된 파티션별 실제 출력 크기입니다. 합계가 목표 크기(64MB)보다 훨씬 작아 하나로 합쳤습니다.
4. 같은 키는 한 파티션에서 조인·집계해야 정확하므로 키 하나는 쪼갤 수 없습니다. 솔팅으로 보조 키를 붙여 흩고, 다시 합칠 수 있는 집계로 두 번에 나눠 계산합니다.

</details>

---

[← 02 SQL·Catalyst](02-sql-catalyst.md) · [학습 순서](../learning-path.md) · [다음: 04 메모리·I/O →](04-memory-io.md)
