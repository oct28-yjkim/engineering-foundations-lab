# 11. 쿼리 최적화 — 같은 답을 내는 수많은 계획 중 하나 고르기

[학습 순서](../learning-path.md) · [← 10 쿼리 실행](10-query-execution.md) · [다음: 12 동시성 제어와 2PL →](12-concurrency-2pl.md)

[용어 사전](../glossary.md#11-쿼리-최적화) · 원 강의 [#15 Query Optimization I](https://www.youtube.com/watch?v=b53huOGcsZ8) · [#16 Query Optimization II](https://www.youtube.com/watch?v=azTHRpzl10o) · 노트 [15-optimization1.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/15-optimization1.pdf) · [16-optimization2.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/16-optimization2.pdf)

직원과 부서 표를 연결하는 같은 SQL에서 디스크 입출력 횟수가 약 200만 회에서 37회로 줄어듭니다. **옵티마이저**는 조건에 맞는 행 수를 예상해 실행 순서를 정합니다. 먼저 행을 걸러 내는 것만으로 읽을 양이 얼마나 달라지는지 계산합니다.

이 강의를 마치면:

- 파서 → 바인더 → 논리 계획 → 옵티마이저 → 물리 계획의 흐름을 말합니다.
- 히스토그램과 독립 가정으로 선택도를 계산하고, 오차가 생기는 이유를 설명합니다.
- System R의 상향식 동적 계획법과 Cascades의 하향식 탐색을 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 바인더 | 이름표를 사번으로 | 테이블·열 이름을 카탈로그 내부 ID로 바꿈(PostgreSQL oid) |
| 논리 계획 | 무엇을 할지 | 어떤 행을 고르고 어떤 표를 연결할지 등 필요한 연산과 그 순서를 나타낸 계획 |
| 물리 계획 | 어떻게 할지 | 인덱스에서 행을 찾거나 해시 조인으로 표를 잇는 등 각 연산의 실행 방법을 정한 계획 |
| 규칙 기반 재작성 | 늘 옳은 정리 | 필터 내리기, 투영 내리기, 상수 계산. 비용과 무관하게 적용 |
| 카디널리티 | 몇 줄이 나오나 | 연산자 출력 행 수 추정 |
| 선택도 | 통과율 | 조건을 만족하는 행의 비율 |
| 히스토그램 | 나이대별 인원표 | 값 분포 요약. 등폭(폭이 같음)·등깊이(인원이 같음) |
| 독립 가정 | "키와 몸무게는 무관하다" | AND 조건 선택도를 곱으로 계산 |
| Selinger(System R) | 작은 퍼즐부터 맞추기 | 상향식 동적 계획법으로 조인 순서 열거 |
| Cascades | 목표에서 거꾸로 | 하향식 탐색 + 메모 테이블 + 가지치기 |

## 2. 구조

**그림 11-1. 논리 구조: 파서에서 물리 계획까지 옵티마이저 단계**

```mermaid
flowchart LR
    SQL["SQL"] --> PARSE["파서<br/>문법 트리"]
    PARSE --> BIND["바인더<br/>이름 → 카탈로그 ID"]
    BIND --> LOGI["논리 계획"]
    LOGI --> REW["규칙 재작성<br/>필터·투영 내리기"]
    REW --> SEARCH["비용 기반 탐색<br/>조인 순서·알고리즘"]
    CAT[("카탈로그 통계<br/>행 수, 히스토그램<br/>고유값 수")] --> SEARCH
    SEARCH --> PHYS["물리 계획"] --> EXEC["실행 엔진"]
```

**물리 구조: 해당 없음** — 옵티마이저는 메모리 안 계산이라 놓이는 위치가 주제가 아닙니다. 통계가 저장되는 카탈로그는 [PostgreSQL 04강](../../postgresql/lessons/04-planner-indexes.md)에서 봅니다.

## 3. 동작 흐름: emp⋈dept 예제 (강의)

`SELECT DISTINCT ename FROM emp E JOIN dept D ON E.did = D.did WHERE D.dname = 'Toy'` (emp 1,000페이지, dept 50페이지)

**그림 11-2. 동작 흐름: emp⋈dept 예제 (강의)**

```mermaid
sequenceDiagram
    autonumber
    participant N as 순진한 계획
    participant O as 옵티마이저
    N->>O: 곱(×) → 임시 파일 → 필터 → 필터 → 투영: 약 2,000,000 I/O
    O->>O: 곱+필터를 내부 조인으로, 페이지 중첩 루프: 54,000
    O->>O: 정렬-병합 조인(버퍼 50): 7,000
    O->>O: 파이프라인(임시 파일 없음): 3,000
    O->>O: dname 필터를 조인 아래로 + dname 인덱스 + 인덱스 중첩 루프: 37
```

## 4. 기능 한눈에

| 주제 | 강의 포인트 |
| --- | --- |
| 조인 순서 수 | n개 테이블이면 카탈란 수 × n!로 폭발 → System R은 왼쪽 깊은 트리만 |
| 탐색 종료 | 시간(PostgreSQL·MySQL), 비용 임계값, 변환 규칙 적용 수(SQL Server, 결정성) |
| 휴리스틱 | Ingres, 초기 Oracle, MongoDB. 쉽지만 조인 2개를 넘으면 무너짐 |
| 상향식 | System R, PostgreSQL, DB2, HyPer·Umbra, DuckDB |
| 하향식(Cascades, Graefe) | SQL Server, Greenplum Orca, CockroachDB. 가지치기·메모 테이블·enforcer(정렬 보장) |
| PostgreSQL GEQO | `geqo_threshold` 기본 12개 테이블부터 유전 알고리즘([문서](https://www.postgresql.org/docs/current/runtime-config-query.html#GUC-GEQO-THRESHOLD)) |
| PostgreSQL 비용 상수 | seq_page_cost=1, random_page_cost=4. 문서도 "정확히 정할 방법이 없다" |
| 통계 종류 | 히스토그램(가장 흔함), 스케치(Count-Min, HyperLogLog), 샘플링(SQL Server), ML(아직 실서비스 없음) |
| 선택도 공식 | 등호 = 1/V(A,R), 부정 = 1−s, AND = s1·s2, OR = s1+s2−s1·s2 |
| 조인 크기 | 포함 가정: R⋈S 크기 = N<sub>R</sub>·N<sub>S</sub> / max(V(A,R), V(A,S)). 오차가 위로 곱해져 증폭 |
| 실측 연구 | Leis 외 2015 "How Good Are Query Optimizers, Really?"(Join Order Benchmark): 조인이 많을수록 과소 추정 |
| 적응형 실행 | SQL Server·Snowflake: 실행 중 임계 넘으면 알고리즘 교체 또는 재계획 |
| 힌트 | PostgreSQL 기본 없음(철학: 옵티마이저를 고쳐라), pg_hint_plan 확장. MySQL·Oracle 지원 |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　필터와 조인의 순서 → 최종 결과가 같은 두 계획의 중간 행 수

1. **Skydive에 요청** “이 실습에서 ‘필터와 조인의 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘5-1. 히스토그램 선택도’입니다.
3. **결과 확인** **최종 결과가 같은 두 계획의 중간 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** make 10종, model 100종일 때 make='Honda' AND model='Accord'의 독립 가정 선택도와 실제(Accord는 모두 Honda)는?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 히스토그램 선택도

```bash
source databases/db-internals/labs/env.sh
dbi hist --lo 10 --hi 30
```

예상 출력:

<!-- lab: expect -->
```text
age 컬럼 10000행(앞쪽에 몰린 분포), 조건 10 <= age <= 30, 실제 3500행
  균등 가정(최소0·최대99만 앎): 2100행
  등폭 히스토그램(10개 버킷, 폭 10): 3485행  버킷 [5711, 2366, 1071, 480, 211, 97, 36, 19, 4, 5]
  등깊이 히스토그램(경계 [0, 1, 2, 4, 6, 8, 10, 14, 19, 27]): 3055행
  어느 쪽도 정확하지 않음: 버킷 안은 균등하다고 가정하기 때문. 버킷이 많을수록 정확하지만 통계가 커짐
  같은 값이 많은 버킷은 경계가 겹침 -> 자주 나오는 값은 따로 저장(PostgreSQL most_common_vals)
```

최솟값·최댓값만 알면(균등 가정) 실제 3500행을 2100행으로 크게 틀립니다. 히스토그램은 훨씬 가깝지만 버킷 안은 여전히 균등하다고 가정합니다.

### 5-2. 독립 가정 오류(Honda Accord)

```bash
source databases/db-internals/labs/env.sh
dbi indep
```

예상 출력:

<!-- lab: expect -->
```text
차량 10000대. sel(make=Honda)=0.10, sel(model=Accord)=0.030
  독립 가정: 10000 x 0.10 x 0.030 = 30대
  실제: 300대 (Accord는 전부 Honda -> 상관관계). 추정이 10배 작음
  해결: 다중 컬럼 통계(PostgreSQL CREATE STATISTICS ... (dependencies))
```

### 5-3. Selinger 동적 계획법

```bash
source databases/db-internals/labs/env.sh
dbi selinger
```

예상 출력:

<!-- lab: expect -->
```text
  AB    최선 (A ⋈ B)                      누적 비용        1,000  (후보 2개)
  AD    최선 (A ⋈ D)                      누적 비용        2,500  (후보 2개)
  BC    최선 (B ⋈ C)                      누적 비용        1,000  (후보 2개)
  CD    최선 (C ⋈ D)                      누적 비용       10,000  (후보 2개)
  ABC   최선 ((A ⋈ B) ⋈ C)                누적 비용       11,000  (후보 2개)
  ABD   최선 ((A ⋈ B) ⋈ D)                누적 비용        3,500  (후보 2개)
  ACD   최선 ((A ⋈ D) ⋈ C)                누적 비용      502,500  (후보 2개)
  BCD   최선 ((B ⋈ C) ⋈ D)                누적 비용        2,000  (후보 2개)
  ABCD  최선 (((B ⋈ C) ⋈ D) ⋈ A)          누적 비용        2,500  (후보 4개)

최종 계획 (((B ⋈ C) ⋈ D) ⋈ A), 비용 2,500
왼쪽 깊은 순서 전수 16개 중 최선 BCDA 2,500, 최악 DCAB 510,500
```

부분 집합마다 가장 싼 계획 하나만 남기고 위로 쌓습니다. 조인 조건이 없는 조합(카테시안 곱)은 후보에서 뺍니다. 최선과 최악이 200배 차이 납니다.

### 5-4. SQLite에서 식이 인덱스를 막는 예(강의의 `val+0` 데모)

```bash
python3 - <<'PY'
import sqlite3
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE xxx(id INTEGER PRIMARY KEY, val INT NOT NULL)")
db.execute("CREATE INDEX idx_val ON xxx(val)")
for q in ["SELECT * FROM xxx ORDER BY val LIMIT 20", "SELECT * FROM xxx ORDER BY val + 0 LIMIT 20"]:
    print(q, "->", [r[3] for r in db.execute("EXPLAIN QUERY PLAN " + q)])
PY
```

예상 출력:

<!-- lab: expect -->
```text
SELECT * FROM xxx ORDER BY val LIMIT 20 -> ['SCAN xxx USING COVERING INDEX idx_val']
SELECT * FROM xxx ORDER BY val + 0 LIMIT 20 -> ['SCAN xxx', 'USE TEMP B-TREE FOR ORDER BY']
```

`val + 0`은 값이 같아도 옵티마이저 눈에는 다른 식이라 인덱스 순서를 쓸 수 없어 임시 정렬로 바뀝니다. PostgreSQL에서도 같은 일이 생깁니다.

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| 비용 단위 | 시스템 내부 상대값. 다른 DBMS끼리 비교 불가 |
| 통계 신선도 | 대량 변경 후 ANALYZE 전까지 옛 통계 |
| prepared statement | 파라미터 값을 모르고 계획 → 평균 가정. PostgreSQL은 5회 실행 후 generic plan 고려 |
| 상관관계 | 독립 가정이 깨지면 크게 틀림 → PostgreSQL `CREATE STATISTICS` |
| 최적 보장 없음 | 탐색 공간을 잘라내므로 최적 계획을 놓칠 수 있음 |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| EXPLAIN ANALYZE에서 rows 추정 1, 실제 10만 | 과소 추정 → 중첩 루프 선택 | ANALYZE, 다중 열 통계, 쿼리 재작성 |
| 인덱스가 있는데 seq scan | 열에 함수·식 적용, 선택도가 높음, 통계상 대부분 행이 해당 | 식 인덱스, 조건 재작성, 통계 확인 |
| 테이블 13개 조인 계획이 매번 바뀜 | GEQO(무작위 요소) 작동 | geqo_threshold 조정, 조인 줄이기 |

## 8. 확인 문제

1. make 10종, model 100종일 때 `make='Honda' AND model='Accord'`의 독립 가정 선택도와 실제(Accord는 모두 Honda)는?

<details><summary>답</summary>
독립 가정은 1/10 × 1/100 = 0.001입니다. 실제로는 model='Accord'면 make='Honda'가 자동이므로 1/100 = 0.01, 10배 차이입니다.
</details>

2. 카디널리티 추정 오차가 조인이 많을수록 커지는 이유는?

<details><summary>답</summary>
아래 조인의 추정 결과가 위 조인의 입력이 되므로 오차가 곱해져 누적되기 때문입니다.
</details>

3. System R이 왼쪽 깊은 트리만 고려한 이유는?

<details><summary>답</summary>
탐색 공간을 줄이기 위해서이고, 왼쪽 깊은 트리는 오른쪽(inner) 입력을 매번 베이스 테이블로 두어 파이프라인으로 실행하기 좋기 때문입니다. 실제 PostgreSQL은 부시 트리도 고려합니다.
</details>
