# 01. Spark는 어느 줄에서 계산을 시작할까?

[← 00 개요](00-overview-first-job.md) · [학습 순서](../learning-path.md) · [다음: 02 SQL·Catalyst →](02-sql-catalyst.md)

주문을 고객별로 묶는 코드는 금방 끝났습니다. 그런데 결과를 딱 세 줄만 보려는 순간 기다리는 시간이 길어집니다. 앞에서 이미 계산한 표를 보여 주는 데 왜 이렇게 오래 걸릴까요?

Spark는 어떤 계산을 할지 먼저 적어 둡니다. 실제로 결과가 필요한 순간에야 이 계획을 실행합니다. 그래서 앞에서 짧게 끝난 부분의 계산까지 마지막 줄에서 일어날 수 있습니다. 작업 목록을 앞뒤로 비교하고, 세 줄을 요청한 `take(3)` 한 번이 이 예제에서는 왜 두 번의 작업으로 나뉘는지 살펴봅니다.

[용어 사전](../glossary.md) · [공식 문서: RDD 프로그래밍 가이드](https://spark.apache.org/docs/4.3.0/rdd-programming-guide.html) · [작업 스케줄링](https://spark.apache.org/docs/4.3.0/job-scheduling.html)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- action 전후의 작업 수와, 작업 하나가 몇 개의 스테이지·태스크로 나뉘는지 REST API로 셉니다.
- "action 1번 = 작업 1개"가 아닌 경우(점진적 `take`, 셔플 재사용으로 건너뛴 스테이지)를 직접 봅니다.
- 좁은 의존성과 넓은 의존성(셔플)을 계보 출력에서 찾습니다.
- 태스크 재시도와 재계산이 외부 부수 효과를 두 번 일으키는 것을 확인하고, 캐시가 무엇을 바꾸는지 설명합니다.

<a id="sp01"></a>

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 변환(transformation) | 요리 순서를 적은 레시피 | `filter`, `select`, `groupBy`, `join`. 새 DataFrame을 돌려주고 계산은 하지 않음 |
| action | "이제 요리하세요" 주문 | `collect`, `count`, `take`, `write`. 결과가 필요해서 작업을 만듦 |
| 지연 실행(lazy evaluation) | 주문이 들어올 때까지 장보지 않기 | action 전까지 계획만 쌓아 두고 한꺼번에 최적화. 단 스키마 추론·파일 목록 조회는 계획 중에도 I/O를 일으킬 수 있음 |
| 작업(job) | 주문 한 건 | action이 드라이버에 제출하는 실행 단위. action 하나가 작업 여러 개를 만들 수도 있음 |
| 스테이지(stage) | 한 조리대에서 끝내는 구간 | 데이터를 다시 나눠 보내는 셔플이 필요할 때까지 이어서 실행할 수 있는 계산 묶음 |
| 태스크(task) | 접시 하나 | 스테이지 하나가 파티션 하나에 대해 실행하는 일. 태스크 수 = 그 스테이지의 파티션 수 |
| 태스크 시도(attempt) | 같은 접시를 다시 만들기 | 실패한 태스크를 다시 실행할 때 붙는 번호. `spark.task.maxFailures`(클러스터 기본 4). local 모드는 기본 재시도 없음 |
| 좁은 의존성(narrow dependency) | 내 접시 재료만 쓰기 | 자식 파티션이 부모 파티션 하나(또는 정해진 몇 개)만 필요. `filter`, `map` |
| 넓은 의존성 · 셔플(shuffle) | 모든 접시에서 같은 재료를 모으기 | 자식 파티션이 부모 파티션 전부에서 데이터를 받아야 함. `groupBy`, `join`, `repartition` |
| 계보(lineage) | 레시피 이력 | 파티션을 처음부터 다시 만드는 방법(부모와 변환)의 기록. 장애 시 이걸로 재계산 |
| 캐시(cache · persist) | 만든 소스를 냉장고에 보관 | 계산한 파티션을 실행기 메모리·디스크에 두고 다음 action에서 재사용. 지연 실행이라 첫 action 때 채워짐 |
| 누산기(accumulator) | 계산대 옆 집계표 | 태스크가 더하고 드라이버만 읽는 공유 변수. 재계산·재시도 때 다시 더해질 수 있음 |

## 2. 구조

`groupBy` 하나가 있는 작업이 실행되는 동안 데이터가 놓이는 곳입니다.

**그림 1-1. 물리 구조: 2스테이지 작업의 태스크와 셔플 파일(local[2])**

```mermaid
flowchart TB
    subgraph JVM["JVM (드라이버 + 실행기)"]
        SCHED["DAGScheduler · TaskScheduler<br/>스테이지·태스크 배정"]
        subgraph SLOTS["실행기 태스크 슬롯 2개"]
            T1["스테이지 1 태스크<br/>파티션 0..3 (4개)"]
            T2["스테이지 2 태스크<br/>셔플 파티션 0..2 (3개)"]
        end
        BM[("BlockManager 메모리<br/>캐시 블록")]
        MOT["MapOutputTracker<br/>셔플 출력 위치표"]
    end
    DISK[("spark.local.dir<br/>shuffle_*.data · .index")]
    SCHED -->|"태스크 배정"| T1
    SCHED -->|"앞 스테이지가 끝난 뒤 배정"| T2
    T1 -->|"셔플 쓰기"| DISK
    T1 -.->|"출력 위치 등록"| MOT
    T2 -->|"셔플 읽기"| DISK
    T1 -.->|"persist 했으면 저장"| BM
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class T1,T2 proc
    class BM,DISK store
    class SCHED,MOT ctrl
```

| 구성 요소 | 하는 일 |
| --- | --- |
| DAGScheduler | 작업을 셔플 경계에서 스테이지로 자르고, 부모 스테이지부터 제출. 출력이 이미 있으면 그 스테이지를 건너뜀 |
| TaskScheduler | 스테이지의 태스크를 실행기 슬롯에 배정하고 실패하면 재시도 |
| MapOutputTracker | 셔플 쓰기 결과가 어느 실행기·파일에 있는지 기록. 뒤 스테이지가 이 표로 읽을 곳을 찾음 |
| BlockManager | 캐시 블록과 셔플 블록을 메모리·디스크에 보관 |
| 셔플 파일 | 맵 쪽 태스크마다 `.data`(정렬된 데이터)와 `.index`(파티션 경계) 한 쌍 |

**그림 1-2. 논리 구조: 계보와 스테이지 경계**

```mermaid
flowchart LR
    SRC["입력 파티션 2개<br/>createDataFrame"] -->|"좁은: repartition 앞 처리"| R4["셔플 1 → 파티션 4개"]
    R4 -->|"좁은: filter · 부분 집계"| P4["부분 집계 4개"]
    P4 -->|"넓은: hashpartitioning(customer)"| S3["셔플 2 → 파티션 3개"]
    S3 -->|"좁은: 최종 집계"| OUT["결과 3개 파티션"]
    OUT -->|"collect"| DRV["드라이버"]
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class DRV ext
```

화살표의 "넓은" 자리마다 스테이지가 끊깁니다. 위 계보는 셔플이 두 번이라 스테이지가 셋입니다(입력 2 → 4 → 3 태스크). LAB 1-1과 1-4에서 실제 숫자로 확인합니다.

## 3. 동작 흐름

### 3-1. action 하나가 작업이 되기까지

**그림 1-3. 동작 흐름: collect → 작업 → 스테이지 → 태스크**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자 코드
    participant D as 드라이버 (SparkContext)
    participant G as DAGScheduler
    participant T as TaskScheduler
    participant E as 실행기 슬롯
    U->>D: agg.collect()
    D->>G: runJob(최종 RDD)
    G->>G: 셔플 의존성으로 스테이지 그래프 생성
    G->>T: 부모 스테이지 태스크 묶음 (파티션 수만큼)
    T->>E: 태스크 실행
    E-->>G: 맵 출력 위치 (MapOutputTracker)
    G->>T: 자식 스테이지 태스크 묶음
    T->>E: 셔플 읽기 + 집계
    E-->>D: 결과 파티션
    D-->>U: 행 목록
```

같은 DataFrame으로 action을 다시 부르면 DAGScheduler는 셔플 출력이 남아 있는 부모 스테이지를 **건너뜁니다(skipped)**. 반대로 `take(n)`처럼 일부만 필요한 action은 파티션 하나부터 읽고 모자라면 더 읽는 작업을 다시 제출하므로 작업이 여러 개 생깁니다.

<a id="sp02"></a>

### 3-2. 태스크 실패와 재계산

**그림 1-4. 동작 흐름: 태스크 재시도가 부수 효과를 두 번 남기는 경우**

```mermaid
sequenceDiagram
    autonumber
    participant T as TaskScheduler
    participant E as 실행기
    participant X as 외부 시스템 (파일·DB·HTTP)
    T->>E: 파티션 0, attempt 0
    E->>X: 부수 효과 기록 (예: 결제 요청)
    E--xT: 예외로 실패
    T->>E: 파티션 0, attempt 1 (계보로 처음부터 다시)
    E->>X: 같은 부수 효과 다시 기록
    E-->>T: 성공
    Note over X: 최종 합계는 맞지만 외부에는 기록이 2번
```

Spark는 **결과 파티션**이 정확하도록 재계산을 보장할 뿐, 태스크 안에서 외부에 한 일을 되돌리지 않습니다. 외부 쓰기는 업무 키로 멱등하게 만들어야 합니다([05 강의](05-structured-streaming.md#3-3-foreachbatch와-재실행)에서 스트리밍 싱크로 다시 봅니다).

## 4. 기능 한눈에

| 하고 싶은 것 | API |
| --- | --- |
| 계산을 일으키기 | `collect()`, `count()`, `take(n)`, `write...save()`, `foreach()` |
| 결과를 버리고 전체 계산만 | `df.write.format("noop").mode("overwrite").save()` |
| 파티션 수 보기·바꾸기 | `df.rdd.getNumPartitions()`, `repartition(n)`(셔플), `coalesce(n)`(셔플 없이 줄이기) |
| 계보 보기 | `df.rdd.toDebugString()`, `rdd.toDebugString()` |
| 재사용 | `df.cache()` = `persist(MEMORY_AND_DISK)`, `unpersist()` |
| 작업·스테이지 지표 | Spark UI 4040, REST `/api/v1/applications/<id>/jobs`, `/stages` |
| 셔플 파티션 수 | `spark.sql.shuffle.partitions`(기본 200, AQE가 실행 중에 합침) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　변환 코드와 결과를 요구하는 코드 → 실제로 작업이 시작된 시점

1. **Skydive에 요청** “이 실습에서 ‘변환 코드와 결과를 요구하는 코드’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 1-1. action 전후 작업 수와 스테이지·태스크’입니다.
3. **결과 확인** **실제로 작업이 시작된 시점**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** df.filter(...).select(...)만 실행했는데 실행기 CPU가 움직이지 않습니다. 정상인가요?

실행기 계획 · 출력 대조 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-job.md#lab-0-1-환경-준비)처럼 `source data-processing/spark/labs/env.sh`와 `lab_up`을 실행한 터미널에서 시작합니다. 이 강의는 숫자를 읽기 쉽게 AQE를 끄고(`spark.sql.adaptive.enabled=false`) 셔플 파티션을 3개로 고정합니다. AQE는 [03 강의](03-shuffle-joins.md)에서 켭니다.

### LAB 1-1. action 전후 작업 수와 스테이지·태스크

```bash
spy <<'PY'
from lab_session import session, show, _rest
spark = session(ui=True, conf={"spark.sql.adaptive.enabled": "false", "spark.sql.shuffle.partitions": "3"})
orders = spark.createDataFrame(
    [(i, f"c{i % 3}" if i % 5 else None, i * 100) for i in range(1, 13)],
    "event_id INT, customer STRING, amount INT").repartition(4)
print("정의 전 작업 수:", len(_rest(spark, "/jobs")))
agg = orders.filter("amount > 0").groupBy("customer").count()
print("변환 정의 후 작업 수:", len(_rest(spark, "/jobs")))
show(agg)
jobs = _rest(spark, "/jobs")
print("collect 후 작업 수:", len(jobs))
stages = {s["stageId"]: s for s in _rest(spark, "/stages")}
for sid in sorted(jobs[0]["stageIds"]):
    print(f"스테이지 {sid}: 태스크 {stages[sid]['numTasks']}개")
PY
```

예상 출력:

<!-- lab: expect -->
```text
정의 전 작업 수: 0
변환 정의 후 작업 수: 0
c0 4
c1 3
c2 3
NULL 2
collect 후 작업 수: 1
스테이지 0: 태스크 2개
스테이지 1: 태스크 4개
스테이지 2: 태스크 3개
```

- 변환을 정의해도 작업은 0개입니다. `collect`(도우미 `show()` 안)가 처음으로 작업 1개를 만들었습니다.
- 작업 하나가 스테이지 3개로 나뉘었습니다. 그림 1-2처럼 입력 2개 → `repartition(4)` 셔플 → `groupBy` 셔플(3개)이라 태스크가 2·4·3개입니다.
- 결과에서 `NULL 2`는 고객이 NULL인 행(5, 10번 주문)입니다.

### LAB 1-2. action 하나가 작업 여러 개를 만드는 경우

```bash
spy <<'PY'
from lab_session import session, _rest
spark = session(ui=True, conf={"spark.sql.adaptive.enabled": "false", "spark.sql.shuffle.partitions": "3"})
orders = spark.createDataFrame(
    [(i, f"c{i % 3}", i * 100) for i in range(1, 13)], "event_id INT, customer STRING, amount INT")
agg = orders.groupBy("customer").count()
print("take(3) 결과 행 수:", len(agg.take(3)))
for j in sorted(_rest(spark, "/jobs"), key=lambda j: j["jobId"]):
    print(f"작업 {j['jobId']}: 스테이지 {len(j['stageIds'])}개, 실행 태스크 {j['numTasks'] - j['numSkippedTasks']}개, 건너뛴 스테이지 {j['numSkippedStages']}개")
PY
```

예상 출력:

<!-- lab: expect -->
```text
take(3) 결과 행 수: 3
작업 0: 스테이지 2개, 실행 태스크 3개, 건너뛴 스테이지 0개
작업 1: 스테이지 2개, 실행 태스크 1개, 건너뛴 스테이지 1개
```

`take(3)`은 결과 파티션 하나만 먼저 읽어 보고, 3행이 모자라면 파티션을 늘려 작업을 한 번 더 냅니다. 두 번째 작업은 첫 작업이 남긴 셔플 출력을 재사용하므로 맵 쪽 스테이지를 건너뜁니다. Spark UI에서 "작업 수"를 action 수로 읽으면 안 되는 이유입니다.

### LAB 1-3. 같은 action을 두 번: 셔플 재사용과 캐시

```bash
spy <<'PY'
from lab_session import session, _rest
spark = session(ui=True, conf={"spark.sql.adaptive.enabled": "false", "spark.sql.shuffle.partitions": "3"})
orders = spark.createDataFrame(
    [(i, f"c{i % 3}", i * 100) for i in range(1, 13)], "event_id INT, customer STRING, amount INT")
agg = orders.groupBy("customer").count()
agg.collect(); agg.collect()
other = orders.groupBy("customer").count()          # 같은 식이지만 새 DataFrame
other.collect()
for j in sorted(_rest(spark, "/jobs"), key=lambda j: j["jobId"]):
    print(f"작업 {j['jobId']}: 실행 태스크 {j['numTasks'] - j['numSkippedTasks']}, 건너뛴 스테이지 {j['numSkippedStages']}")
cached = orders.groupBy("customer").count().cache()
print("cache() 직후 캐시된 RDD 수:", spark.sparkContext._jsc.sc().getRDDStorageInfo().__len__())
cached.count()
info = spark.sparkContext._jsc.sc().getRDDStorageInfo()
print("첫 action 후 캐시된 파티션:", info[0].numCachedPartitions(), "/", info[0].numPartitions())
PY
```

예상 출력:

<!-- lab: expect -->
```text
작업 0: 실행 태스크 5, 건너뛴 스테이지 0
작업 1: 실행 태스크 3, 건너뛴 스테이지 1
작업 2: 실행 태스크 5, 건너뛴 스테이지 0
cache() 직후 캐시된 RDD 수: 0
첫 action 후 캐시된 파티션: 3 / 3
```

- 같은 DataFrame 객체(`agg`)를 다시 `collect`하면 맵 쪽 스테이지를 건너뛰고 셔플 출력만 다시 읽습니다. 셔플 파일은 실행기가 살아 있는 동안 남기 때문입니다.
- 같은 식이어도 새로 만든 DataFrame(`other`)은 처음부터 다시 계산합니다.
- `cache()`는 지연 실행입니다. 호출 직후에는 저장된 것이 없고, 첫 action이 파티션을 채웁니다.

### LAB 1-4. 계보에서 좁은 의존성과 셔플 찾기

```bash
spy <<'PY'
import re
from lab_session import session
spark = session(conf={"spark.sql.adaptive.enabled": "false", "spark.sql.shuffle.partitions": "3"})
orders = spark.createDataFrame(
    [(i, f"c{i % 3}", i * 100) for i in range(1, 13)], "event_id INT, customer STRING, amount INT").repartition(4)
agg = orders.groupBy("customer").count()
for line in agg.rdd.toDebugString().decode().splitlines():
    print(re.sub(r"\[\d+\].*", "", line))
PY
```

예상 출력:

<!-- lab: expect -->
```text
(3) MapPartitionsRDD
 |  MapPartitionsRDD
 |  SQLExecutionRDD
 |  MapPartitionsRDD
 |  ShuffledRowRDD
 +-(4) MapPartitionsRDD
    |  MapPartitionsRDD
    |  ShuffledRowRDD
    +-(2) MapPartitionsRDD
       |  MapPartitionsRDD
       |  MapPartitionsRDD
       |  MapPartitionsRDD
       |  MapPartitionsRDD
       |  MapPartitionsRDD
       |  PythonRDD
       |  ParallelCollectionRDD
```

- `(N)`은 그 구간의 파티션 수, `+-`로 들여쓰기가 한 단계 깊어지는 곳이 **셔플 경계**입니다. `ShuffledRowRDD`가 두 번 보이고 파티션이 2 → 4 → 3으로 바뀝니다.
- 같은 들여쓰기 안의 `MapPartitionsRDD` 여러 개는 좁은 의존성이라 한 태스크 안에서 이어서 실행됩니다.

### LAB 1-5. 파티션 수를 바꿔도 결과는 같아야 한다

```bash
spy <<'PY'
from lab_session import session
from pyspark.sql import functions as F
spark = session()
base = spark.createDataFrame([(i, i % 4, i * 10) for i in range(1, 101)], "id INT, k INT, v INT")
for n in [1, 2, 8]:
    df = base.repartition(n)
    r = df.groupBy("k").agg(F.sum("v").alias("s")).orderBy("k").collect()
    ids = df.agg(F.sum("id"), F.count("id")).first()
    print(f"파티션 {n}: 실제 {df.rdd.getNumPartitions()}개, 그룹 합 {[x.s for x in r]}, id 합·개수 {tuple(ids)}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
파티션 1: 실제 1개, 그룹 합 [13000, 12250, 12500, 12750], id 합·개수 (5050, 100)
파티션 2: 실제 2개, 그룹 합 [13000, 12250, 12500, 12750], id 합·개수 (5050, 100)
파티션 8: 실제 8개, 그룹 합 [13000, 12250, 12500, 12750], id 합·개수 (5050, 100)
```

파티션 수는 병렬성과 태스크 수만 바꿉니다. 결과가 달라진다면 순서에 의존하는 코드(`first`, `limit` 없이 정렬 안 한 출력)나 비결정적 함수가 있다는 신호입니다. 출력 순서는 계약이 아니므로 비교할 때 `orderBy`를 붙였습니다.

### LAB 1-6. 재계산과 부수 효과: 누산기와 태스크 재시도

`local[2,3]`은 태스크 슬롯 2개에 **태스크당 최대 3번 시도**를 허용합니다(local 모드 기본은 재시도 없음). 파티션 0의 첫 시도를 일부러 실패시키고, 태스크마다 파일에 한 줄씩 남깁니다.

```bash
spy <<'PY'
from pyspark import TaskContext
from lab_session import session, workdir
d = workdir("l01")
spark = session(master="local[2,3]")
sc = spark.sparkContext
log = d / "side-effects.txt"
def charge(rows):
    tc, rows = TaskContext.get(), list(rows)
    with open(log, "a") as f:
        f.write(f"partition={tc.partitionId()} attempt={tc.attemptNumber()} rows={len(rows)}\n")
    if tc.partitionId() == 0 and tc.attemptNumber() == 0:
        raise RuntimeError("일부러 낸 첫 시도 실패")
    return rows
print("합계:", sc.parallelize(range(1, 13), 3).mapPartitions(charge).sum())
print("".join(sorted(log.read_text().splitlines(True))), end="")

calls = sc.accumulator(0)
def touch(x):
    calls.add(1)
    return x
plain = sc.parallelize(range(12), 3).map(touch)
plain.count(); plain.sum()
print("cache 없이 action 2번 → map 호출", calls.value)
calls2 = sc.accumulator(0)
def touch2(x):
    calls2.add(1)
    return x
kept = sc.parallelize(range(12), 3).map(touch2).cache()
kept.count(); kept.sum()
print("cache 후 action 2번 → map 호출", calls2.value)
PY
```

예상 출력:

<!-- lab: expect -->
```text
합계: 78
partition=0 attempt=0 rows=4
partition=0 attempt=1 rows=4
partition=1 attempt=0 rows=4
partition=2 attempt=0 rows=4
cache 없이 action 2번 → map 호출 24
cache 후 action 2번 → map 호출 12
```

- 합계 78(1~12의 합)은 정확합니다. 그러나 파티션 0은 `attempt=0`과 `attempt=1` 두 줄이 남았습니다. 실패한 시도가 외부에 쓴 것은 Spark가 지우지 않습니다.
- 캐시가 없으면 action마다 계보 전체를 다시 실행해 `map`이 24번 불립니다. 캐시하면 12번입니다. 누산기를 변환 안에서 쓰면 이렇게 재계산 횟수만큼 더해지므로, 정확한 수는 action(`foreach`) 안에서만 셉니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| action 1번 ≠ 작업 1개 | `take`·`show`의 점진적 조회, broadcast·통계 수집, AQE가 작업을 더 만듦 | 작업 수 대신 SQL 실행 ID 단위로 묶어 봄([06](06-operations.md)) |
| 재계산은 입력이 그대로일 때만 같은 결과 | 계보는 "어떻게 만드는지"만 기억. 원본 파일이 바뀌거나 지워지면 다른 값이 나오거나 실패 | 원본을 덮어쓰지 않음, 중요 중간 결과는 파일로 저장·체크포인트 |
| 태스크 재시도는 외부 부수 효과를 반복 | 클러스터 기본 `spark.task.maxFailures=4`. Spark는 태스크 안의 외부 쓰기를 되돌리지 않음 | 외부 쓰기는 업무 키로 멱등하게, 결과는 Spark 싱크로 쓰기 |
| local 모드는 기본 재시도 없음 | `local[N]`은 실패 1번이면 작업 실패 | 재시도 동작을 보려면 `local[N,F]` |
| 캐시는 지연·용량 제한 | 첫 action 때 채워짐. 메모리가 모자라면 디스크로 내리거나 버리고 다시 계산 | 두 번 이상 쓰는 것만 캐시, 다 쓰면 `unpersist()` |
| 셔플 파티션 기본 200 | 작은 데이터에서는 빈 태스크가 많음 | AQE 파티션 합치기(기본 켜짐) 또는 값 조정([03](03-shuffle-joins.md)) |
| 비결정적 함수는 재계산 때 값이 바뀔 수 있음 | `rand()`는 파티션 번호에 따라 달라지고, 외부 조회·현재 시각은 실행 시점마다 다름 | 업무 ID에서 값을 유도하거나 한 번 계산해 저장 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 같은 쿼리인데 두 번째가 훨씬 빠름 | 셔플 출력 재사용(건너뛴 스테이지) 또는 캐시 | REST `/jobs`의 `numSkippedStages`, Storage 탭 |
| 작업 하나에 태스크가 200개 넘게 생김 | 셔플 파티션 기본값 200 | `spark.conf.get("spark.sql.shuffle.partitions")`, AQE 설정 |
| 외부 테이블에 행이 중복됨 | 태스크 재시도·재계산 중 외부 쓰기 | 스테이지의 실패 태스크 수, `TaskContext.attemptNumber()` 로그 |
| 누산기 값이 예상보다 큼 | 변환 안 누산기가 재계산마다 더해짐 | 캐시 여부, action 횟수 |
| `cache()`했는데 Storage 탭이 비어 있음 | 아직 action이 없음 | `getRDDStorageInfo()`, action 한 번 실행 |

## 확인 문제

1. `df.filter(...).select(...)`만 실행했는데 실행기 CPU가 움직이지 않습니다. 정상인가요?
2. 스테이지 3개, 태스크 2·4·3개인 작업에서 셔플은 몇 번 일어났나요?
3. `show()`를 한 번 불렀는데 Spark UI에 작업이 두 개 생겼습니다. 가능한 이유는?
4. 태스크가 재시도돼도 최종 집계는 맞는데 외부 DB에는 행이 중복됐습니다. Spark가 막아 주지 않는 이유는?

<details><summary>답 보기</summary>

1. 정상입니다. 변환만 있고 action이 없으므로 작업이 생기지 않습니다.
2. 두 번입니다. 스테이지 경계마다 셔플이 하나씩 있습니다.
3. `show()`는 내부적으로 `take`처럼 일부 파티션부터 읽고 모자라면 작업을 다시 냅니다(LAB 1-2). broadcast 준비 작업이 따로 생길 수도 있습니다.
4. Spark는 결과 파티션을 계보로 다시 계산할 뿐, 태스크가 외부에 한 일을 알지 못하고 되돌리지도 않습니다. 외부 쓰기는 업무 키로 멱등하게 만들어야 합니다.

</details>

---

[← 00 개요](00-overview-first-job.md) · [학습 순서](../learning-path.md) · [다음: 02 SQL·Catalyst →](02-sql-catalyst.md)
