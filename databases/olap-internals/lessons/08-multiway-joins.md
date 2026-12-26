# 08. 다중 조인(WCOJ)과 프로파일링 — 중간 결과가 폭발할 때

[학습 순서](../learning-path.md) · [← 07 병렬 해시 조인](07-hash-joins.md) · [다음: 09 UDF와 네트워크 →](09-udf-networking.md)

[용어 사전](../glossary.md#08-다중-조인) · 원 강의 [#10 Multi-Way Join Algorithms](https://www.youtube.com/watch?v=1aHT3KitTYo) · 필수 논문 [Adopting Worst-Case Optimal Joins in Relational Database Systems (Umbra, VLDB 2020)](https://15721.courses.cs.cmu.edu/spring2024/papers/10-multiwayjoins/p1891-freitag.pdf)

나와 친구인 두 사람이 서로도 친구인지 확인하려고 합니다. 친구의 친구를 모두 구한 뒤 걸러 내면 버릴 조합이 많습니다. **다중 조인**으로 여러 관계에 공통으로 등장하는 후보부터 좁혀 봅니다.

이 강의를 마치면:

- 삼각형 쿼리에서 이진 조인의 중간 결과가 폭발하는 것을 실제 수치로 보여 줍니다.
- generic join(Leapfrog Triejoin·Hash Trie Join의 공통 원리)을 단계별로 설명합니다.
- Amdahl의 법칙으로 "어디를 최적화할 가치가 있는지" 계산합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 순환(cyclic) 쿼리 | 친구 관계 삼각형 찾기 | R(a,b) ⋈ S(b,c) ⋈ T(a,c)처럼 조인 조건이 고리를 이루는 쿼리 |
| 중간 결과 폭발 | 후보 명단이 정답보다 훨씬 김 | 첫 두 테이블 조인 결과가 최종 결과보다 수십~수천 배 큼 |
| AGM bound | 정답이 아무리 많아도 이 이상은 아님 | 입력 크기로 계산한 출력 최대 크기. 삼각형은 간선 수 N에 대해 N^1.5 |
| WCOJ | 최악의 경우에도 최적 | 여러 표의 조건을 함께 확인해 후보를 줄이고, 최악의 경우에도 결과 크기의 상한(AGM bound)을 기준으로 작업량을 제한하는 조인 방식 |
| 속성 순서 | a 먼저, 그다음 b, 그다음 c | 변수 하나씩 값을 정하며 관련 테이블 전부의 교집합을 구함 |
| Leapfrog Triejoin | 정렬된 목록끼리 서로 뛰어넘기 | 정렬된 반복자들이 seek로 다른 쪽 현재 값까지 건너뜀(LogicBlox) |
| Hash Trie Join | 속성 순서대로 층이 있는 해시 표 | Umbra 방식. 필요한 부분만 처음 지날 때 만듦(lazy expansion) |
| Factorization | 곱셈으로 묶어 적기 | a × {b1, b2, b3}처럼 반복되는 조합을 펼치지 않고 표현 |
| Amdahl의 법칙 | 일부만 빨라지면 전체는 조금만 | 전체 속도 향상 = 1 / ((1−p) + p/s) |

## 2. 구조: 이진 조인 vs generic join

**그림 8-1. 논리 구조: 이진 조인과 generic join의 중간 결과**

```mermaid
flowchart TB
    subgraph B["이진 조인: (R ⋈ S) ⋈ T"]
        R1["R(a,b)"] --> J1["⋈ on b"]
        S1["S(b,c)"] --> J1
        J1 -- "중간 결과 160만 행<br/>(대부분 삼각형 아님)" --> J2["⋈ on a,c"]
        T1["T(a,c)"] --> J2
        J2 --> O1["삼각형 5.9만 개"]
    end
    subgraph G["generic join: 속성 순서 a → b → c"]
        A["a 후보 = R.a ∩ T.a"] --> Bv["a마다 b 후보 = R[a].b ∩ S.b"]
        Bv --> C["(a,b)마다 c 후보 = S[b].c ∩ T[a].c"]
        C --> O2["삼각형 5.9만 개<br/>(만든 튜플 = 정답 수)"]
    end
```

**물리 구조: 해당 없음** — 이 강의는 조인 순서와 중간 결과 크기(알고리즘)를 다룹니다. 해시 테이블이 메모리·캐시에 놓이는 모습은 [07강 그림](07-hash-joins.md)을 봅니다.

| 방식 | 대표 | 장점 | 단점 |
| --- | --- | --- | --- |
| 이진 조인 | 거의 모든 RDBMS | 성숙한 옵티마이저·벡터화·병렬화 | 순환 쿼리에서 중간 결과 폭발 |
| Leapfrog Triejoin | LogicBlox, RelationalAI | 백트래킹 없이 교집합 | 모든 입력을 속성 순서로 정렬해야 함 |
| Hash Trie Join | Umbra | 정렬 불필요, 키를 64비트 해시로 통일, 필요할 때만 확장 | 해시 트라이 여러 개를 만드는 메모리 |
| 혼합 | Umbra | 옵티마이저가 폭발을 예상할 때만 WCOJ | 그 예상이 카디널리티 추정에 달림([11강](11-cost-models.md)) |

## 3. 동작 흐름: Hash Trie Join이 메모리를 아끼는 법

**그림 8-2. 동작 흐름: Hash Trie Join이 메모리를 아끼는 법**

```mermaid
sequenceDiagram
    autonumber
    participant P as probe(속성 a)
    participant T as T의 해시 트라이
    participant R as R의 해시 트라이
    P->>R: a 레벨만 만들어 둠 (b 이하는 아직 안 펼침)
    P->>T: a = 17 있나? (64비트 해시로 비교)
    T-->>P: 있음, 자식은 아직 안 펼침
    P->>T: 처음 지나가니 지금 a=17의 c 레벨을 펼침 (lazy child expansion)
    Note over T: 자식이 하나뿐이면 singleton:<br/>포인터 상위 비트(tagged pointer)에 표시해 바로 반환
    P->>P: 마지막에 해시 충돌인지 실제 값 비교
```

강의에서 Pavlo는 그래프 DB 진영의 비판("관계형은 그래프 쿼리에 약하다")에 대해, 관계형이 WCOJ를 흡수하면 벡터화·옵티마이저·압축까지 가진 관계형이 결국 이긴다는 입장을 밝힙니다.

## 4. 기능 한눈에

| 항목 | 내용 | 강의 포인트 |
| --- | --- | --- |
| 속성 순서 고르기 | 가장 선택적인(후보가 적은) 속성 먼저 | 이것도 옵티마이저의 일 |
| 64비트 해시 키 | 모든 타입을 해시로 바꿔 비교 | 타입별 분기 제거. 충돌은 마지막 검증 |
| Lazy expansion | probe가 처음 지날 때 하위 레벨 생성 | 아무도 안 찾는 부분은 끝까지 안 만듦 |
| Factorization | 결과를 곱 형태로 유지 | 집계만 필요하면 펼치지 않고 계산 |
| perf | 샘플링 + 하드웨어 카운터 | 가볍다. `perf report`로 함수·소스 줄까지 |
| Valgrind(callgrind) | 모든 명령을 계측 | 정확하지만 수십 배 느림 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　여러 표의 조인 순서 → 중간 결과 크기와 최종 결과

1. **Skydive에 요청** “이 실습에서 ‘여러 표의 조인 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 8-1. 이진 조인의 중간 결과 크기’입니다.
3. **결과 확인** **중간 결과 크기와 최종 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 삼각형 쿼리에서 어떤 순서로 이진 조인해도 중간 결과가 커지는 이유는?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/olap-internals/labs/env.sh
```

`edges`는 [00강](00-overview.md)의 `olap_data`가 만든 그래프입니다(마을 단위 군집 + 허브 정점, 간선 292,419개, `src < dst`).

### LAB 8-1. 이진 조인의 중간 결과 크기

```bash
dq "SELECT count(*) AS 첫_조인_결과 FROM edges r JOIN edges s ON r.dst = s.src"
dqt "SELECT count(*) AS 삼각형 FROM edges r JOIN edges s ON r.dst = s.src
     JOIN edges t ON t.src = r.src AND t.dst = s.dst" | tail -4
```

예상 출력:

<!-- lab: expect -->
```text
┌──────────────┐
│ 첫_조인_결과 │
│    int64     │
├──────────────┤
│      1598333 │
└──────────────┘
├────────┤
│  59285 │
└────────┘
Run Time (s): real 0.038 user 0.062200 sys 0.016764
```

r ⋈ s 조인이 160만 행을 만들지만 최종 삼각형은 5.9만 개입니다. **96%가 버려집니다.** DuckDB는 빠른 해시 조인으로 0.05초에 끝내지만, 그래프가 커지면(허브가 많으면) 중간 결과가 제곱으로 늘어납니다.

### LAB 8-2. 같은 그래프에 generic join

```bash
dq "COPY edges TO 'data/edges.csv' (HEADER)"
olap wcoj --csv "$OLAP_WORK/data/edges.csv"
```

예상 출력:

<!-- lab: expect -->
```text
간선 292,419개
이진 조인     중간 결과    1,598,333행 → 삼각형 59,285  (0.586초)
generic join  만든 튜플       59,285개 → 삼각형 59,285  (0.147초)
```

같은 Python 코드 수준에서 비교하면 generic join이 4배 빠릅니다. 정답 수만큼만 튜플을 만들기 때문입니다. (DuckDB 0.05초와 직접 비교하면 안 됩니다. 언어와 구현 수준이 다릅니다.)

### LAB 8-3. ClickHouse에서 같은 쿼리

```bash
cht "SELECT count() FROM edges r JOIN edges s ON r.dst = s.src
     JOIN edges t ON t.src = r.src AND t.dst = s.dst" | sed -n 2p
```

예상 결과: `1. │ 48 │    877257 │ 6.69 MiB │ 52.41 MiB │` (약 48ms, 읽은 행 = 간선 × 3). 두 엔진 모두 이진 해시 조인이고, 이 크기에서는 문제없이 빠릅니다. WCOJ가 필요한 것은 중간 결과가 메모리를 넘을 정도로 폭발하는 그래프·지식 그래프 규모입니다.

### LAB 8-4. Amdahl의 법칙: 무엇을 최적화할까

```bash
olap amdahl                              # 강의 예: 60%를 2배
olap amdahl --fraction 0.3 --speedup 10  # 30%를 10배
```

예상 출력:

<!-- lab: expect -->
```text
전체의 60%를 2.0배 빠르게 → 전체 1.43배 (한계: 2.50배)
전체의 30%를 10.0배 빠르게 → 전체 1.37배 (한계: 1.43배)
```

30%짜리를 10배 빠르게 만드는 것보다 60%짜리를 2배 빠르게 만드는 것이 낫습니다. 그래서 먼저 **프로파일링으로 시간이 어디에 쓰이는지** 봐야 합니다. [07강](07-hash-joins.md)에서 말한 "TPC-H에서 조인 비중이 생각보다 작다"도 같은 이야기입니다.

### LAB 8-5. 엔진 안의 프로파일러로 시간 분포 보기

```bash
dq "EXPLAIN ANALYZE SELECT count(*) FROM edges r JOIN edges s ON r.dst = s.src
    JOIN edges t ON t.src = r.src AND t.dst = s.dst" | grep -E 'Total Time|Hash Join|rows'
```

예상 출력(요지):

<!-- lab: expect -->
```text
│ Total Time: 0.0473s │
╭─ Hash Join ──────────────┴──────────────────────────╮
│ 59,285 rows                                  40.0ms │
╭─ Hash Join ──────────────┚┖─────────────────────────╮                                 ╭─ Table Scan ┴─────────────╮
│ 2,246,243 rows                               30.0ms │                                 │ Projections: dst, src     │
╭─ Table Scan ─────────────┴──────────────────────────╮  ╭─ Table Scan ┴─────────────╮  │ 292,404 rows          0µs │
│ Dynamic Filters:                                    │  │ 292,419 rows          0µs │
│ 292,410 rows                                    0µs │
```

아래쪽 `Hash Join`의 행 수가 중간 결과입니다. DuckDB는 LAB 8-1에서 손으로 쓴 순서(r ⋈ s, 160만 행)가 아니라 s ⋈ t(같은 dst끼리, 약 225만 행)를 먼저 골랐습니다. 세 가지 순서를 다 세어 보면 어느 쪽도 작지 않습니다.

```bash
dq "SELECT (SELECT count(*) FROM edges r JOIN edges s ON r.dst = s.src) AS rs,
           (SELECT count(*) FROM edges r JOIN edges t ON t.src = r.src) AS rt,
           (SELECT count(*) FROM edges s JOIN edges t ON t.dst = s.dst) AS st"
```

160만, 224만, 225만 행. 순환 쿼리에서는 **좋은 이진 조인 순서가 존재하지 않는다**는 것이 WCOJ의 출발점입니다. 리눅스에 `perf`가 있으면 `perf record -g -- duckdb ...`로 함수 단위까지 볼 수 있습니다(`valgrind --tool=callgrind`는 수십 배 느려 이 크기에서는 비추천).

## 6. 제약사항

| 제약 | 왜 | 대응 |
| --- | --- | --- |
| 대부분 엔진에 WCOJ 없음 | 이진 조인 생태계(옵티마이저·병렬화)와 통합이 어려움 | Umbra식 혼합, 그래프 전용 엔진(Kùzu 등) |
| 폭발 예측 실패 | 언제 WCOJ로 바꿀지 카디널리티 추정에 달림 | 실행 중 중간 결과 크기 감시 |
| 속성 순서 선택 | 나쁜 순서면 이득이 사라짐 | 선택도 기반 휴리스틱 |
| 프로파일러 부담 | Valgrind는 실행을 크게 느리게 함 | 먼저 엔진 내장 EXPLAIN ANALYZE, 그다음 perf |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| `olap wcoj`에서 파일 없음 | `ls $OLAP_WORK/data/edges.csv` | LAB 8-2 첫 줄의 COPY 실행 |
| 삼각형 수가 59285가 아님 | `dq "SELECT count(*) FROM edges"`가 292419인지 | `olap_data`로 다시 생성 |
| `perf: command not found` | 컨테이너·클라우드 VM | `sudo apt-get install linux-tools-$(uname -r)` (커널 버전에 맞는 패키지가 없으면 생략) |

## 확인 문제

1. 삼각형 쿼리에서 어떤 순서로 이진 조인해도 중간 결과가 커지는 이유는?
2. generic join이 "테이블 순서" 대신 "속성 순서"를 쓰면 무엇이 달라지나?
3. Hash Trie Join의 lazy child expansion이 아끼는 것은?
4. LAB 8-1에서 DuckDB가 0.05초에 끝났는데도 WCOJ가 의미 있는 경우는?
5. 함수 A가 전체 시간의 20%다. A를 무한히 빠르게 만들면 전체는 최대 몇 배 빨라지나?

<details><summary>답</summary>

1. 어느 두 테이블을 먼저 조인해도 세 번째 테이블의 조건(고리를 닫는 조건)이 빠져 있어서, 그 조건을 만족하지 못할 조합까지 모두 만들기 때문입니다.
2. 변수 하나의 값을 정할 때 그 변수가 나오는 모든 테이블을 동시에 교집합하므로, 고리를 닫는 조건이 처음부터 적용되어 버려질 튜플을 만들지 않습니다.
3. 메모리와 build 시간입니다. probe가 실제로 지나가는 키의 하위 레벨만 만들고 나머지는 끝까지 만들지 않습니다.
4. 허브 정점이 많은 큰 그래프에서 중간 결과가 수억 행으로 커져 메모리를 넘거나, 조인이 여러 겹인 순환 패턴(4-clique 등)을 찾을 때입니다.
5. 1 / (1 − 0.2) = 1.25배가 한계입니다.

</details>
