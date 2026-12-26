# 10. 쿼리 옵티마이저 — 같은 답을 내는 계획 중 가장 싼 것 고르기

[학습 순서](../learning-path.md) · [← 09 UDF와 네트워크](09-udf-networking.md) · [다음: 11 비용 모델 →](11-cost-models.md)

[용어 사전](../glossary.md#10-옵티마이저) · 원 강의 [#13 Optimizer Implementation 1](https://www.youtube.com/watch?v=DwX0X8CyBSg), [#14 Optimizer 2](https://www.youtube.com/watch?v=B9gJa5ZLg8s), [#15 Adaptive Query Optimization](https://www.youtube.com/watch?v=anVC4AJeXqw) · 필수 논문 [An Overview of Query Optimization (Chaudhuri, PODS 1998)](https://15721.courses.cs.cmu.edu/spring2024/papers/13-optimizer1/chaudhuri-pods1998.pdf), [Unnesting Arbitrary Queries (BTW 2015)](https://15721.courses.cs.cmu.edu/spring2024/papers/14-optimizer2/neumann-btw2015.pdf), [Plan Stitch (SIGMOD 2019)](https://15721.courses.cs.cmu.edu/spring2024/papers/15-optimizer3/p1123-ding.pdf)

여러 표를 연결할 때 어느 표부터 읽어야 중간 결과가 작아질까요? **옵티마이저**는 조건을 먼저 적용해 후보를 줄이고, 여러 조인 순서의 비용을 비교합니다. 실행 도중 예상이 빗나갔을 때 계획을 바꾸는 방법도 살펴봅니다.

이 강의를 마치면:

- 휴리스틱 변환(predicate pushdown 등)과 비용 기반 탐색의 차이, stratified와 unified 구조를 설명합니다.
- System R(bottom-up DP, left-deep)과 Cascades(top-down, memo, 규칙)를 그림으로 비교합니다.
- 상관 서브쿼리가 어떻게 일반 조인으로 풀리는지(unnesting), 조인 순서 최적화를 끄면 몇 배 느려지는지 직접 측정합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 논리 계획 | 요리 순서 개요 | 무엇을 할지(조인, 필터, 집계)만 정한 트리 |
| 물리 계획 | 어떤 도구로 할지까지 | 표를 순서대로 읽을지 인덱스를 쓸지, 두 표를 어떤 방법으로 연결할지 정한 계획 |
| 휴리스틱(규칙) | 항상 옳은 요령 | "필터는 최대한 아래로" 같은 무조건 적용하는 변환 |
| 비용 기반 탐색 | 견적을 여러 개 받아 비교 | 후보 계획마다 비용을 추정해 최솟값 선택 |
| 동적 계획법(DP) | 작은 조합의 최선을 기록해 큰 조합에 재사용 | {A,B}의 최선 순서를 저장했다가 {A,B,C} 계산에 씀 |
| Left-deep 트리 | 한 줄로 이어 붙이기 | 조인 오른쪽 입력이 항상 기본 테이블. 파이프라인에 유리 |
| Bushy 트리 | 가지 여러 개 | (A⋈B)⋈(C⋈D)처럼 양쪽 다 조인 결과일 수 있음 |
| Memo | 메모장 | Cascades에서 논리적으로 같은 식들의 묶음(group)과 각 group의 최저 비용 |
| Interesting order | 쓸모 있는 정렬 | 지금 비싸도 나중 조인·ORDER BY에 쓸 수 있는 정렬을 유지하는 계획을 버리지 않음 |
| Unnesting | 중첩을 펴기 | 상관 서브쿼리를 조인으로 바꿔 행마다 다시 실행하지 않게 함 |
| Adaptive | 가면서 길 바꾸기 | 실행 중 실제 행 수를 보고 계획을 바꾸거나 다음 실행에 반영 |

## 2. 구조: 옵티마이저의 단계

**그림 10-1. 논리 구조: 옵티마이저의 단계**

```mermaid
flowchart LR
    SQL["SQL"] --> P["파싱·바인딩<br/>(이름 → 카탈로그 객체)"]
    P --> RW["재작성(휴리스틱)<br/>pushdown, 서브쿼리 평탄화,<br/>상수 접기, 빈 결과 제거"]
    RW --> CB["비용 기반 탐색<br/>조인 순서, build 쪽,<br/>알고리즘 선택"]
    CB --> PP["물리 계획"]
    ST["통계<br/>(행 수, NDV, 히스토그램)"] --> CB
    PP --> EX["실행"]
    EX -. "실제 행 수 피드백<br/>(adaptive)" .-> CB
```

**물리 구조: 해당 없음** — 옵티마이저는 코디네이터 메모리 안 계산이라 놓이는 위치가 주제가 아닙니다. 코디네이터 위치는 [00강 물리 구조](00-overview.md)를 봅니다.

| 구조 | 대표 | 특징 |
| --- | --- | --- |
| Stratified(단계형) | IBM Starburst(DB2), PostgreSQL, DuckDB | 재작성 단계를 끝낸 뒤 비용 기반 단계. 이해·디버깅 쉬움 |
| Unified(통합형) | Volcano, Cascades(SQL Server, Greenplum Orca, CockroachDB) | 논리·물리 변환을 한 탐색 안에서. memo로 중복 제거 |
| 휴리스틱만 | Ingres(1970s), 초기 MongoDB | 단순. 테이블을 하나씩 대입하며 분해(decomposition) |

Goetz Graefe(Volcano·Cascades 저자)도 "처음에는 Cascades를 단계형처럼 쓰라(확실한 재작성 규칙 먼저)"고 권합니다.

## 3. 동작 흐름: System R vs Cascades

**그림 10-2. 동작 흐름: System R vs Cascades**

```mermaid
sequenceDiagram
    autonumber
    participant SR as System R (bottom-up)
    participant CA as Cascades (top-down)
    SR->>SR: 1. 테이블별 최선 접근 경로(순차/인덱스)
    SR->>SR: 2. 2개 조합 {A,B} {A,C} {B,C}의 최선 순서 저장
    SR->>SR: 3. 3개 조합: 2개 조합 최선 + 테이블 1개 (left-deep만)
    SR->>SR: 4. interesting order가 다른 계획은 함께 보관
    CA->>CA: 1. 목표 group (ABC, 결과는 정렬 필요) 에서 시작
    CA->>CA: 2. 규칙 적용: ABC → (AB)C, A(BC), (AC)B ... 하위 group 생성
    CA->>CA: 3. 하위 group 최저 비용을 memo에 기록
    CA->>CA: 4. 현재 최선(상한)보다 비싼 가지는 잘라냄(branch-and-bound)
    CA->>CA: 5. 정렬 요구는 enforcer(Sort) 추가로 충족
```

- System R(Selinger 1979)의 방식은 지금도 PostgreSQL 등 많은 엔진의 바탕입니다. 한계는 bushy 트리를 못 찾는 것입니다.
- 조인 테이블이 아주 많으면 전부 탐색할 수 없습니다. PostgreSQL은 12개 이상(`geqo_threshold`)에서 유전 알고리즘(GEQO)으로 바꿉니다. 탐색 종료 조건은 시간 한도, 비용 임계, 규칙 소진입니다.

## 4. 기능 한눈에

| 기법 | 내용 | 강의 포인트 |
| --- | --- | --- |
| Predicate·projection pushdown | 필터·필요한 열을 최대한 아래(스캔)로 | 열 저장·Parquet에서는 읽을 열·행 그룹이 줄어 효과가 큼([01강](01-storage-layout.md)) |
| 서브쿼리 unnesting | dependent join을 아래로 밀어 일반 조인으로 | Neumann·Kemper 2015: **어떤 상관 서브쿼리도** decorrelate 가능 |
| Physical property | 정렬, 분산(파티셔닝), 필요한 열 | Cascades memo에 함께 기록. 분산 시스템에서는 "어디에 있나"가 핵심 |
| SQL Server 단계 | 단순화 → trivial plan 단축 → search 0/1/2 단계별 탐색 | 통계가 없으면 계획을 멈추고 자동 통계 수집 |
| Calcite / Orca | 옵티마이저 프레임워크 | Calcite는 Hive·Flink·Druid 등이 사용. Orca는 별도 서비스(DXL)로 동작 |
| Plan correction | 새 계획이 실측으로 더 나쁘면 예전 계획으로 되돌림 | SQL Server automatic plan correction |
| Plan Stitch | 과거 여러 계획의 서브플랜 실측 비용을 조합 | 필수 논문(Microsoft, 2019) |
| Sideways information passing | 차원 테이블을 먼저 읽어 bloom filter → fact 스캔에서 거름 | DuckDB의 dynamic filter([07강](07-hash-joins.md) LAB 7-5) |
| 실행 중 재최적화 | 실제 행 수가 추정 범위를 벗어나면 대체 서브플랜으로 전환 | plan pivot point |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　필터를 적용하는 위치 → 계획의 중간 행 수

1. **Skydive에 요청** “이 실습에서 ‘필터를 적용하는 위치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 10-1. 상관 서브쿼리가 조인으로 풀리는 것 보기’입니다.
3. **결과 확인** **계획의 중간 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** Predicate pushdown을 비용 계산 없이 휴리스틱으로 적용해도 되는 이유는?

실행기 계획 · 출력 대조 3 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/olap-internals/labs/env.sh
```

### LAB 10-1. 상관 서브쿼리가 조인으로 풀리는 것 보기

"자기 매장 평균 가격의 1.5배보다 비싼 주문 수"입니다. 글자 그대로 실행하면 500만 행마다 서브쿼리(500만 행 스캔)를 다시 돌려야 합니다.

```bash
CQ="SELECT count(*) FROM sales s
    WHERE price > (SELECT avg(price) * 1.5 FROM sales s2 WHERE s2.store_id = s.store_id)"
dqt "$CQ" | tail -3
dq "EXPLAIN $CQ" | grep -oE '─ [A-Z][A-Za-z ]+ ─' | sort | uniq -c
```

예상 출력:

<!-- lab: expect -->
```text
│      1249754 │
└──────────────┘
Run Time (s): real 0.037 user 0.078514 sys 0.020617
      1 ─ Hash Join ─
      1 ─ Perfect Hash Group By ─
      4 ─ Projection ─
      2 ─ Seq Scan ─
      1 ─ Ungrouped Aggregate ─
```

0.03초입니다. 계획에는 `sales` 스캔 2번, 매장별 평균을 한 번에 구하는 `Group By`, 그 결과와 원래 행을 잇는 `Hash Join`만 있습니다. 옵티마이저가 쿼리를 이렇게 바꾼 것입니다.

<!-- lab: skip reason="옵티마이저가 바꾼 형태를 보여 주는 설명용 SQL" -->
```sql
SELECT count(*) FROM sales s
JOIN (SELECT store_id, avg(price) * 1.5 AS lim FROM sales GROUP BY store_id) a
  ON a.store_id = s.store_id
WHERE s.price > a.lim;
```

ClickHouse 26.8도 같은 쿼리를 풉니다.

```bash
chq "$CQ"
cht "$CQ" | sed -n 2p
```

예상 결과: `1249754`, 그리고 `1. │ 56 │  10000000 │ ...` (약 56ms, 읽은 행 1,000만 = 스캔 2번). ClickHouse는 오랫동안 상관 서브쿼리를 지원하지 않다가 2025년에야 넣었습니다(`allow_experimental_correlated_subqueries`, 26.8에서는 기본 켜짐). 임의의 상관 서브쿼리를 풀 수 있는 것은 Neumann·Kemper 논문 이후 최근에야 여러 엔진에 들어온 기능입니다.

### LAB 10-2. 조인 순서 최적화를 끄면

SQL에 일부러 작은 `stores`를 먼저 쓰고, DuckDB의 조인 순서·build 쪽 최적화를 끕니다.

```bash
JQ="SELECT count(*) FROM stores st
    JOIN sales s ON s.store_id = st.store_id
    JOIN products p ON s.product_id = p.product_id
    WHERE st.city = 'city_07' AND p.category = 'cat_3'"
echo "최적화 켬:"; dqt "$JQ" | tail -1
echo "최적화 끔:"; dqt "SET disabled_optimizers = 'join_order,build_side_probe_side'; $JQ" | tail -1
```

예상 출력:

<!-- lab: expect -->
```text
최적화 켬:
Run Time (s): real 0.013 user 0.026187 sys 0.006906
최적화 끔:
Run Time (s): real 0.100 user 0.173139 sys 0.078712
```

결과(4970)는 같고 시간은 **8.5배** 차이입니다. 왜 그런지 계획을 봅니다.

```bash
dq "SET disabled_optimizers = 'join_order,build_side_probe_side'; EXPLAIN ANALYZE $JQ"
dq "EXPLAIN ANALYZE $JQ"
```

DuckDB 계획에서 `Hash Join` 아래 왼쪽이 probe, 오른쪽이 build입니다(화면이 넓으니 터미널을 넓히세요). 최적화를 끄면 SQL에 쓴 순서 그대로 `sales` 500만 행이 build 쪽(해시 테이블)에 들어갑니다(첫 Hash Join에 약 170ms). 최적화를 켜면 필터 후 4행인 `stores`, 500행인 `products`로 해시 테이블을 만들고 `sales`는 한 번 훑으며 probe만 합니다. [07강](07-hash-joins.md) LAB 7-4에서 본 "build 쪽 선택이 알고리즘보다 중요하다"가 옵티마이저의 일입니다.

### LAB 10-3. 조인 순서 탐색을 직접 해 보기

```bash
olap joinorder
```

예상 출력:

<!-- lab: expect -->
```text
DP(left-deep) 최적 순서: products ⋈ promo ⋈ sales ⋈ stores ⋈ dates  비용 15,312
탐욕 순서:             stores ⋈ sales ⋈ products ⋈ promo ⋈ dates  비용 526,562
검사한 부분집합 수: 21 (테이블 5개 → 최대 2^5-1)
```

System R식 동적 계획법은 부분집합마다 최선 순서를 기록해 34배 싼 순서를 찾았습니다. "가장 작은 테이블부터" 같은 탐욕 규칙은 그럴듯하지만 크게 빗나갈 수 있습니다. 테이블이 n개면 부분집합이 2^n개라, 테이블이 많아지면 탐욕·무작위 탐색으로 바꾸는 이유도 여기 있습니다.

## 6. 제약사항

| 제약 | 왜 | 대응 |
| --- | --- | --- |
| 탐색 공간 폭발 | 조인 n개의 순서는 n!에 가깝고 트리 모양까지 곱해짐 | DP + 가지치기, 일정 개수 이상은 탐욕·유전 알고리즘 |
| 추정 오류 | 비용은 카디널리티 추정에 달렸는데 추정이 자주 크게 틀림 | [11강](11-cost-models.md), adaptive 기법 |
| 규칙 상호작용 | 규칙 순서에 따라 결과가 달라짐 | 단계형으로 분리, 규칙 우선순위 |
| 옵티마이저 시간 | 짧은 쿼리는 최적화가 실행보다 김 | trivial plan 단축, 계획 캐시 |
| 엔진과 따로 설계 | 실행 엔진의 실제 특성(벡터화, 병렬)을 비용에 반영 못 함 | 강의 결론: 옵티마이저와 실행 엔진을 함께 설계 |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| ClickHouse LAB 10-1이 오류 | 오류 메시지에 correlated 언급 | 옛 버전이면 chq 뒤에 `allow_experimental_correlated_subqueries=1` 파라미터를 붙임(26.8은 기본 켜짐) |
| `disabled_optimizers` 이름 오류 | `dq "SELECT * FROM duckdb_optimizers()"` | 버전에 있는 이름으로 수정 |
| 끄고 켠 시간 차이가 작음 | SQL에 쓴 순서가 이미 좋은 순서 | LAB 10-2처럼 작은 테이블을 FROM 처음에 둠 |

## 확인 문제

1. Predicate pushdown을 비용 계산 없이 휴리스틱으로 적용해도 되는 이유는?
2. System R이 left-deep 트리만 고려한 이유와 그 대가는?
3. Cascades의 memo와 branch-and-bound가 각각 줄이는 것은?
4. LAB 10-1의 상관 서브쿼리를 글자 그대로 실행하면 대략 몇 행을 읽나?
5. LAB 10-2에서 최적화를 끈 계획이 느린 직접적인 이유는?

<details><summary>답</summary>

1. 조건을 먼저 적용해 행을 줄이는 것은 결과를 바꾸지 않으면서 거의 항상 이후 연산의 일을 줄이기 때문입니다(예외는 조건 자체가 매우 비싼 UDF인 경우 정도).
2. 탐색 공간을 줄이고, 오른쪽 입력이 항상 기본 테이블이라 파이프라인(중간 결과를 쌓지 않는 실행)에 유리했기 때문입니다. 대가는 (A⋈B)⋈(C⋈D) 같은 bushy 계획이 더 좋을 때 그것을 찾지 못하는 것입니다.
3. memo는 논리적으로 같은 식을 한 group으로 묶어 같은 하위 문제를 반복 계산하지 않게 하고, branch-and-bound는 현재 최선보다 비싼 가지를 더 내려가지 않게 잘라 냅니다.
4. 바깥 500만 행마다 서브쿼리가 500만 행을 스캔하므로 약 25조(5백만 × 5백만) 행입니다. 매장별 값을 캐시해도 200번 × 500만 = 10억 행입니다. 풀어 쓴 계획은 1,000만 행입니다.
5. SQL에 쓴 순서대로 500만 행짜리 `sales`로 해시 테이블을 만들었기 때문입니다. 해시 테이블 build는 probe보다 행당 비용이 크고 메모리도 많이 씁니다.

</details>
