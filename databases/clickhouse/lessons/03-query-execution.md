# 03. 쿼리 실행 딥다이브 — SQL 한 줄이 여러 스레드의 작업이 되기까지

[← 02 MergeTree part·granule·정렬 키](02-mergetree-parts-index.md) · [학습 순서](../learning-path.md) · [다음: 04 INSERT·merge·mutation →](04-insert-merge-mutation.md)

[용어 사전](../glossary.md) · [공식 문서](https://clickhouse.com/docs/guides/developer/understanding-query-execution-with-the-analyzer)

SQL 한 줄을 여러 스레드가 어떻게 나눠 실행할까요? ClickHouse는 어떤 표에서 무엇을 읽을지 정한 뒤, 읽기·필터링·집계 단계를 연결합니다. 실행 계획에서 수천~수만 행씩 묶은 **블록**이 어느 단계를 거치는지 따라갑니다.

이 강의를 마치면:

- `EXPLAIN AST / SYNTAX / PLAN / PIPELINE`이 각각 어느 단계를 보여 주는지 구분합니다.
- `max_threads`를 바꿔 같은 쿼리의 시간과 메모리가 어떻게 달라지는지 실측합니다.
- `query_id`로 `system.query_log`에서 읽은 행·마크·메모리를 찾아 느린 쿼리의 원인을 좁힙니다.
- 메모리 한도 오류(Code 241)를 일부러 내 보고, 디스크로 넘기는 외부 집계로 통과시켜 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Parser / AST | 문장을 품사별로 쪼갠 문법 나무 | SQL 문자열을 구문 나무(Abstract Syntax Tree)로 바꾼 결과. 아직 열이 실제로 있는지 모름 |
| Analyzer | 문장의 뜻을 확인하는 교정자 | 테이블·열 이름을 실제 객체에 연결하고 타입을 정하며, 상수 계산·조건 정리를 함. 26.8은 새 Analyzer가 기본 |
| Query Plan | 작업 순서표 | 읽고, 조건에 맞는 행을 고르고, 집계하고, 정렬하는 등 쿼리를 처리할 단계를 정한 계획 |
| Pipeline / Processor | 공장 컨베이어와 작업자 | Plan의 각 단계를 실제로 일하는 작업자(Processor)로 펼쳐 포트로 연결한 것 |
| Block | 컨베이어 위 상자 하나 | 여러 행을 열별 배열로 묶은 처리 단위. 한 번에 한 행이 아니라 한 상자씩 흐름 |
| `max_threads` | 동시에 일하는 작업자 수 | 한 쿼리가 쓰는 처리 스레드 수. 기본은 CPU 코어 수 |
| PREWHERE | 짐 풀기 전 송장만 먼저 확인 | 조건 열만 먼저 읽어 걸러 낸 뒤 나머지 열을 읽는 최적화. MergeTree가 자동 적용 |
| `query_id` | 택배 송장 번호 | 쿼리마다 붙는 ID. 실행 기록(`system.query_log`)을 찾는 열쇠 |
| ProfileEvents | 작업 일지의 세부 항목 | 읽은 part·마크·행·바이트 등 쿼리별 카운터 묶음 |
| 외부 집계 | 책상이 꽉 차면 서랍에 옮겨 두기 | GROUP BY 중간 결과가 기준 크기를 넘으면 디스크에 써 두고 나중에 합침 |

## 2. 구조

**그림 3-1. 논리 구조: 파서에서 Pipeline까지 쿼리 처리 단계**

```mermaid
flowchart LR
    SQL["SQL 문자열"] --> P["Parser<br/>AST 생성"]
    P --> A["Analyzer<br/>이름·타입 확정<br/>조건 정리"]
    A --> QP["Query Plan<br/>Step 목록<br/>인덱스로 읽을 범위 결정"]
    QP --> PL["Pipeline<br/>Processor × max_threads"]
    PL --> E["실행기<br/>스레드 풀이 블록 처리"]
    E --> R["결과 블록 → 클라이언트"]
    E -.기록.-> L[("system.query_log<br/>system.processes")]
```

**그림 3-2. 물리 구조: Pipeline이 스레드에 놓이는 모습**

```mermaid
flowchart TB
    subgraph SRV["clickhouse-server 프로세스"]
        subgraph POOL["쿼리 스레드 max_threads개"]
            T1["스레드 1<br/>part A 읽기 → 필터 → 부분 집계"]
            T2["스레드 2<br/>part B 읽기 → 필터 → 부분 집계"]
            TN["스레드 N"]
        end
        M["합치기 단계<br/>부분 집계 병합"]
        T1 --> M
        T2 --> M
        TN --> M
        MC[("mark cache")]
    end
    DISK[("/var/lib/clickhouse<br/>part 열 파일 + OS 페이지 캐시")] --> T1
    DISK --> T2
    MC -.-> T1
    M --> CL["클라이언트"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class T1,T2,TN,M proc
    class MC,DISK store
    class CL ext
```

| 구성 | 하는 일 | 확인 방법 |
| --- | --- | --- |
| Parser | SQL을 AST로 바꿈. 문법 오류(Code 62)는 여기서 남 | `EXPLAIN AST` |
| Analyzer | 열·테이블 확인, 타입 결정, 상수 접기, `WHERE`를 `PREWHERE`로 옮길 후보 선정 | `EXPLAIN SYNTAX`, `EXPLAIN QUERY TREE` |
| Planner | Step 목록 생성, 정렬 키·파티션으로 읽을 part와 granule 선택 | `EXPLAIN PLAN`, `EXPLAIN indexes = 1` |
| Pipeline | Step을 Processor로 펼치고 스레드 수만큼 복제, `Resize`로 갈래를 합치거나 나눔 | `EXPLAIN PIPELINE` |
| 실행기 | 준비된 Processor를 스레드 풀에서 돌림, 메모리 한도 감시 | `system.processes`, `KILL QUERY` |
| 기록 | 시작·종료·오류와 카운터 저장(기본 약 7.5초마다 디스크로 flush) | `system.query_log`, `SYSTEM FLUSH LOGS` |

## 3. 동작 흐름: SELECT 한 번의 일생

**그림 3-3a. 동작 흐름: SELECT의 실행 파이프라인 구성**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트(curl)
    participant S as HTTP 핸들러
    participant A as Parser·Analyzer
    participant P as Planner
    participant X as Pipeline 실행기
    participant M as MergeTree part
    participant L as query_log
    C->>S: POST SQL (query_id, 설정 포함)
    S->>L: QueryStart 기록
    S->>A: SQL 해석 → 쿼리 트리
    A->>P: 의미가 확정된 쿼리
    P->>M: 정렬 키·파티션으로 읽을 granule 고르기
    P->>X: Plan → Pipeline (Processor × max_threads)
```

계획을 실제로 수행하는 단위는 블록입니다. 각 스레드가 부분 결과를 만듭니다.

**그림 3-3b. 동작 흐름: 블록별 처리와 최종 결과 전송**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트(curl)
    participant X as Pipeline 실행기
    participant M as MergeTree part
    participant L as query_log
    loop 블록마다
        X->>M: 필요한 열만 granule 단위로 읽기 (PREWHERE 먼저)
        X->>X: 필터 → 부분 집계 (스레드별)
    end
    X->>X: 스레드별 부분 결과 합치기, 정렬·LIMIT
    X-->>C: 결과 블록 스트리밍
    X->>L: QueryFinish + ProfileEvents (읽은 행·마크·메모리)
```

- 5단계에서 **읽을 범위가 먼저 정해집니다.** 그래서 `EXPLAIN indexes = 1`만 봐도 실행 전에 얼마나 읽을지 압니다.
- 7~8단계는 스레드마다 따로 돌고, 9단계에서 합칩니다. 스레드가 많을수록 **부분 결과를 동시에 들고 있어 메모리가 늘어납니다.**
- 실행 기록은 메모리 버퍼에 먼저 쌓였다가 주기적으로 테이블에 써집니다. 방금 실행한 쿼리를 바로 찾으려면 `SYSTEM FLUSH LOGS`를 먼저 실행합니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 구문 나무 보기 | `EXPLAIN AST SELECT ...` |
| 정리된 SQL 보기 | `EXPLAIN SYNTAX SELECT ...` |
| 실행 계획 + 인덱스 사용 | `EXPLAIN indexes = 1 SELECT ...` |
| 실제 작업자 구성 | `EXPLAIN PIPELINE SELECT ...` |
| 스레드 수 지정 | `SELECT ... SETTINGS max_threads = 1` 또는 URL `?max_threads=1` |
| 쿼리 ID 지정 | HTTP `?query_id=...`, 클라이언트 `--query_id` |
| 실행 기록 조회 | `SELECT ... FROM system.query_log WHERE query_id = '...'` |
| 실행 중 쿼리 | `SELECT * FROM system.processes` |
| 쿼리 중단 | `KILL QUERY WHERE query_id = '...' SYNC` |
| 쿼리 메모리 한도 | `SETTINGS max_memory_usage = 600000000` |
| GROUP BY 디스크 사용 | `SETTINGS max_bytes_before_external_group_by = 50000000` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　필터와 집계 순서 → 실행 단계별 처리량

1. **Skydive에 요청** “이 실습에서 ‘필터와 집계 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. 실험용 큰 테이블 만들기’입니다.
3. **결과 확인** 메모리 오류 241을 확인한 뒤, 디스크 기록량과 기준 결과 세 행을 대조하세요. Skydive에 “내 결과와 아래 재검증 기록을 비교하고, 차이가 있으면 처음 달라진 단계에서 멈춰 줘.”라고 요청하세요.

**마무리 질문** max&#95;threads를 1에서 4로 올렸더니 시간은 절반, 메모리는 4배가 됐습니다. 읽은 바이트는 왜 그대로일까요?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

기준 버전: ClickHouse 26.8.56.12. 시간(ms)과 메모리는 장비마다 다르므로 대략적인 크기와 비율을 봅니다.

```bash
# 저장소 루트에서
source databases/clickhouse/labs/env.sh
chq "SELECT version()"
chq "CREATE DATABASE IF NOT EXISTS l03"
```

### LAB 3-1. 실험용 큰 테이블 만들기

`lab.events`(50만 행)는 너무 빨리 끝나서 스레드 차이가 잘 안 보입니다. 2,000만 행 테이블을 따로 만듭니다.

```bash
chq "CREATE TABLE l03.big (id UInt64, user_id UInt32, amount UInt32)
     ENGINE = MergeTree ORDER BY id"
chq "INSERT INTO l03.big
     SELECT number, number % 1000000, cityHash64(number) % 5000 FROM numbers(20000000)"
sleep 5
chq "SELECT count() AS parts, sum(rows), formatReadableSize(sum(bytes_on_disk))
     FROM system.parts WHERE database = 'l03' AND table = 'big' AND active"
```

예상 출력:

<!-- lab: expect -->
```text
3	20000000	210.19 MiB
```

part 수는 background merge 진행에 따라 조금씩 다를 수 있습니다(04 강의에서 다룸).

### LAB 3-2. AST → SYNTAX → PLAN: 단계별 모습 보기

```bash
Q="SELECT country, count() FROM events WHERE event_type = 'purchase' GROUP BY country"
chq "EXPLAIN AST $Q FORMAT TSVRaw"
chq "EXPLAIN SYNTAX SELECT country, count() FROM events
     WHERE event_type = 'purchase' AND 1 = 1 GROUP BY country FORMAT TSVRaw"
chq "EXPLAIN indexes = 1 $Q FORMAT TSVRaw"
```

예상 출력:

<!-- lab: expect -->
```text
SelectWithUnionQuery (children 2)
 ExpressionList (children 1)
  SelectQuery (children 4)
   ExpressionList (children 2)
    Identifier country
    Function count (children 1)
     ExpressionList
   TablesInSelectQuery (children 1)
    TablesInSelectQueryElement (children 1)
     TableExpression (children 1)
      TableIdentifier events
   Function equals (children 1)
    ExpressionList (children 2)
     Identifier event_type
     Literal \'purchase\'
   ExpressionList (children 1)
    Identifier country
 Identifier TSVRaw
SELECT
    country,
    count()
FROM events
WHERE and(equals(event_type, 'purchase'), equals(1, 1))
GROUP BY country
Output: country, count()

Aggregating
│  Keys: country
│  Aggregates: count()
│  Skip merging: 0
└──ReadFromMergeTree (lab.events)
      Read type: Default
      Parts: 6 | Granules: 8
      Output: country
      Prewhere filter
      Prewhere filter column:  event_type = 'purchase'
      Indexes:
        Min-Max
          Condition: true
          Parts: 6/6
          Granules: 62/62
        Partition
          Condition: true
          Parts: 6/6
          Granules: 62/62
        PrimaryKey
          Keys:
            event_type
          Condition: (event_type in ['purchase', 'purchase'])
          Parts: 6/6
          Granules: 8/62
          Search Algorithm: binary search
        Ranges: 6
```

읽는 법:

- AST는 **문법만** 봅니다. `Identifier country`가 실제로 있는 열인지 아직 모릅니다.
- `EXPLAIN SYNTAX`는 연산자를 함수 형태(`equals`, `and`)로 바꾼 정리본입니다.
- `PLAN`에서 `WHERE`가 **`Prewhere filter`로 옮겨졌고**, 정렬 키 첫 열이 `event_type`이라 **62개 granule 중 8개만** 읽기로 정해졌습니다. 이 결정은 실행 전에 끝납니다.

### LAB 3-3. Pipeline과 스레드 수: 1개 vs 4개

```bash
Q="SELECT user_id, sum(amount) AS s FROM l03.big GROUP BY user_id ORDER BY s DESC LIMIT 3"
chq "$Q"
chq "EXPLAIN PIPELINE $Q FORMAT TSVRaw" max_threads=1 | head -8
chq "EXPLAIN PIPELINE $Q FORMAT TSVRaw" max_threads=4 | grep -E 'Aggregating|Resize|MergeTreeSelect'

for t in 1 4; do for r in 1 2 3; do
  ID=$(newid); chq "$Q" query_id=$ID max_threads=$t >/dev/null
  echo "max_threads=$t $(qlog $ID)"
done; done
```

예상 출력:

<!-- lab: expect -->
```text
641015	78138
482812	77749
473578	77581
(Expression)
ExpressionTransform
  (Limit)
  Limit
    (Sorting)
    MergeSortingTransform
      LimitsCheckingTransform
        PartialSortingTransform
              (Aggregating)
              Resize 4 → 4
                AggregatingTransform × 4
                    MergeTreeSelect(pool: ReadPool, algorithm: Thread) × 4 0 → 1
max_threads=1 {"read_rows":20000000,"read_bytes":"152.59 MiB","result_rows":3,"ms":454,"memory":"74.72 MiB"}
max_threads=1 {"read_rows":20000000,"read_bytes":"152.59 MiB","result_rows":3,"ms":298,"memory":"43.22 MiB"}
max_threads=1 {"read_rows":20000000,"read_bytes":"152.59 MiB","result_rows":3,"ms":359,"memory":"43.22 MiB"}
max_threads=4 {"read_rows":20000000,"read_bytes":"152.59 MiB","result_rows":3,"ms":140,"memory":"166.11 MiB"}
max_threads=4 {"read_rows":20000000,"read_bytes":"152.59 MiB","result_rows":3,"ms":141,"memory":"166.11 MiB"}
max_threads=4 {"read_rows":20000000,"read_bytes":"152.59 MiB","result_rows":3,"ms":160,"memory":"166.11 MiB"}
```

`max_threads=4`의 PIPELINE에는 `AggregatingTransform × 4`, `MergeTreeSelect(...) × 4`처럼 작업자가 4개씩 생깁니다. 결과:

- **읽은 양은 똑같고**(2,000만 행·152 MiB), 시간은 약 350 ms → 약 170 ms로 줄었습니다.
- 대신 메모리는 약 43 MiB → 약 166 MiB로 **4배 가까이** 늘었습니다. 스레드마다 100만 개 키의 부분 집계표를 따로 들고 있다가 마지막에 합치기 때문입니다.
- 첫 실행이 조금 느린 것은 디스크 캐시가 비어 있어서입니다. 비교는 2·3번째 값으로 합니다.

### LAB 3-4. query_log에서 쿼리 증거 찾기

```bash
ID=$(newid)
chq "SELECT count() FROM events WHERE event_type = 'purchase'" query_id=$ID
chq "SYSTEM FLUSH LOGS"
chj "SELECT type, query_duration_ms, read_rows,
            ProfileEvents['SelectedParts'] AS parts,
            ProfileEvents['SelectedMarks'] AS marks,
            ProfileEvents['SelectedRows']  AS rows,
            ProfileEvents['SelectedBytes'] AS bytes
     FROM system.query_log WHERE query_id = '$ID'
     ORDER BY event_time_microseconds" | jq -c .
```

예상 출력:

<!-- lab: expect -->
```text
20091
{"type":"QueryStart","query_duration_ms":0,"read_rows":0,"parts":0,"marks":0,"rows":0,"bytes":0}
{"type":"QueryFinish","query_duration_ms":4,"read_rows":65536,"parts":6,"marks":8,"rows":65536,"bytes":65756}
```

- 한 쿼리당 `QueryStart`와 `QueryFinish`(실패 시 `ExceptionWhileProcessing`) 두 줄이 남습니다.
- `marks 8` = LAB 3-2 계획의 `Granules: 8`과 같습니다. 8 granule × 8,192행 = **65,536행**만 읽고 그중 20,091행이 조건에 맞았습니다.
- 느린 쿼리를 볼 때 순서: `read_rows`가 결과에 비해 너무 큰가 → `marks`가 전체 granule 대비 큰가(정렬 키가 조건에 안 맞음) → `memory_usage`가 큰가(집계 키가 많음).

<a id="lab-recheck"></a>

### LAB 3-5. 메모리 한도 오류 내고 외부 집계로 통과시키기

> **재검증 통과 · 2026-12-27**　외부 집계를 끄면 오류 241이 발생했습니다. 켜면 35조각, 압축 후 153,267,628바이트를 디스크에 썼고 결과 세 행이 일치했습니다. 조각 수는 실행마다 달라질 수 있습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639266)

키가 1,000만 개인 GROUP BY를 스레드 1개로 돌리면 약 640 MiB를 씁니다. 한도를 600 MB로 걸어 봅니다.

```bash
Q="SELECT id % 10000000 AS k, sum(amount) AS s FROM l03.big GROUP BY k ORDER BY s DESC LIMIT 3"

# (1) 기준 결과 세 행을 모두 보관합니다.
ID=$(newid)
baseline=$(chq "$Q" query_id="$ID" max_threads=1)
echo "$baseline"
qlog "$ID"

# (2) 한도 600 MB, 디스크 사용 끔
chq "$Q" max_threads=1 max_memory_usage=600000000 max_bytes_ratio_before_external_group_by=0

# (3) 같은 한도에서 50 MB부터 외부 집계
ID=$(newid)
spilled=$(chq "$Q" query_id="$ID" max_threads=1 max_memory_usage=600000000 \
  max_bytes_before_external_group_by=50000000)
[ "$(wc -l <<< "$baseline")" -eq 3 ] && [ "$baseline" = "$spilled" ] && echo "같은 결과 3행"

# 결과를 받았어도 QueryFinish가 아직 없을 수 있습니다. 쿼리는 다시 보내지 않습니다.
for i in {1..10}; do
  chq "SYSTEM FLUSH LOGS" >/dev/null
  stats=$(chj "SELECT ProfileEvents['ExternalAggregationWritePart'] AS spill_parts,
                      ProfileEvents['ExternalAggregationCompressedBytes'] AS spill_bytes,
                      memory_usage, query_duration_ms AS ms
               FROM system.query_log WHERE query_id = '$ID' AND type = 'QueryFinish'")
  [ -n "$stats" ] && break
  sleep 1
done
jq -ec 'select((.spill_parts|tonumber) > 0 and (.spill_bytes|tonumber) > 0)' <<< "$stats" &&
  echo "외부 집계 기록 확인"
```

예상 출력의 핵심 줄입니다. `spill_parts`와 `spill_bytes`는 실제 측정값을 읽습니다.

<!-- lab: expect -->
```text
8700145	9998
{"read_rows":20000000,"read_bytes":"228.88 MiB","result_rows":3,"ms":1461,"memory":"641.17 MiB"}
Code: 241. DB::Exception: Query memory limit exceeded
같은 결과 3행
외부 집계 기록 확인
```

- (2)는 집계 도중 메모리 한도를 넘어 쿼리 전체가 실패합니다.
- (3)은 디스크에 쓴 조각 수와 바이트 수가 모두 양수이고 세 행이 기준 결과와 같아야 통과합니다. 기록이 없으면 쿼리 ID와 `system.query_log` 설정을 확인합니다.
- 마지막에 조각을 합치는 단계도 메모리를 쓰므로 외부 집계 기준을 한도보다 충분히 낮게 잡습니다. 여기서는 1/12입니다. `memory_usage`와 `ms`로 메모리 절감과 시간 비용을 비교하세요.

### LAB 3-6. 실행 중인 쿼리 보고 멈추기

```bash
# 오래 걸리는 쿼리를 백그라운드로 실행
chq "SELECT sum(cityHash64(number)) FROM numbers(100000000000)" \
  query_id=long1 max_threads=1 > /tmp/long.out 2>&1 &
sleep 3
chj "SELECT query_id, round(elapsed, 1) AS sec, read_rows, formatReadableSize(memory_usage) AS mem
     FROM system.processes WHERE query_id = 'long1'" | jq -c .
chq "KILL QUERY WHERE query_id = 'long1' SYNC"
sleep 1; cat /tmp/long.out
```

예상 출력:

<!-- lab: expect -->
```text
{"query_id":"long1","sec":3,"read_rows":4814494854,"mem":"1.59 MiB"}
finished	long1	lab	SELECT sum(cityHash64(number)) FROM numbers(100000000000)
Code: 394. DB::Exception: Query was cancelled. (QUERY_WAS_CANCELLED) (version 26.8.56.12 (official build))
```

`system.processes`는 **지금 도는 쿼리만** 보여 줍니다(끝나면 사라지고 `query_log`에 남음). `KILL QUERY ... SYNC`는 쿼리가 실제로 멈출 때까지 기다린 뒤 `finished`를 출력하고, 쿼리를 보낸 쪽은 Code 394를 받습니다.

### 정리

```bash
chq "DROP DATABASE IF EXISTS l03 SYNC"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 스레드를 늘리면 메모리도 늘어남 | GROUP BY 키가 많으면 스레드마다 부분 집계표를 들고 있어 메모리가 거의 스레드 수만큼 커짐 | 큰 집계는 `max_threads`를 줄이거나 메모리 한도와 외부 집계를 함께 설정 |
| 메모리 한도를 넘으면 쿼리 전체 실패 | Code 241, 부분 결과 없음 | `max_memory_usage`(쿼리), 사용자·서버 한도를 정하고, 큰 집계는 외부 집계 기준을 한도보다 훨씬 낮게 |
| 외부 집계는 느리고 메모리를 크게 줄이지 못할 수 있음 | 디스크 쓰기·읽기로 2배 이상 느려짐, 합치는 단계에서도 메모리 사용 | 키 수 줄이기(사전 집계·MV), 키 범위로 나눠 여러 번 실행 |
| `query_log`는 바로 안 보임 | 방금 실행한 쿼리가 조회되지 않음 | `SYSTEM FLUSH LOGS` 후 조회 |
| `query_log`도 디스크를 씀 | 오래 쌓이면 용량 차지 | 서버 설정의 TTL로 보존 기간 지정 |
| `EXPLAIN PLAN`의 Granules는 계획 단계 추정 | PREWHERE·스킵 인덱스로 실제 읽은 행은 다를 수 있음 | 최종 판단은 `query_log`의 `read_rows`, `SelectedMarks` |
| `KILL QUERY`는 즉시 멈추지 않을 수 있음 | 블록 처리 사이에서 취소를 확인하므로 무거운 블록이 끝날 때까지 기다림 | `SYNC`로 끝까지 확인하거나 `ASYNC` 후 `system.processes` 재확인 |
| 첫 실행은 느림 | 디스크 캐시가 비어 있어 시간이 튐 | 벤치마크는 같은 쿼리를 여러 번 실행해 2번째 이후 값 비교 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 결과는 몇 행인데 오래 걸림 | `query_log`의 `read_rows`·`SelectedMarks`. 전체 granule을 다 읽었다면 조건이 정렬 키 앞쪽 열과 맞는지(02 강의) |
| Code 241 MEMORY_LIMIT_EXCEEDED | 오류의 `While executing ...` 부분(집계·JOIN·정렬 중 어디), GROUP BY 키 개수, `max_threads` |
| Code 62 SYNTAX_ERROR | Parser 단계 오류. HTTP로는 한 요청에 SQL 하나만 보낼 수 있음(`Multi-statements are not allowed`) |
| Code 47 UNKNOWN_IDENTIFIER | Analyzer 단계 오류. 열 이름·별칭·database 지정 확인 |
| `query_log`에 쿼리가 없음 | `SYSTEM FLUSH LOGS`를 했는가, `query_id`를 정확히 넘겼는가, `log_queries` 설정 |
| CPU는 노는데 느림 | `EXPLAIN PIPELINE`에서 `× N`이 1인 구간(정렬 키 순서 읽기 `InOrder`, 마지막 합치기), 디스크 읽기 대기 |

## 8. 더 보기

- 쿼리 실행 단계와 Analyzer: [Understanding query execution with the analyzer](https://clickhouse.com/docs/guides/developer/understanding-query-execution-with-the-analyzer)
- EXPLAIN 종류: [EXPLAIN Statement](https://clickhouse.com/docs/sql-reference/statements/explain)
- 실행 기록 테이블: [system.query_log](https://clickhouse.com/docs/operations/system-tables/query_log), [system.processes](https://clickhouse.com/docs/operations/system-tables/processes)
- 외부 집계: [GROUP BY in External Memory](https://clickhouse.com/docs/sql-reference/statements/select/group-by#group-by-in-external-memory)
- 쿼리 중단: [KILL Statements](https://clickhouse.com/docs/sql-reference/statements/kill)

## 확인 문제

1. `max_threads`를 1에서 4로 올렸더니 시간은 절반, 메모리는 4배가 됐습니다. 읽은 바이트는 왜 그대로일까요?
2. `EXPLAIN indexes = 1`에서 `Granules: 8/62`가 나왔습니다. 실행 후 `query_log`의 `read_rows`는 대략 얼마일까요?
3. 메모리 한도를 600 MB로 두고 외부 집계 기준을 550 MB로 잡았더니 여전히 Code 241이 납니다. 왜일까요?

<details><summary>답 보기</summary>

1. 스레드 수는 **누가 몇 명이 나눠 읽느냐**만 바꿉니다. 읽을 granule은 계획 단계에서 정렬 키·파티션으로 이미 정해졌으므로 총량은 같습니다. 메모리는 스레드마다 부분 집계표를 따로 들고 있어서 늘어납니다.
2. 8 × 8,192 = 약 65,536행입니다(LAB 3-4 실측과 같음). 마지막 granule이 덜 찼거나 PREWHERE로 더 걸러지면 조금 다를 수 있습니다.
3. 디스크에 쓰는 시점(550 MB)과 한도(600 MB) 사이 여유가 너무 작습니다. 집계표가 커질 때 한 번에 큰 덩어리를 할당하거나 다른 단계가 메모리를 쓰면 디스크로 넘기기 전에 한도를 넘습니다. 기준을 한도보다 훨씬 낮게(예: 50 MB) 잡아야 합니다.

</details>

---

[← 02 MergeTree part·granule·정렬 키](02-mergetree-parts-index.md) · [학습 순서](../learning-path.md) · [다음: 04 INSERT·merge·mutation →](04-insert-merge-mutation.md)
