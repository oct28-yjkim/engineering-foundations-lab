# 03. 실행 모델 — 튜플 하나씩, 전부 한 번에, 벡터 단위로

[학습 순서](../learning-path.md) · [← 02 인코딩·압축](02-encoding-compression.md) · [다음: 04 벡터화·SIMD →](04-vectorization-simd.md)

[용어 사전](../glossary.md#03-실행-모델) · 원 강의 [#04 Query Execution I](https://www.youtube.com/watch?v=tsbbwiWw9VE) (84분), [#05 Query Execution II](https://www.youtube.com/watch?v=et54i_Rplik) (85분) · 필수 논문 [MonetDB/X100 (CIDR 2005)](https://15721.courses.cs.cmu.edu/spring2024/papers/04-execution1/boncz-cidr2005.pdf), [Velox (VLDB 2022)](https://15721.courses.cs.cmu.edu/spring2024/papers/05-execution2/p3372-pedreira.pdf)

조건에 맞는 행을 하나 찾을 때마다 함수를 부르면 호출 횟수가 늘어납니다. 모두 찾고 나서 넘기면 중간 결과를 담을 메모리가 많이 필요합니다. **벡터화**는 여러 행을 적당한 크기로 묶어 다음 단계에 넘깁니다.

이 강의를 마치면:

- iterator·materialization·vectorized 모델의 호출 횟수와 중간 결과 크기를 직접 재서 비교합니다.
- 쿼리 계획을 **파이프라인**과 **파이프라인 브레이커**로 나눕니다.
- pull(위에서 당김)과 push(아래에서 밀어 올림)의 차이, selection vector, late materialization을 설명합니다.
- 병렬 실행의 exchange 연산자(gather·distribute·repartition)를 ClickHouse 파이프라인에서 찾습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Iterator (Volcano) 모델 | 물건을 한 개씩 손으로 건넴 | 한 단계에서 `next()`를 호출할 때마다 앞 단계가 행 하나씩 넘겨주는 방식 |
| Materialization 모델 | 트럭 한 대에 전부 실어 보냄 | 연산자가 결과 전체를 만들어 한 번에 넘김 |
| Vectorized 모델 | 상자(수천 개 묶음) 단위로 건넴 | `next()`가 벡터(DuckDB 2,048행, ClickHouse 블록 최대 65,409행)를 돌려줌 |
| 파이프라인 | 끊기지 않는 컨베이어 벨트 | 한 배치를 위 연산자까지 쭉 올려 보낼 수 있는 구간 |
| 파이프라인 브레이커 | 전부 모여야 출발하는 버스 | 해시 조인 build, 정렬, 집계처럼 입력을 다 봐야 하는 지점 |
| Pull / Push | 위에서 "다음!" 하고 부름 / 아래서 다 되면 위로 밀어 올림 | 제어 흐름의 방향 |
| Selection vector | 합격자 번호 목록 | 필터를 통과한 위치만 적고, 값은 복사하지 않음 |
| Late materialization | 최종 합격자만 서류 전체 열람 | 필요한 열만 먼저 읽고, 나머지 열은 살아남은 행만 나중에 가져옴 |
| Exchange 연산자 | 물류 허브 | 병렬 인스턴스 사이에서 데이터를 모으거나(gather) 나누거나(distribute) 다시 섞음(repartition) |

## 2. 구조: 계획을 파이프라인으로 나누기

**그림 3-1. 논리 구조: 계획을 파이프라인으로 나누기**

```mermaid
flowchart BT
    SA["Scan A"] --> FA["Filter"] --> B["Hash Join<br/>build ⛔"]
    SB["Scan B"] --> FB["Filter"] --> P["Hash Join<br/>probe"]
    B -.해시 테이블.-> P
    P --> AG["Aggregate ⛔"] --> OUT["결과"]
    classDef p1 fill:#e3f2fd,stroke:#1565c0
    classDef p2 fill:#fff3e0,stroke:#ef6c00
    class SA,FA,B p1
    class SB,FB,P p2
```

**그림 3-2. 물리 구조: 벡터가 CPU 캐시에 머무는 동안의 처리**

```mermaid
flowchart TB
    DRAM[("메모리 (DRAM)<br/>열 데이터 전체")] -- "벡터 1개씩 (1~2천 행)" --> L2
    subgraph CPU["CPU 코어 하나"]
        L2[("L1·L2 캐시<br/>현재 벡터")]
        OP1["scan"]
        OP2["filter"]
        OP3["probe"]
        L2 --> OP1 --> OP2 --> OP3
    end
    OP3 -- "파이프라인 끝(브레이커)에서만<br/>메모리에 기록" --> SINK[("해시 테이블 · 집계 상태")]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class OP1,OP2,OP3 proc
    class DRAM,L2,SINK store
```

- 파이프라인 1(파랑): Scan A → Filter → build. build가 끝나야 다음으로 갑니다.
- 파이프라인 2(주황): Scan B → Filter → probe → 부분 집계. probe를 build 전에 시작하면 짝을 못 찾는 행이 생깁니다(거짓 음성).
- ⛔ 표시가 브레이커입니다. 브레이커 사이에서는 배치를 최대한 위까지 올려 보내야 캐시·레지스터에 있는 데이터를 재사용합니다.

| 모델 | 연산자 호출 | 중간 결과 | 대표 |
| --- | --- | --- | --- |
| Iterator | 행마다(수백만 번) | 1행 | PostgreSQL, MySQL 등 전통 DB |
| Materialization | 연산자당 1번 | 테이블 전체 | MonetDB(원조), OLTP의 작은 쿼리 |
| Vectorized | 벡터마다(수천 번) | 벡터 1개 | Vectorwise, DuckDB, ClickHouse, Velox, Photon, Snowflake |

## 3. 동작 흐름: pull vs push

**그림 3-3. 동작 흐름: pull vs push**

```mermaid
sequenceDiagram
    autonumber
    participant A as Aggregate
    participant F as Filter
    participant S as Scan
    Note over A,S: Pull (Volcano·DuckDB 초기)
    A->>F: next()
    F->>S: next()
    S-->>F: 벡터
    F-->>A: 필터된 벡터
    Note over A,S: Push (HyPer·DuckDB 현재·Snowflake)
    S->>F: push(벡터)
    F->>A: push(selection vector + 벡터)
    A->>A: 부분 집계
```

| 방식 | 장점 | 단점 |
| --- | --- | --- |
| Pull | 구현 직관적, `LIMIT`이면 위에서 그만 부르면 끝 | 호출 스택이 곧 실행 상태라 I/O 대기 중 멈추고 다른 일 하기 어려움 |
| Push | 파이프라인을 for 루프 하나로, 스케줄러가 태스크 단위로 관리 | `LIMIT` 제어, sort-merge join(두 입력을 동시에 당겨야 함)이 까다로움 |

DuckDB가 pull에서 push로 바꾼 이유도 이것입니다([13강](13-duckdb-yellowbrick-redshift.md)).

## 4. 기능 한눈에: 실행 엔진의 기법

| 기법 | 핵심 | 강의 포인트 |
| --- | --- | --- |
| Precompiled primitive | `sel_lt_int32_col_val(vec, c)` 같은 작은 함수를 타입별로 미리 컴파일 | Vectorwise 방식. JIT보다 유지보수가 쉬워 대부분 이 길을 택함 |
| Branchless 선택 | 항상 복사하고 `pos += (조건)` | 선택도 50% 근처에서 분기 예측이 가장 많이 틀림([04강](04-vectorization-simd.md)) |
| Selection vector vs 비트맵 | 통과 위치 목록 / 통과 여부 비트 | 다음 연산자가 받아서 처리, 값 복사 없음. 비트맵은 popcount로 0개면 건너뜀 |
| Exchange | gather(N→1), distribute(1→N), repartition(N→M) | 병렬 인스턴스 사이의 파이프라인 브레이커 |
| German-style 문자열 | 16바이트 = 길이 4 + 앞 4글자 + (12바이트 이하면 본문, 아니면 포인터) | Umbra 고안. DuckDB·Velox·Polars가 사용, 앞 4글자로 빠른 비교 |
| 표현식 최적화 | 상수 접기, 공통 부분식 제거, NULL 없으면 NULL 검사 생략, ASCII면 UTF-8 처리 생략 | Velox 실측: 문자열 함수가 ASCII 경로에서 10배 안팎 빠름 |
| Velox | 실행 엔진만 있는 라이브러리(파서·옵티마이저·카탈로그 없음) | Meta가 Presto·Spark·스트리밍에서 제각각이던 함수 의미를 통일하려고 만듦 |
| Arrow | 메모리 안 공통 열 형식 | 같은 프로세스면 포인터만 넘김(DuckDB↔pandas), 네트워크 전송도 직렬화 없음 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　함수 호출 단위 → 처리한 행 수와 호출 횟수

1. **Skydive에 요청** “이 실습에서 ‘함수 호출 단위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 3-1. 세 가지 처리 모델을 직접 돌리기 (축소판)’입니다.
3. **결과 확인** **처리한 행 수와 호출 횟수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 해시 조인의 probe 파이프라인을 build가 끝나기 전에 시작하면 안 되는 이유는?

실행기 계획 · 실행 후 직접 확인 6 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/olap-internals/labs/env.sh
```

### LAB 3-1. 세 가지 처리 모델을 직접 돌리기 (축소판)

```bash
olap models
```

예상 출력(30만 행):

| 모델 | 시간 | 연산자 호출 | 중간 결과 최대 |
| --- | --- | --- | --- |
| iterator | 약 0.10초 | 600,002 | 1행 |
| materialize | 약 0.05초 | 2 | 300,000행 |
| vectorized | 약 0.015초 | 294 | 2,048행 |

vectorized는 호출 수가 iterator의 2,000분의 1이면서 중간 결과는 materialize의 150분의 1입니다. 두 모델의 단점을 동시에 피합니다.

### LAB 3-2. 진짜 엔진에서 벡터 크기를 바꾸면 (ClickHouse)

`max_block_size`는 ClickHouse 연산자가 주고받는 블록의 최대 행 수입니다. 1로 두면 사실상 튜플 하나씩입니다.

```bash
for b in 1 16 256 4096 65536; do
  echo -n "block $b: "
  cht "SELECT sum(number * 3) FROM numbers(2000000) WHERE number % 7 = 1" \
      max_block_size=$b max_threads=1 | sed -n 2p
done
```

| 블록 크기 | 시간(ms) |
| --- | --- |
| 1 | 약 7,300 |
| 16 | 약 615 |
| 256 | 약 49 |
| 4,096 | 약 7 |
| 65,536 | 약 4 |

같은 쿼리가 **1,800배** 차이 납니다. 블록이 커질수록 "다음 블록 주세요"에 드는 고정 비용(함수 호출, 가상 함수 조회, 상태 검사)이 행 수로 나눠져 사라집니다. 4,096 이후로는 거의 평평합니다. 블록이 CPU 캐시보다 커지면 오히려 손해라서, 엔진들은 1천~6만 행 사이를 씁니다.

### LAB 3-3. 파이프라인과 브레이커 찾기

```bash
chq "EXPLAIN PIPELINE
SELECT s.region, round(sum(f.price * f.qty)) AS revenue
FROM sales f JOIN stores s USING (store_id) WHERE f.status = 'paid'
GROUP BY s.region ORDER BY revenue DESC" | grep -E '^\s*\(' 
```

`(ReadFromMergeTree)`·`(Expression)`·`(Join)`·`(Aggregating)`·`(Sorting)` 단계가 아래에서 위로 나옵니다. stores 쪽 `(ReadFromMergeTree)` → `(BuildRuntimeFilter)`가 build 파이프라인이고, `FillingRightJoinSide`가 끝나야 sales 쪽 probe가 진행됩니다. `Resize 1 → 4`, `MergingSortedTransform 4 → 1`이 exchange 역할(분배·모으기)입니다.

### LAB 3-4. late materialization: Top N

```bash
dq "EXPLAIN ANALYZE SELECT * FROM sales ORDER BY price DESC LIMIT 5" | grep -E 'Total Time|Top N|Dynamic Filter'
dq "EXPLAIN ANALYZE SELECT * FROM sales ORDER BY price DESC" | grep -E 'Total Time'
```

| 쿼리 | 시간(예) | 무엇이 다른가 |
| --- | --- | --- |
| `LIMIT 5` | 0.011초 | `Top N` + 스캔의 `Dynamic Filter (price)`: price 열만 보며 지금까지 5등보다 작은 값은 버리고, 끝까지 살아남은 5행만 나머지 열을 가져옴 |
| 전체 정렬 | 0.37초 | 500만 행의 8개 열을 모두 정렬 |

### LAB 3-5. 표현식 최적화: 상수 접기와 통계로 지우기

```bash
dq "EXPLAIN SELECT count(*) FROM sales WHERE price > 2 * 400 AND upper('paid') = upper(status)" \
  | grep -A2 'Filters'
dq "EXPLAIN SELECT count(*) FROM sales WHERE price > 2 * 500" | grep -E 'Empty Result|Filters'
```

첫 쿼리는 `price > 800.0`, `upper(status) = 'PAID'`로 바뀌어 있습니다. 상수 부분을 계획 때 한 번만 계산해 둔 것입니다(행마다 `upper('paid')`를 부르지 않음). 두 번째는 `Empty Result`가 나옵니다. price의 최댓값이 999.99라는 통계를 보고 "1000보다 큰 값은 없다"고 판단해 스캔 자체를 없앴습니다.

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| 벡터가 너무 크면 | L2/L3 캐시를 넘어 메모리 왕복 증가 | 엔진 기본값 유지(1천~6만 행) |
| 파이프라인 브레이커는 메모리를 씀 | 큰 build·정렬·집계는 메모리 부족 | spill(디스크로 넘김), build 쪽을 작은 테이블로 |
| Push 모델과 `LIMIT` | 위에서 그만하라고 알려야 함 | 엔진이 별도 신호로 처리(Top N, 조기 종료) |
| 적응형 실행은 처음부터 설계해야 | 나중에 끼워 넣기 어려움(강의 강조) | 계획 쪽 적응성은 초기 설계, 표현식 쪽은 나중에도 가능 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| CPU는 바쁜데 처리량이 낮음 | 블록·벡터 크기를 줄이는 설정을 건드렸는지(`max_block_size`) |
| `LIMIT`이 있는데 느림 | 계획에 `Top N`이 있는지, 정렬 키에 함수를 씌워 최적화가 막혔는지 |
| 조인 쿼리 메모리 급증 | 어느 쪽이 build인지(작은 쪽이어야 함, [07강](07-hash-joins.md)) |

## 확인 문제

1. iterator 모델이 OLAP에서 느린 이유를 "함수 호출"과 "분기"로 설명하세요.
2. 해시 조인의 probe 파이프라인을 build가 끝나기 전에 시작하면 안 되는 이유는?
3. selection vector를 쓰면 무엇을 복사하지 않아도 되나요?
4. LAB 3-2에서 블록 크기 4,096과 65,536의 차이가 작은 이유는?

<details><summary>답</summary>

1. 행마다 `next()` 호출(대개 가상 함수)과 연산자 상태 검사가 일어나 실제 계산보다 오버헤드가 크고, 간접 호출이 CPU의 분기 예측과 명령 파이프라인을 자주 깨뜨립니다.
2. 해시 테이블에 아직 들어가지 않은 build 행과 짝이 맞는 probe 행이 "짝 없음"으로 처리되어 결과가 빠집니다.
3. 필터를 통과한 행의 열 값들입니다. 위치(인덱스)만 적어 넘기고, 다음 연산자는 원래 벡터에서 그 위치만 읽습니다.
4. 블록당 고정 비용이 이미 4,096행으로 충분히 나눠져서 남은 시간은 실제 계산(곱셈·나머지·합)이 차지하기 때문입니다. 더 키워도 줄일 오버헤드가 거의 없습니다.

</details>
