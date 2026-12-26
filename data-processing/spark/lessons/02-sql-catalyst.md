# 02. SQL과 Catalyst — 실행 계획에서 조인이 바뀐 이유

[← 01 실행 모델](01-execution-model.md) · [학습 순서](../learning-path.md) · [다음: 03 셔플·조인 →](03-shuffle-joins.md)

코드에는 왼쪽 표의 행을 모두 남기는 `LEFT JOIN`을 썼습니다. 그런데 Spark가 실행할 계획을 열어 보니 양쪽에 짝이 있는 행만 남기는 `INNER JOIN`으로 바뀌어 있습니다. 혹시 남아야 할 주문까지 사라지는 걸까요?

조인 다음의 조건을 먼저 읽어 봅시다. 오른쪽 표의 특정 값과 일치하는 행만 고른다면, 짝이 없어서 그 칸이 비어 있는 행은 어차피 걸러집니다. Spark에서 계산 계획을 다듬는 **Catalyst**는 이런 경우에 조인 방법을 바꿀 수 있습니다. 조건을 바꿔 가며 어느 단계에서 계획이 달라지고 실제 결과는 몇 행인지 비교합니다.

[용어 사전](../glossary.md) · [공식 문서: SQL 성능 튜닝](https://spark.apache.org/docs/4.3.0/sql-performance-tuning.html) · [NULL 의미](https://spark.apache.org/docs/4.3.0/sql-ref-null-semantics.html) · [ANSI 모드](https://spark.apache.org/docs/4.3.0/sql-ref-ansi-compliance.html) · [Arrow·pandas UDF](https://spark.apache.org/docs/4.3.0/api/python/tutorial/sql/arrow_pandas.html)

<details markdown="1">
<summary>이 글을 다 읽고 나면 설명할 수 있는 것</summary>

- `explain("extended")`의 네 계획에서 규칙이 바꾼 곳(outer → inner 조인, 상수 접기, 조건 내리기)을 찾습니다.
- NULL이 있는 조인에서 일반 비교·NULL 안전 비교·LEFT JOIN의 결과 행 수(4·5·6)를 손으로 계산하고 실행해 맞춥니다.
- ANSI 모드 켬/끔에서 잘못된 CAST와 정수 넘침이 오류인지 NULL·음수인지 구별합니다.
- 내장 함수·Python UDF·Arrow UDF·pandas UDF의 실행 계획과 비용 차이를 측정합니다.

<a id="sp03"></a>

</details>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Catalyst | 주문서를 다듬는 편집자 | Spark SQL에서 결과는 같게 유지하면서 불필요한 계산을 줄이도록 실행 전 계획을 다듬는 구성 요소 |
| 파싱된 논리 계획(parsed) | 받아 적은 주문서 | 이름만 있고 테이블·열이 무엇인지 아직 모름(`'UnresolvedRelation`) |
| 분석된 논리 계획(analyzed) | 메뉴판과 대조한 주문서 | 카탈로그로 테이블·열·타입을 확인한 계획 |
| 최적화된 논리 계획(optimized) | 동선을 줄인 주문서 | 규칙으로 바꾼 계획. 결과 의미는 같아야 함 |
| 물리 계획(physical plan) | 조리 순서표 | 실제 연산자(`HashAggregate`, `SortMergeJoin`, `Exchange`)와 데이터 분배 방식이 정해진 계획 |
| 조건 내리기(predicate pushdown) | 재료 손질을 산지에서 | 필터를 데이터를 읽는 쪽으로 최대한 내려 보내기 |
| 열 가지치기(column pruning) | 필요한 재료만 꺼내기 | 쓰지 않는 열은 읽지 않기 |
| 상수 접기(constant folding) | 1+1을 미리 2로 | 실행 전에 계산할 수 있는 식을 값으로 바꾸기 |
| NULL 안전 비교(`<=>`, `eqNullSafe`) | "둘 다 비었으면 같다" | 일반 `=`는 NULL과 비교하면 NULL(거짓 취급), `<=>`는 NULL끼리 참 |
| ANSI 모드 | 엄격한 검수 | `spark.sql.ansi.enabled`(4.x 기본 true). 잘못된 CAST·넘침을 오류로 냄. 끄면 NULL·순환값 |
| whole-stage codegen | 여러 단계를 한 손에 | 셔플 사이의 연산자들을 Java 메서드 하나로 생성·컴파일해 행마다 함수 호출 비용을 없앰. 계획의 `*` 표시 |
| Python UDF | 외주 요리사 | Python 함수를 행마다 적용. 실행기가 Python worker 프로세스로 행을 보내고 받음 |
| Arrow | 열 단위 포장 상자 | 열 단위 메모리 형식. JVM ↔ Python 사이 데이터를 묶음(배치)으로 직렬화 없이 전달 |
| pandas UDF | 묶음 외주 | Arrow 배치를 `pandas.Series`로 받아 한 번에 처리하는 UDF |

## 2. 구조

**그림 2-1. 물리 구조: Python UDF가 있는 태스크의 프로세스 경계**

```mermaid
flowchart TB
    subgraph EXEC["실행기 JVM"]
        CG1["생성 코드 블록 1<br/>Range · Filter (codegen)"]
        EVAL["BatchEvalPython / ArrowEvalPython<br/>행 묶음 송수신"]
        CG2["생성 코드 블록 2<br/>Project · 부분 집계 (codegen)"]
        JANINO["Janino 컴파일러<br/>생성 Java → 바이트코드"]
    end
    subgraph PYW["Python worker 프로세스 (실행기마다)"]
        FN["사용자 함수<br/>double_py · double_pd"]
    end
    CG1 -->|"행 전달"| EVAL
    EVAL -->|"소켓: pickle 묶음 또는 Arrow 배치"| FN
    FN -->|"결과 열"| EVAL
    EVAL -->|"행 전달"| CG2
    JANINO -.->|"컴파일된 클래스 적재"| CG1
    JANINO -.->|"컴파일된 클래스 적재"| CG2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CG1,CG2,EVAL proc
    class JANINO ctrl
    class FN ext
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 생성 코드 블록 | codegen이 묶은 연산자들. 계획에서 `*`가 붙은 연산자가 같은 블록 |
| BatchEvalPython | 일반 Python UDF. 행을 pickle로 묶어 보냄(Spark 4.3은 `spark.sql.execution.pythonUDF.arrow.enabled=true`라 `useArrow=False`로 명시해야 이 경로) |
| ArrowEvalPython | Arrow UDF·pandas UDF. 열 단위 Arrow 배치(기본 10,000행)로 보냄 |
| Python worker | 실행기가 띄우는 별도 파이썬 프로세스. 실행기의 `PYSPARK_PYTHON`을 씀 |
| Janino | 생성한 Java 소스를 실행 중에 컴파일 |

**그림 2-2. 논리 구조: Catalyst 네 단계**

```mermaid
flowchart LR
    SQL["SQL 문자열 · DataFrame 코드"] -->|"파서"| PARSED["파싱된 논리 계획<br/>Unresolved"]
    PARSED -->|"Analyzer + 카탈로그"| ANALYZED["분석된 논리 계획"]
    ANALYZED -->|"Optimizer 규칙 반복"| OPT["최적화된 논리 계획"]
    OPT -->|"Planner 전략"| PHYS["물리 계획"]
    PHYS -->|"codegen · AQE"| RDD["RDD · 태스크"]
    CAT[("카탈로그<br/>테이블 · 함수")] -.->|"이름 확인"| ANALYZED
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CAT store
```

## 3. 동작 흐름

### 3-1. 쿼리 하나의 컴파일

**그림 2-3a. 동작 흐름: SQL의 테이블과 열 확인**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자 코드
    participant P as 파서
    participant A as Analyzer
    participant O as Optimizer
    U->>P: spark.sql("SELECT ... LEFT JOIN ... WHERE r.rid = 'r1'")
    P-->>U: DataFrame (파싱된 계획만 보관)
    U->>A: collect()
    A->>A: 테이블·열·타입 확인, 오류면 AnalysisException
    A->>O: 분석된 계획
```

테이블과 열이 확인되면 어떤 순서와 방식으로 계산할지 결정합니다.

**그림 2-3b. 동작 흐름: 실행 계획을 정하고 첫 태스크 배정**

```mermaid
sequenceDiagram
    autonumber
    participant O as Optimizer
    participant L as Planner
    participant X as 실행 (AQE · codegen)
    O->>O: 상수 접기, 조건 내리기, NULL 거부 조건으로 outer → inner
    O->>L: 최적화된 계획
    L->>L: 조인 전략·집계 방식 선택, Exchange 삽입
    L->>X: 물리 계획
    X->>X: 셔플 사이 연산자를 codegen으로 묶고 스테이지 실행
```

분석 오류(없는 열 이름)는 action 전에, `DataFrame`을 만드는 순간에도 날 수 있습니다(클래식 모드는 즉시 분석). 실행 오류(ANSI CAST 실패)는 태스크가 실제 값을 만날 때 납니다.

<a id="sp04"></a>

### 3-2. Python UDF 한 묶음의 왕복

**그림 2-4. 동작 흐름: 실행기와 Python worker 사이의 배치 교환**

```mermaid
sequenceDiagram
    autonumber
    participant J as 실행기 태스크 (JVM)
    participant W as Python worker
    J->>W: worker 시작 또는 재사용 (spark.python.worker.reuse)
    J->>W: 함수 직렬화본 + 입력 타입
    loop 입력 행이 남아 있는 동안
        J->>W: 행 묶음 (pickle 100행 또는 Arrow 10,000행)
        W->>W: 함수 적용
        W-->>J: 결과 열 묶음
    end
    J->>J: 결과를 원래 행에 붙여 다음 연산자로
```

## 4. 기능 한눈에

| 하고 싶은 것 | API·설정 |
| --- | --- |
| 계획 네 단계 모두 보기 | `df.explain("extended")` |
| 물리 계획 요약과 연산자별 상세 | `df.explain("formatted")` |
| 생성 코드 보기 | `df.explain("codegen")` |
| 통계·비용 보기 | `df.explain("cost")`, 비용 기반 최적화는 `spark.sql.cbo.enabled`(기본 false) |
| NULL 안전 비교 | SQL `a <=> b`, DataFrame `a.eqNullSafe(b)` |
| 실패 대신 NULL | `try_cast`, `try_add`, `try_divide`, `try_to_timestamp` |
| ANSI 끄기(옛 동작) | `spark.sql.ansi.enabled=false` |
| Python 함수 | `@udf("long", useArrow=False)`, `@udf(..., useArrow=True)`, `@pandas_udf("long")` |
| codegen 끄기(비교용) | `spark.sql.codegen.wholeStage=false` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　필터와 조인 조건 → 최적화 전후 계획에서 바뀐 연산

1. **Skydive에 요청** “이 실습에서 ‘필터와 조인 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 2-1. 네 단계 계획에서 규칙이 바꾼 곳 찾기’입니다.
3. **결과 확인** **최적화 전후 계획에서 바뀐 연산**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 2-1에서 최적화기가 LEFT JOIN을 INNER JOIN으로 바꿔도 결과가 같은 이유는?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[00 강의 LAB 0-1](00-overview-first-job.md#lab-0-1-환경-준비)의 터미널에서 시작합니다.

### LAB 2-1. 네 단계 계획에서 규칙이 바꾼 곳 찾기

LEFT JOIN 뒤에 오른쪽 열을 거르는 WHERE와 항상 참인 `1 + 1 = 2`를 붙입니다.

```bash
spy <<'PY'
import re
from lab_session import session, plan_text
spark = session()
spark.createDataFrame([("l1", 1), ("l2", 1), ("l3", None), ("l4", 2)], "lid STRING, key INT").createOrReplaceTempView("l")
spark.createDataFrame([("r1", 1), ("r2", 1), ("r3", None)], "rid STRING, key INT").createOrReplaceTempView("r")
q = spark.sql("SELECT lid FROM l LEFT JOIN r ON l.key = r.key WHERE r.rid = 'r1' AND 1 + 1 = 2")
for sec in plan_text(q, "extended").split("== ")[1:4]:      # 파싱 · 분석 · 최적화 (물리는 LAB 2-4)
    head, body = sec.split(" ==\n", 1)
    print("##", head)
    print(re.sub(r"#\d+", "", body).strip())
PY
```

예상 출력:

<!-- lab: expect -->
```text
## Parsed Logical Plan
'Project ['lid]
+- 'Filter (('r.rid = r1) AND ((1 + 1) = 2))
   +- 'Join LeftOuter, ('l.key = 'r.key)
      :- 'UnresolvedRelation [l], [], false
      +- 'UnresolvedRelation [r], [], false
## Analyzed Logical Plan
lid: string
Project [lid]
+- Filter ((rid = r1) AND ((1 + 1) = 2))
   +- Join LeftOuter, (key = key)
      :- SubqueryAlias l
      :  +- View (`l`, [lid, key])
      :     +- LogicalRDD [lid, key], false
      +- SubqueryAlias r
         +- View (`r`, [rid, key])
            +- LogicalRDD [rid, key], false
## Optimized Logical Plan
Project [lid]
+- Join Inner, (key = key)
   :- Filter isnotnull(key)
   :  +- LogicalRDD [lid, key], false
   +- Project [key]
      +- Filter ((isnotnull(rid) AND (rid = r1)) AND isnotnull(key))
         +- LogicalRDD [rid, key], false
```

- **분석된 계획**은 파싱된 계획과 모양이 같고 이름만 확인됐습니다(`'UnresolvedRelation` → `LogicalRDD`).
- **최적화된 계획**에서 세 가지가 바뀌었습니다. ① `(1 + 1) = 2`가 사라졌습니다(상수 접기 후 참이라 제거). ② `Join LeftOuter`가 `Join Inner`가 됐습니다. WHERE의 `rid = 'r1'`은 오른쪽이 NULL인 행(매칭 실패한 왼쪽 행)을 어차피 버리므로 outer일 필요가 없습니다. ③ 필터가 조인 아래 오른쪽 입력으로 내려갔고 `isnotnull(key)`가 양쪽에 추가됐습니다.

### LAB 2-2. NULL이 있는 조인: 4 · 5 · 6행

손으로 먼저 셉니다. 왼쪽 key `1,1,NULL,2`, 오른쪽 key `1,1,NULL`입니다.

- 일반 `=` inner: key 1끼리 2×2 = **4쌍**(NULL끼리는 같지 않음).
- `<=>` inner: 4쌍 + NULL끼리 1쌍 = **5쌍**.
- 일반 `=` left: 4쌍 + 매칭 없는 왼쪽 l3·l4 = **6행**.

```bash
spy <<'PY'
from lab_session import session, show
spark = session()
l = spark.createDataFrame([("l1", 1), ("l2", 1), ("l3", None), ("l4", 2)], "lid STRING, key INT")
r = spark.createDataFrame([("r1", 1), ("r2", 1), ("r3", None)], "rid STRING, key INT")
print("inner =  :", l.join(r, l.key == r.key).count())
print("inner <=>:", l.join(r, l.key.eqNullSafe(r.key)).count())
print("left  =  :", l.join(r, l.key == r.key, "left").count())
l.createOrReplaceTempView("l"); r.createOrReplaceTempView("r")
print("-- 조건을 ON에 둘 때")
show(spark.sql("SELECT lid, rid FROM l LEFT JOIN r ON l.key = r.key AND r.rid = 'r1'"))
print("-- 조건을 WHERE에 둘 때")
show(spark.sql("SELECT lid, rid FROM l LEFT JOIN r ON l.key = r.key WHERE r.rid = 'r1'"))
PY
```

예상 출력:

<!-- lab: expect -->
```text
inner =  : 4
inner <=>: 5
left  =  : 6
-- 조건을 ON에 둘 때
l1 r1
l2 r1
l3 NULL
l4 NULL
-- 조건을 WHERE에 둘 때
l1 r1
l2 r1
```

LEFT JOIN에서 오른쪽 조건을 `ON`에 두면 "매칭 기준"이라 왼쪽 행 4개가 모두 남고, `WHERE`에 두면 "결과 필터"라 NULL 행이 사라집니다. LAB 2-1에서 최적화기가 outer를 inner로 바꾼 근거가 바로 이 차이입니다. 결과를 비교할 때 `distinct`로 중복을 지우면 4쌍과 5쌍의 차이가 가려지므로 쓰지 않습니다.

### LAB 2-3. ANSI 모드: 오류인가 NULL인가

```bash
spy <<'PY'
from lab_session import session
spark = session()
for ansi in ["true", "false"]:
    spark.conf.set("spark.sql.ansi.enabled", ansi)
    for sql in ["SELECT CAST('bad' AS INT)", "SELECT 2147483647 + 1", "SELECT try_cast('bad' AS INT), try_add(2147483647, 1)"]:
        try:
            print(f"ansi={ansi:5s} {sql:55s} → {tuple(spark.sql(sql).first())}")
        except Exception as e:
            print(f"ansi={ansi:5s} {sql:55s} → 오류 {str(e).split(']')[0].split('[')[-1]}")
PY
```

예상 출력:

<!-- lab: expect -->
```text
ansi=true  SELECT CAST('bad' AS INT)                               → 오류 CAST_INVALID_INPUT
ansi=true  SELECT 2147483647 + 1                                   → 오류 ARITHMETIC_OVERFLOW
ansi=true  SELECT try_cast('bad' AS INT), try_add(2147483647, 1)   → (None, None)
ansi=false SELECT CAST('bad' AS INT)                               → (None,)
ansi=false SELECT 2147483647 + 1                                   → (-2147483648,)
ansi=false SELECT try_cast('bad' AS INT), try_add(2147483647, 1)   → (None, None)
```

- Spark 4.x는 ANSI 모드가 기본입니다. 잘못된 문자열 CAST는 `CAST_INVALID_INPUT`, INT 넘침은 `ARITHMETIC_OVERFLOW` 오류로 작업이 실패합니다.
- ANSI를 끄면 같은 쿼리가 조용히 NULL과 `-2147483648`(순환값)을 돌려줍니다. 3.x에서 옮겨 온 코드가 4.x에서 갑자기 실패하는 대표 원인입니다.
- `try_*` 함수는 모드와 상관없이 NULL을 돌려줍니다. 실패를 NULL로 바꿀 곳만 골라서 씁니다.

### LAB 2-4. whole-stage codegen과 UDF가 끊는 경계

```bash
spy <<'PY'
import re
from pyspark.sql import functions as F
from pyspark.sql.functions import udf
from lab_session import session, plan, plan_text
spark = session(conf={"spark.sql.adaptive.enabled": "false", "spark.sql.shuffle.partitions": "2"})
@udf("long", useArrow=False)
def py_mod(x):
    return x % 1000
df = spark.range(1_000_000)
for label, e in [("내장 함수", F.col("id") % 1000), ("Python UDF", py_mod("id"))]:
    q = df.withColumn("amount_cents", e).filter("amount_cents > 500") \
          .groupBy((F.col("id") % 10).alias("k")).agg(F.sum("amount_cents"))
    print("==", label)
    plan(q)
    print(plan_text(q, "codegen").splitlines()[0])
PY
```

예상 출력:

<!-- lab: expect -->
```text
== 내장 함수
* HashAggregate(keys=[_groupingexpression], functions=[sum(amount_cents)])
  Exchange hashpartitioning(_groupingexpression, 2)
    * HashAggregate(keys=[_groupingexpression], functions=[partial_sum(amount_cents)])
      * Project [(id % 1000) AS amount_cents, (id % 10) AS _groupingexpression]
        * Filter ((id % 1000) > 500)
          * Range (0, 1000000, step=1, splits=2)
Found 2 WholeStageCodegen subtrees.
== Python UDF
* HashAggregate(keys=[_groupingexpression], functions=[sum(amount_cents)])
  Exchange hashpartitioning(_groupingexpression, 2)
    * HashAggregate(keys=[_groupingexpression], functions=[partial_sum(amount_cents)])
      * Project [pythonUDF0 AS amount_cents, (id % 10) AS _groupingexpression]
        BatchEvalPython [py_mod(id)], [pythonUDF0]
          * Project [id]
            * Filter (pythonUDF0 > 500)
              BatchEvalPython [py_mod(id)], [pythonUDF0]
                * Range (0, 1000000, step=1, splits=2)
Found 4 WholeStageCodegen subtrees.
```

- `*`가 붙은 연산자들이 생성 코드 한 블록입니다. 내장 함수 쿼리는 셔플(`Exchange`) 앞뒤로 블록 2개뿐입니다.
- Python UDF를 넣으면 `BatchEvalPython`이 블록을 끊어 4개가 됩니다. 그리고 UDF가 **두 번** 나옵니다. 필터(`amount_cents > 500`)와 출력 열에 같은 UDF 식이 있어서, 최적화기가 필터를 아래로 내리면서 식을 복제했기 때문입니다. 비싼 UDF라면 이 복제로 비용이 두 배가 됩니다.

### LAB 2-5. UDF 4종: 결과는 같고 경로는 다르다

```bash
spy <<'PY'
import pandas as pd
from pyspark.sql import functions as F
from pyspark.sql.functions import udf, pandas_udf
from lab_session import session, plan
spark = session()
@udf("long", useArrow=False)
def double_py(x): return None if x is None else x * 2
@udf("long", useArrow=True)
def double_arrow(x): return None if x is None else x * 2
@pandas_udf("long")
def double_pd(s: pd.Series) -> pd.Series: return s * 2
df = spark.createDataFrame([(1,), (None,), (2147483647,)], "amount_cents LONG")
for name, f in {"builtin": lambda c: c * 2, "python_udf": double_py, "arrow_udf": double_arrow, "pandas_udf": double_pd}.items():
    q = df.select(f(F.col("amount_cents")).alias("v"))
    print(f"{name:10s}", [r.v for r in q.collect()])
    plan(q)
PY
```

예상 출력:

<!-- lab: expect -->
```text
builtin    [2, None, 4294967294]
* Project [(amount_cents * 2) AS v]
  * Scan ExistingRDD
python_udf [2, None, 4294967294]
* Project [pythonUDF0 AS v]
  BatchEvalPython [double_py(amount_cents)], [pythonUDF0]
    * Scan ExistingRDD
arrow_udf  [2, None, 4294967294]
* Project [pythonUDF0 AS v]
  ArrowEvalPython [double_arrow(amount_cents)], [pythonUDF0], 101
    * Scan ExistingRDD
pandas_udf [2, None, 4294967294]
* Project [pythonUDF0 AS v]
  ArrowEvalPython [double_pd(amount_cents)], [pythonUDF0], 200
    * Scan ExistingRDD
```

- NULL과 INT 최댓값의 두 배까지 네 방식 모두 같은 값을 냅니다(입력을 LONG으로 둔 이유). 정상·NULL·경계값을 함께 비교해야 UDF 교체가 안전합니다.
- 일반 UDF는 `BatchEvalPython`, Arrow UDF와 pandas UDF는 `ArrowEvalPython`입니다. 끝 숫자(101, 200)는 실행 방식 코드(Arrow 스칼라 UDF, pandas 스칼라 UDF)입니다.

### LAB 2-6. 비용 비교(5백만 행)

```bash
spy <<'PY'
import time, pandas as pd
from pyspark.sql import functions as F
from pyspark.sql.functions import udf, pandas_udf
from lab_session import session
spark = session()
@udf("long", useArrow=False)
def double_py(x): return x * 2
@udf("long", useArrow=True)
def double_arrow(x): return x * 2
@pandas_udf("long")
def double_pd(s: pd.Series) -> pd.Series: return s * 2
for name, f in {"builtin": lambda c: c * 2, "python_udf": double_py, "arrow_udf": double_arrow, "pandas_udf": double_pd}.items():
    best = 1e9
    for _ in range(2):
        df = spark.range(5_000_000)              # 매번 새 DataFrame: 셔플 재사용 방지
        t = time.time(); v = df.select(f(F.col("id")).alias("v")).agg(F.sum("v")).first()[0]
        best = min(best, time.time() - t)
    print(f"{name:10s} 합 {v}  {best:.2f}초")
PY
```

출력 예시(시간은 CPU마다 다름, 4코어 VM):

```text
builtin    합 24999995000000  0.20초
python_udf 합 24999995000000  1.16초
arrow_udf  합 24999995000000  0.60초
pandas_udf 합 24999995000000  0.42초
```

같은 계산인데 내장 함수 대비 일반 Python UDF가 약 6배, pandas UDF가 약 2배 느립니다. 차이는 계산이 아니라 **JVM ↔ Python 왕복과 직렬화**에서 나옵니다. 내장 함수로 쓸 수 있으면 내장 함수, Python이 꼭 필요하면 배치로 받는 pandas UDF가 먼저입니다. 같은 DataFrame으로 두 번 재면 두 번째는 [01 LAB 1-3](01-execution-model.md#lab-1-3-같은-action을-두-번-셔플-재사용과-캐시)의 셔플 재사용 때문에 거의 0초가 나오므로 매번 새로 만들었습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| ANSI 모드 기본 켜짐(4.0부터) | 잘못된 CAST·넘침·0 나누기가 오류 | 데이터 정제 단계에서 `try_*`, 업그레이드 시 회귀 테스트 |
| Python UDF는 최적화기에 불투명 | 내부를 모르니 조건 내리기·상수 접기 불가, 식이 복제되면 여러 번 호출(LAB 2-4) | 내장 함수 우선, UDF 결과를 한 번 계산해 열로 만든 뒤 사용 |
| UDF 결정성 가정 | Spark는 UDF를 결정적이라 보고 재배치·재실행 | 난수·외부 호출 UDF는 `.asNondeterministic()` |
| Arrow 배치 크기 | `spark.sql.execution.arrow.maxRecordsPerBatch` 기본 10,000행. 넓은 행이면 Python 메모리 급증 | 넓은 행은 값을 줄임 |
| codegen 크기 한도 | 메서드가 `spark.sql.codegen.hugeMethodLimit`(65,535바이트)를 넘거나 열이 `spark.sql.codegen.maxFields`(100)를 넘으면 codegen을 포기 | 매우 넓은 `select`를 나눔, 계획의 `*` 확인 |
| 비용 기반 최적화 꺼짐 | `spark.sql.cbo.enabled=false`. 통계 없이 크기 추정만으로 계획 | 필요하면 `ANALYZE TABLE ... COMPUTE STATISTICS`와 CBO 켜기 |
| pandas 3 경고 | PySpark 4.3이 pandas 3을 아직 완전 지원하지 않음 | `pandas<3` |
| NULL 비교 | `=`는 NULL과 비교하면 NULL → 조인·필터에서 빠짐 | 의도가 "NULL끼리 같음"이면 `<=>` |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `[CAST_INVALID_INPUT]` 오류 | ANSI 모드에서 잘못된 문자열 | 문제 값 찾기: `df.filter(F.expr("try_cast(c AS INT)").isNull() & F.col("c").isNotNull())` |
| `[UNRESOLVED_COLUMN]` | 열 이름·대소문자·별칭 | `df.printSchema()`, `explain("extended")`의 분석 단계 |
| LEFT JOIN 결과가 INNER처럼 줄어듦 | 오른쪽 열 조건을 WHERE에 둠 | 최적화된 계획의 `Join Inner`, 조건을 ON으로 |
| UDF가 예상보다 많이 호출됨 | 식 복제(필터·출력에 같은 UDF) | `plan()`에서 `BatchEvalPython` 개수 |
| UDF가 느림 | 행 단위 직렬화 | Arrow·pandas UDF로 교체, 내장 함수 검토 |
| `ModuleNotFoundError` (UDF 안) | Python worker가 다른 파이썬 | `PYSPARK_PYTHON`, 실행기 노드의 패키지 |

## 확인 문제

1. LAB 2-1에서 최적화기가 LEFT JOIN을 INNER JOIN으로 바꿔도 결과가 같은 이유는?
2. 왼쪽 key `1,NULL`, 오른쪽 key `NULL,NULL`일 때 `<=>` inner join 결과는 몇 행인가요?
3. Spark 3.5에서 잘 돌던 `CAST(code AS INT)`가 4.3에서 실패합니다. 원인과 두 가지 대처는?
4. 같은 계산을 Python UDF로 바꿨더니 실행 계획의 `*` 블록 수가 늘었습니다. 무엇을 뜻하나요?

<details><summary>답 보기</summary>

1. WHERE의 `r.rid = 'r1'`은 오른쪽이 NULL인 행을 거짓으로 버립니다. LEFT JOIN만이 만드는 행(매칭 실패한 왼쪽 + 오른쪽 NULL)이 전부 버려지므로 INNER와 같습니다.
2. 2행입니다. 왼쪽 NULL 하나가 오른쪽 NULL 두 개와 각각 같다고 판정됩니다.
3. 4.0부터 ANSI 모드가 기본이라 잘못된 문자열이 오류가 됩니다. 실패를 NULL로 받을 곳은 `try_cast`, 전체를 옛 동작으로 돌리려면 `spark.sql.ansi.enabled=false`(권장하지 않음).
4. UDF 앞뒤로 생성 코드 블록이 끊겼다는 뜻입니다. 그 사이에서 행을 Python worker로 보내고 받는 비용이 생깁니다.

</details>

---

[← 01 실행 모델](01-execution-model.md) · [학습 순서](../learning-path.md) · [다음: 03 셔플·조인 →](03-shuffle-joins.md)
