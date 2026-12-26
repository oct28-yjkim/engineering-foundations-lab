# 09. 조인 알고리즘 — 단일 노드에서 가장 비싼 연산

[학습 순서](../learning-path.md) · [← 08 정렬과 집계](08-sorting-aggregation.md) · [다음: 10 쿼리 실행 →](10-query-execution.md)

[용어 사전](../glossary.md#09-조인-알고리즘) · 원 강의 [#12 Join Algorithms](https://www.youtube.com/watch?v=YIdIaPopfpk) · 노트 [12-joins.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/12-joins.pdf)

합쳐서 6MB인 두 표를 연결하는 데 단순 중첩 루프는 1.4시간, 블록 중첩 루프는 1초 미만, Grace 해시 조인은 0.45초가 걸린다는 계산이 나옵니다. 이 예제에서 **조인** 방법에 따라 같은 데이터를 디스크에서 몇 번씩 다시 읽는지 세어 봅니다.

이 강의를 마치면:

- 중첩 루프, 블록 중첩 루프, 인덱스 중첩 루프, 정렬-병합, 해시 조인의 I/O 공식을 씁니다.
- 작은 테이블을 바깥(outer)에 두는 이유를 숫자로 설명합니다.
- Grace 해시 조인과 블룸 필터 최적화를 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| outer / inner | 바깥 반복문 / 안쪽 반복문 | 조인에서 왼쪽(바깥) 테이블과 오른쪽(안쪽) 테이블 |
| 중첩 루프 | 명단 두 장을 한 줄씩 다 대보기 | R의 각 행마다 S 전체를 읽음 |
| 블록 중첩 루프 | 명단 한 장씩 통째로 대보기 | R의 블록(B−2페이지)마다 S를 한 번 읽음 |
| 인덱스 중첩 루프 | 인덱스로 찾아보기 | R의 각 행으로 S의 인덱스를 탐색 |
| 정렬-병합 | 둘 다 가나다순으로 정렬 후 나란히 | 정렬 후 커서 두 개로 병합 |
| 해시 조인 | 한쪽으로 사전 만들고 찾아보기 | build(작은 쪽으로 해시 테이블) + probe(큰 쪽 스캔) |
| Grace 해시 조인 | 우편번호별로 나눠서 각각 대조 | 두 표를 같은 키 기준으로 나눠, 짝이 될 수 있는 묶음끼리만 연결하는 방법 |
| 블룸 조인 | 출입 명부 먼저 대충 확인 | build 쪽 블룸 필터로 probe 쪽 행을 미리 거름 |

## 2. 구조: 조인 알고리즘 고르기

**그림 9-1. 논리 구조: 조건에 따라 조인 알고리즘 고르기**

```mermaid
flowchart TB
    START["R ⋈ S (등호 조인)"] --> IDX{"S 조인 키에 인덱스?"}
    IDX -- "예, R이 작음" --> INLJ["인덱스 중첩 루프<br/>M + m·C"]
    IDX -- "아니오" --> SORTED{"이미 정렬됐거나<br/>ORDER BY가 조인 키?"}
    SORTED -- "예" --> SMJ["정렬-병합<br/>정렬 비용 + M + N"]
    SORTED -- "아니오" --> HJ["해시 조인<br/>메모리에 맞으면 M + N<br/>아니면 Grace 3(M + N)"]
    HJ -. "모든 키가 같은 값 등 파티션 실패" .-> BNLJ["블록 중첩 루프<br/>M + ⌈M/(B-2)⌉·N"]
```

**그림 9-2. 물리 구조: Grace 해시 조인의 메모리와 디스크 파티션**

```mermaid
flowchart TB
    subgraph DISK["디스크"]
        R[("R")]
        S[("S")]
        RP[("R0 … R(B-2)<br/>파티션 파일")]
        SP[("S0 … S(B-2)<br/>파티션 파일")]
    end
    subgraph MEM["메모리 B 페이지"]
        PB["1단계: 입력 1 + 출력 버퍼 B-1개"]
        HT["2단계: Ri 해시 테이블"]
    end
    R --> PB --> RP
    S --> PB --> SP
    RP -- "i번 파티션만" --> HT
    SP -- "같은 i번으로 probe" --> HT
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class PB,HT proc
    class R,S,RP,SP store
```

## 3. 동작 흐름: Grace 해시 조인

**그림 9-3. 동작 흐름: Grace 해시 조인**

```mermaid
sequenceDiagram
    autonumber
    participant R as R (M=1000페이지)
    participant S as S (N=500페이지)
    participant P as 파티션(디스크)
    participant H as 메모리 해시 테이블
    R->>P: h1(id)로 분할해 기록 (읽기 M, 쓰기 M)
    S->>P: 같은 h1로 분할해 기록 (읽기 N, 쓰기 N)
    loop 파티션 i마다
        P->>H: R의 파티션 i로 build (h2)
        P->>H: S의 파티션 i로 probe
        H-->>H: 일치하면 결과 출력
    end
    Note over R,H: 총 3(M+N) = 4,500 I/O, I/O 1회 0.1ms면 0.45초
```

## 4. 기능 한눈에

| 알고리즘 | I/O 비용 | 강의 예제(M=1000, N=500, B=100) | 메모 |
| --- | --- | --- | --- |
| 단순 중첩 루프 | M + m·N | 50,001,000 (약 1.4시간) | S를 바깥에 두면 40,000,500 |
| 블록 중첩 루프 | M + ⌈M/(B−2)⌉·N | 6,500 (0.65초) | 전부 메모리에 들어가면 M+N=1,500 |
| 인덱스 중첩 루프 | M + m·C | C에 따라 | SQL Server는 임시 인덱스(spool)를 만들고 "인덱스 만들어라" 경고 |
| 정렬-병합 | sort(R)+sort(S)+M+N | 7,500 (0.75초) | 최악은 모든 키가 같은 값 → M·N |
| Grace 해시 | 3(M+N) | 4,500 (0.45초) | 파티션이 메모리에 안 맞으면 재귀 분할 |
| 하이브리드 해시 | 3(M+N)보다 적음 | | 뜨거운 파티션은 메모리에 두고 바로 조인(PostgreSQL) |

| 시스템 | 지원 |
| --- | --- |
| PostgreSQL, Oracle, DB2, SQL Server, DuckDB | 세 가지 모두 |
| MySQL | 해시 조인은 8.0.18에 추가, 정렬-병합 조인 없음([MySQL 문서](https://dev.mysql.com/doc/refman/8.4/en/hash-joins.html)) |

출력 방식: 이른 실체화(R과 S의 모든 열을 붙여 위로)와 늦은 실체화(조인 키와 record ID만, 열 저장에 유리)가 있습니다.

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　조인할 표의 크기와 순서 → 비교 횟수와 최종 결과 행 수

1. **Skydive에 요청** “이 실습에서 ‘조인할 표의 크기와 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘5-1. 비용 공식’입니다.
3. **결과 확인** **비교 횟수와 최종 결과 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 블록 중첩 루프에서 버퍼 B개 중 R 블록에 B−2개만 쓰는 이유는?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 비용 공식

```bash
source databases/db-internals/labs/env.sh
dbi joincost
```

예상 출력:

<!-- lab: expect -->
```text
R: 1000페이지·100,000행, S: 500페이지·40,000행, 버퍼 100페이지, I/O 1회 0.1ms
  단순 중첩 루프(행 단위)                 50,001,000 I/O  1.4시간
  블록 중첩 루프(B-2 블록)                    6,500 I/O  0.65초
  인덱스 중첩 루프(조회 1회 C=3)              301,000 I/O  30.10초
  정렬-병합 조인                            7,500 I/O  0.75초
  Grace 해시 조인(분할+탐사)                  4,500 I/O  0.45초
작은 쪽(R)을 바깥에. 해시 조인은 B > sqrt(작은 쪽) 정도면 2패스로 끝남
```

버퍼를 3개로 줄이면 블록 중첩 루프는 블록 크기가 1페이지라 M + M·N = 501,000 I/O(약 50초)가 됩니다. 이 표의 Grace 해시 공식 3(M+N)은 버퍼가 충분하다(대략 B > √M)는 가정이라 B=3에서는 실제로 성립하지 않는다는 점도 기억하세요.

```bash
source databases/db-internals/labs/env.sh
dbi joincost --B 3
```

예상 출력:

<!-- lab: expect -->
```text
R: 1000페이지·100,000행, S: 500페이지·40,000행, 버퍼 3페이지, I/O 1회 0.1ms
  단순 중첩 루프(행 단위)                 50,001,000 I/O  1.4시간
  블록 중첩 루프(B-2 블록)                  501,000 I/O  50.10초
  인덱스 중첩 루프(조회 1회 C=3)              301,000 I/O  30.10초
  정렬-병합 조인                           30,500 I/O  3.05초
  Grace 해시 조인(분할+탐사)                  4,500 I/O  0.45초
작은 쪽(R)을 바깥에. 해시 조인은 B > sqrt(작은 쪽) 정도면 2패스로 끝남
```

### 5-2. 세 알고리즘을 실제로 실행

```bash
source databases/db-internals/labs/env.sh
dbi join --r 300 --s 1000
```

예상 출력:

<!-- lab: expect -->
```text
R 300행 x S 1000행, 조건 R.id = S.rid
  중첩 루프    결과 1000행, 비교·탐사 300,000회
  해시 조인    결과 1000행, 비교·탐사 1,000회
  정렬-병합    결과 1000행, 비교·탐사 1,296회
결과 행 수는 같고 일의 양만 다름 (시간은 환경마다 달라 출력하지 않음)
```

결과 행 수는 모두 1000입니다. 중첩 루프는 30만 번 비교했지만 해시 조인은 1000번 탐사로 끝납니다.

### 5-3. SQLite의 선택

```bash
python3 - <<'PY'
import sqlite3
db = sqlite3.connect(":memory:")
db.executescript("""
CREATE TABLE r(id INTEGER PRIMARY KEY, x TEXT);
CREATE TABLE s(rid INT, y TEXT);
""")
q = "SELECT * FROM r JOIN s ON r.id = s.rid"
print([row[3] for row in db.execute("EXPLAIN QUERY PLAN " + q)])
q2 = "SELECT * FROM s JOIN r ON r.x = s.y"
print([row[3] for row in db.execute("EXPLAIN QUERY PLAN " + q2)])
PY
```

예상 출력:

<!-- lab: expect -->
```text
['SCAN s', 'SEARCH r USING INTEGER PRIMARY KEY (rowid=?)']
['SCAN s', 'SEARCH r USING AUTOMATIC COVERING INDEX (x=?)']
```

SQLite는 해시 조인이 없습니다. 기본 키가 있으면 인덱스 중첩 루프를, 없으면 **조인 중에 임시 자동 인덱스**를 만들어 씁니다(SQL Server의 spool과 같은 생각).

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| 비용 모델 단순화 | 강의 공식은 I/O만 셈. CPU·출력 기록 비용은 무시 |
| 해시 조인 | 등호 조인만. 범위 조건(theta join)은 중첩 루프 계열 |
| 쏠림 | 같은 키가 매우 많으면 파티션이 안 나뉨 → 블록 중첩 루프로 후퇴 |
| 해시 테이블 크기 추정 | 어렵고 틀리기 쉬워 넉넉히 잡음 |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| PostgreSQL 계획에 Nested Loop인데 매우 느림 | 바깥 행 수를 과소 추정(11강) | ANALYZE, 통계 확장, 조인 순서 확인 |
| `Hash Batches: 8` | 해시 테이블이 work_mem을 넘어 디스크 분할 | work_mem 조정 |
| MySQL에서 정렬-병합을 기대 | MySQL에는 없음 | 해시 조인 또는 인덱스 |

## 8. 확인 문제

1. 블록 중첩 루프에서 버퍼 B개 중 R 블록에 B−2개만 쓰는 이유는?

<details><summary>답</summary>
1개는 S 페이지를 읽는 입력 버퍼, 1개는 결과를 내보내는 출력 버퍼로 써야 하기 때문입니다.
</details>

2. Grace 해시 조인 비용이 3(M+N)인 이유는?

<details><summary>답</summary>
분할 단계에서 양쪽을 한 번 읽고(M+N) 파티션으로 한 번 씁니다(M+N). 조인 단계에서 파티션을 한 번 더 읽습니다(M+N). 합쳐 3(M+N)입니다.
</details>

3. 정렬-병합 조인이 해시 조인보다 나은 상황은?

<details><summary>답</summary>
입력이 이미 조인 키로 정렬되어 있거나(클러스터드 인덱스), 결과를 조인 키로 정렬해 내보내야 할 때(ORDER BY가 조인 키)입니다.
</details>
