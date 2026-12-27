# 02. 실행 엔진 딥다이브 — vector·파이프라인·병렬 처리와 실행 계획 읽기

[← 01 저장 구조](01-storage.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [다음: 03 트랜잭션·동시성 →](03-transactions.md)

[용어 사전](../glossary.md) · [공식 문서: Execution Format](https://duckdb.org/docs/2.0/internals/vector) · [Profiling](https://duckdb.org/docs/2.0/dev/profiling)

시간이 오래 걸린 쿼리에서 읽기와 집계 중 어느 쪽이 느렸을까요? DuckDB는 최대 2,048행씩 묶어 처리합니다. **`EXPLAIN ANALYZE`**로 각 단계를 통과한 행 수와 소요 시간을 확인합니다.

이 강의를 마치면:

- 실행 계획 트리를 아래에서 위로 읽고, 각 상자가 하는 일을 설명합니다.
- 해시 조인에서 어느 쪽이 해시 테이블(build)이 되는지, 필터가 어디까지 내려가는지 확인합니다.
- 스레드 수를 바꿔 같은 쿼리의 시간을 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Vector | 택배 한 상자에 2,048개 담기 | 한 열의 값을 한 번에 최대 2,048개씩 모아 다음 처리 단계로 넘기는 단위 |
| 연산자(Operator) | 공장 작업대 | Scan, Filter, Projection, Hash Join, Hash Group By 등 |
| 파이프라인(Pipeline) | 컨베이어 벨트 한 줄 | 중간에 멈추지 않고 이어서 처리되는 연산자 묶음 |
| Sink (파이프라인 끝) | 벨트 끝의 큰 통 | 결과를 다 모아야 다음으로 갈 수 있는 지점. 해시 테이블 만들기, 정렬, 집계 |
| Build / Probe | 명단 만들기 / 명단 대조 | 해시 조인에서 작은 쪽으로 해시 테이블을 만들고(build) 큰 쪽을 흘려보내며 찾음(probe) |
| Morsel 병렬 | 일감을 잘게 나눠 놀고 있는 사람이 가져감 | 스레드마다 row group을 하나씩 가져가 처리 |
| Filter pushdown | 창고에서부터 골라 오기 | WHERE 조건을 스캔 단계로 내려서 처음부터 덜 읽음 |

## 2. 구조

**그림 2-1. 논리 구조: 조인·집계 쿼리의 파이프라인과 sink**

```mermaid
flowchart BT
    subgraph P1["파이프라인 1: 해시 테이블 만들기"]
        S2["Scan customers<br/>(grade = 'gold' 필터)"] --> HB["Hash Join BUILD<br/>(sink)"]
    end
    subgraph P2["파이프라인 2: 대조하고 집계"]
        S1["Scan orders<br/>(customer_id, amount)"] --> HP["Hash Join PROBE"]
        HP --> PR["Projection"]
        PR --> AG["Hash Group By<br/>(sink)"]
    end
    subgraph P3["파이프라인 3: 결과"]
        AG2["집계 결과 읽기"] --> R["결과"]
    end
    HB -. "먼저 끝나야 함" .-> HP
    AG -. "다 모은 뒤" .-> AG2
```

**그림 2-2. 물리 구조: 스레드가 row group을 나눠 처리하는 모습**

```mermaid
flowchart TB
    TAB[("orders row group들<br/>12만 2880행씩")] -- "row group 단위로 나눠 줌" --> T1
    TAB --> T2
    TAB --> TN
    subgraph PROC["DuckDB 프로세스 · threads = 코어 수"]
        T1["스레드 1"]
        T2["스레드 2"]
        TN["스레드 N"]
        HT[("공유 해시 테이블<br/>build 결과")]
        AG[("스레드별 부분 집계<br/>마지막에 합침")]
    end
    T1 --> HT
    T2 --> HT
    T1 --> AG
    T2 --> AG
    TN --> AG
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class T1,T2,TN proc
    class TAB,HT,AG store
```

- **sink가 있는 연산자에서 파이프라인이 끊깁니다.** 해시 테이블은 build 쪽을 다 읽어야 완성되고, 집계는 입력을 다 받아야 결과가 나옵니다.
- 파이프라인 하나 안에서는 각 스레드가 row group 하나를 맡아 Scan → Probe → Projection → 부분 집계까지 **혼자 끝까지** 처리합니다. 마지막에 스레드별 부분 결과를 합칩니다.

## 3. 동작 흐름: 조인 + 집계 한 번

**그림 2-3. 동작 흐름: 조인 + 집계 한 번**

```mermaid
sequenceDiagram
    autonumber
    participant T1 as 스레드 1
    participant T2 as 스레드 2
    participant HT as 해시 테이블 (customers)
    participant AG as 집계 상태
    T1->>HT: customers row group 0 스캔 → 삽입
    Note over HT: build 완료 (파이프라인 1 끝)
    par 파이프라인 2
        T1->>T1: orders row group 0, 2, 4 …
        T1->>HT: 2,048행씩 customer_id 대조
        T1->>AG: 스레드 1 부분 합계
    and
        T2->>T2: orders row group 1, 3, 5 …
        T2->>HT: 2,048행씩 대조
        T2->>AG: 스레드 2 부분 합계
    end
    AG->>AG: 부분 합계 합치기 (파이프라인 3)
```

**한 번에 2,048행씩 처리하는 이유:** 함수 호출·분기 같은 고정 비용을 2,048행에 나눠 내고, 같은 타입 값이 붙어 있어 CPU 캐시와 SIMD 명령을 잘 씁니다. 행 하나씩 처리하는 전통적 방식(Volcano)보다 분석 쿼리에서 훨씬 빠른 핵심 이유입니다.

### 옵티마이저는 어떤 근거로 알고리즘을 고를까요?

먼저 **답을 바꾸지 않는 변환**을 합니다. 예를 들어 내부 조인 뒤에 적용할 `p.grade = 'gold'`를 고객 스캔으로 내리면 조인에 넘길 고객이 줄어듭니다. 다음으로 열 통계와 필터를 바탕으로 중간 결과의 행 수를 추정해 조인 순서와 양쪽의 역할을 정합니다. 마지막에는 비교식, 키 타입과 범위, 정렬·개수 제한 등 실제로 쓸 수 있는 연산자의 조건을 따집니다.

| 질문 | 알고리즘이 하는 일 | 이 실습에서 찾을 단서 |
| --- | --- | --- |
| 전체 합계 하나인가요? | 그룹 키 없이 합계 상태를 갱신합니다. | `Ungrouped Aggregate`, 결과 한 행 |
| 도시 이름으로 묶나요? | 키의 해시로 후보 칸을 찾고 실제 키를 비교합니다. 같은 키면 누적합을 더하고 다른 키면 별도 칸을 찾습니다. | [도시별 집계](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#group)의 `Hash Group By`, 서울 410 |
| 작은 연속 정수로 묶나요? | 최솟값과 최댓값을 알고 가능한 키 범위가 작으면 키를 배열 위치로 직접 바꿔 그룹 상태를 찾을 수 있습니다. | 고객 1~3의 `Perfect Hash Group By`, 합계 320·230·130 |
| 같은 고객 번호로 연결하나요? | 한쪽의 키와 필요한 값을 해시 테이블에 넣고(build), 반대쪽 키로 후보를 찾아 실제 동등 조건을 검사합니다(probe). | [등급별 조인](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#join)의 `Hash Join`, gold 네 건 450 |
| 상위 두 건만 원하나요? | `ORDER BY`에 작은 `LIMIT`이 붙으면 상위 후보를 유지하며 나머지를 버릴 수 있습니다. | [정렬 비교](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#sort)의 `Order By`와 `Top N`, 3번 200과 5번 150 |

**그룹 수가 같아도 계획은 달라집니다.** 이 예제의 두 집계는 모두 세 행이고 총액도 680입니다. 완전 해시 집계에 필요한 공간은 가능한 키 범위에 따라 커집니다. 1, 2, 3을 1, 2, 10억으로 바꾸면 세 값만 있어도 직접 주소를 부여하는 방식은 낭비가 큽니다. 여러 키라면 조합도 고려합니다. `perfect_ht_threshold`는 판단에 쓰이는 비트 수 한도입니다. 로컬 2.0.1의 `current_setting('perfect_ht_threshold')` 값은 12였습니다.

**동등 조건이 사라지면** 동일한 키를 찾는 방식으로 범위 전체를 처리하기 어렵습니다. 한쪽이 아주 작으면 중첩 루프로 후보 쌍을 비교할 수 있습니다. 부등식이 있으면 정렬을 이용하는 구간별 병합 조인(Piecewise Merge Join), 두 부등식으로 구간 겹침을 찾을 때는 두 정렬 순서를 활용하는 IEJoin도 후보입니다. SQL 모양만 보고 연산자를 단정하지 마세요.

**계획 읽는 순서**는 아래 스캔에서 위 결과까지입니다. `EXPLAIN`에서 예상 행 수를 적고 같은 조회에 `EXPLAIN ANALYZE`를 붙여 실제 통과 행 수와 비교합니다. 처음 크게 어긋난 단계의 필터와 키 분포를 확인하세요. 뒤쪽 조인과 집계의 비용 추정에도 그 차이가 이어집니다. `ANALYZE`가 붙은 문장은 실제로 실행되므로 변경 쿼리에 쓸 때는 주의하세요.

[옵티마이저 규칙](https://duckdb.org/2024/11/14/optimizers) · [조인 계획](https://duckdb.org/docs/current/guides/performance/join_operations) · [병렬 해시 집계](https://duckdb.org/2022/03/07/aggregate-hashtable)

## 4. 기능 한눈에

| 기능 | 명령 |
| --- | --- |
| 실행 계획 (예상) | `EXPLAIN SELECT ...;` |
| 실행 계획 + 실제 행 수·시간 | `EXPLAIN ANALYZE SELECT ...;` |
| 스레드 수 확인·변경 | `SELECT current_setting('threads');`, `SET threads = 4;` |
| 프로파일을 JSON 파일로 | `SET enable_profiling = 'json'; SET profiling_output = 'p.json';` |
| 실행 시간 표시 (CLI) | `.timer on` |

### 실행 계획 상자 읽는 법

| 상자 | 뜻 | 볼 것 |
| --- | --- | --- |
| `Table Scan` / `Seq Scan` | 테이블 읽기 | `Projections`(읽는 열), `Filters`, `Row Groups Scanned` |
| `Hash Join` | 해시 조인. **오른쪽 자식이 build** | `Conditions`, 양쪽 행 수 |
| `Hash Group By` | GROUP BY 집계 | 그룹 수, 시간 |
| `Projection` | 열 고르기·계산 | `__internal_compress_string…`은 문자열을 정수로 바꿔 빠르게 묶는 최적화 |
| `Top N` | `ORDER BY ... LIMIT n` | 전체 정렬 대신 상위 n개만 유지 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 조회의 추정치와 실측치 → 각 연산을 통과한 행 수

1. **Skydive에 요청** “이 실습에서 ‘같은 조회의 추정치와 실측치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** Bash에서 실습 파일을 준비한 뒤 DuckDB 입력창에서 쿼리를 하나씩 실행하세요. 입력 조건과 결과를 한 쌍씩 기록하세요. 첫 실습은 ‘LAB 2-1. 실행 계획을 아래에서 위로 읽기’입니다.
3. **결과 확인** **각 연산을 통과한 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** EXPLAIN의 ~334 rows와 EXPLAIN ANALYZE의 334 rows는 무엇이 다른가요?

실행기 계획 · 실행 후 직접 확인 8 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

<!-- lab: skip reason="대화형 CLI" -->
```bash
cd "$DUCKDB_LAB" && duckdb shop.duckdb
```

### LAB 2-1. 실행 계획을 아래에서 위로 읽기

```sql
EXPLAIN
SELECT c.grade, sum(o.amount) AS revenue
FROM orders o JOIN customers c USING (customer_id)
WHERE c.grade = 'gold'
GROUP BY c.grade;
```

확인할 것:

1. 맨 아래 두 `Seq Scan` 중 **오른쪽이 customers**입니다. 행이 적은 쪽이 build가 됩니다.
2. `grade = 'gold'` 조건이 customers 스캔 상자의 `Filters`에 들어가 있습니다. 조인하기 전에 걸러집니다(filter pushdown).
3. orders 스캔의 `Projections`에는 `customer_id, amount`만 있습니다. 쓰지 않는 열은 읽지 않습니다.

### LAB 2-2. 실제 행 수와 시간 (EXPLAIN ANALYZE)

```sql
EXPLAIN ANALYZE
SELECT o.city, c.grade, sum(o.amount)
FROM orders o JOIN customers c ON o.customer_id = c.customer_id
GROUP BY ALL;
```

- 각 상자 오른쪽 아래에 **실제 행 수와 시간**이 나옵니다. `EXPLAIN`의 `~267,413 rows` 같은 물결표 값은 추정치입니다.
- orders 스캔에 `Dynamic Filters: customer_id IN PRF(...)`가 보입니다. build 쪽 해시 테이블을 만든 뒤 그 키 범위로 probe 쪽 스캔을 미리 거르는 **실행 중 필터**입니다. build 쪽을 `grade = 'gold'`로 줄이면 이 필터가 orders에서 걸러 내는 행이 많아집니다.

### LAB 2-3. 스레드 수와 속도

```text
.timer on
```

```sql
SET threads = 1;
SELECT count(DISTINCT (order_id * 7 + r) % 5000000) FROM orders, range(10) t(r);

SET threads = 4;
SELECT count(DISTINCT (order_id * 7 + r) % 5000000) FROM orders, range(10) t(r);
```

`Run Time`의 `real`(걸린 시간)과 `user`(모든 코어가 쓴 CPU 시간 합)를 비교합니다.

| 설정 | 예상 (4코어 기준) |
| --- | --- |
| threads = 1 | real ≈ user (예: 0.46초) |
| threads = 4 | real이 약 1/3~1/4로 줄고 user는 비슷 (예: real 0.11초, user 0.39초) |

같은 일을 나눠 했을 뿐이라 총 CPU 시간은 그대로이고 기다리는 시간만 줄었습니다. 기본값은 CPU 코어 수입니다.

```sql
RESET threads;
SELECT current_setting('threads');
```

### LAB 2-4. 정렬 vs Top N

```sql
EXPLAIN ANALYZE SELECT * FROM orders ORDER BY amount DESC LIMIT 10;
EXPLAIN ANALYZE SELECT * FROM orders ORDER BY amount DESC;
```

첫 번째 계획에는 `Top N` 상자가 있습니다. `amount` 열만 먼저 훑어 상위 10개 행 번호(rowid)를 고른 뒤, 그 10행의 나머지 열만 가져옵니다(late materialization). 스캔 상자의 `Dynamic Filter (amount)`는 "지금까지 10등보다 작은 값은 버린다"는 실행 중 필터입니다. 두 번째는 `Order By`로 100만 행의 모든 열을 정렬합니다. 대시보드처럼 "상위 몇 개"만 보는 쿼리에는 꼭 `LIMIT`을 붙입니다.

### LAB 2-5. 프로파일을 파일로 남기기

```sql
SET enable_profiling = 'json';
SET profiling_output = 'profile.json';
SELECT city, sum(amount) FROM orders GROUP BY city;
RESET enable_profiling;
```

```bash
python3 -m json.tool "$DUCKDB_LAB/profile.json" | head -40
```

JSON에 연산자 트리(`operator`), 연산자별 `timing`과 행 수, 옵티마이저 단계별 시간(`optimizer`)이 들어 있습니다. 느린 쿼리를 보고서로 남기거나 바뀌기 전후를 비교할 때 씁니다.

### LAB 2-6. 옵티마이저를 끄면

```sql
SET disabled_optimizers = 'filter_pushdown';
EXPLAIN
SELECT c.grade, sum(o.amount) FROM orders o JOIN customers c USING (customer_id)
WHERE c.grade = 'gold' GROUP BY c.grade;
RESET disabled_optimizers;
```

`grade = 'gold'`가 스캔 상자의 `Filters`에서 빠지고, 스캔 위의 별도 `Filter` 상자가 됩니다. 스캔이 1,000행을 모두 꺼낸 뒤에야 거르는 셈입니다. 추정 행 수도 `~267,413`에서 `~800,640`으로 크게 틀어집니다. 옵티마이저가 평소 무엇을 해 주는지 거꾸로 확인하는 실험입니다(학습용으로만 사용).

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 작은 쿼리는 병렬 이득이 없음 | row group이 1~2개면 스레드가 놀아서 속도 차이 없음 | 병렬 효과는 수백만 행 이상에서 측정 |
| 행 수 추정이 틀릴 수 있음 | 조인 순서가 나빠질 수 있음 (복잡한 조건, 상관된 열) | `EXPLAIN ANALYZE`로 추정(~)과 실제를 비교 |
| `threads`를 코어보다 크게 | 이득 없이 문맥 전환만 늘어남 | 기본값(코어 수) 유지, 메모리 부족 시 줄이기(05강) |
| 원격 파일(S3)은 I/O 대기가 큼 | CPU는 놀고 기다리는 시간이 큼 | 2.0의 비동기 I/O가 자동 적용, 그래도 느리면 파일 크기·row group 크기 조정 |
| 정렬·집계·조인 build는 메모리를 씀 | 데이터가 크면 디스크로 넘김(spill) | 05강 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 쿼리가 예상보다 느림 | `EXPLAIN ANALYZE`에서 시간이 가장 큰 상자, 그 상자의 실제 행 수 |
| 조인 결과 행 수가 폭증 | 조인 키 중복(1:N이 N:M이 됨), `Hash Join` 상자의 출력 행 수 |
| CPU를 다 안 씀 | `threads` 설정, 테이블이 row group 몇 개인지(작은 테이블), 원격 I/O 대기 |
| 같은 쿼리인데 매번 시간이 다름 | 첫 실행(파일을 처음 읽음) vs 반복 실행(메모리 캐시) 구분해서 측정 |

## 8. 소스로 더 보기 (선택)

- 실행 모델 설명 영상·슬라이드: [Push-Based Execution in DuckDB (CMU DB 강연)](https://www.youtube.com/watch?v=MA0OsvYFGrc)
- 소스: `src/parallel/pipeline.cpp`, `src/execution/operator/join/physical_hash_join.cpp` ([GitHub](https://github.com/duckdb/duckdb/tree/main/src/execution))

## 확인 문제

1. `EXPLAIN`의 `~334 rows`와 `EXPLAIN ANALYZE`의 `334 rows`는 무엇이 다른가요?
2. 해시 조인에서 고객 1,000명과 주문 100만 건 중 어느 쪽으로 해시 테이블을 만드는 게 좋을까요?
3. threads를 4로 했더니 real은 줄었는데 user는 그대로입니다. 왜일까요?

<details><summary>답 보기</summary>

1. 물결표(~)는 통계로 계산한 추정치, `EXPLAIN ANALYZE`의 숫자는 실제로 흘러간 행 수입니다.
2. 고객(작은 쪽)입니다. 여기서는 고객 쪽으로 해시 테이블을 만들면 저장할 키와 값이 적습니다. 메모리가 부족하면 파티션을 임시 저장소로 내릴 수 있으며 그만큼 입출력 비용이 듭니다.
3. 해야 할 계산의 총량은 같고 4개 코어가 나눠 했기 때문입니다. user는 모든 코어의 CPU 시간 합, real은 실제로 기다린 시간입니다.

</details>

---

[← 01 저장 구조](01-storage.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [다음: 03 트랜잭션·동시성 →](03-transactions.md)
