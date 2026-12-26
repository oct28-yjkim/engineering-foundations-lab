# 10. 쿼리 실행 — 처리 모델, 접근 방법, 병렬 실행

[학습 순서](../learning-path.md) · [← 09 조인 알고리즘](09-joins.md) · [다음: 11 쿼리 최적화 →](11-query-optimization.md)

[용어 사전](../glossary.md#10-쿼리-실행) · 원 강의 [#13 Query Execution](https://www.youtube.com/watch?v=E-UUd6cB57w) · [#14 Parallel Query Execution](https://www.youtube.com/watch?v=Kzf1hGjtZOU) · 노트 [13-queryexecution1.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/13-queryexecution1.pdf) · [14-queryexecution2.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/14-queryexecution2.pdf)

조건에 맞는 행을 골라 합계를 낼 때, 한 행을 찾을 때마다 다음 단계로 넘길까요? 모두 모은 뒤 넘길까요? 여러 행을 한 묶음으로 넘기는 방법까지 비교해 함수 호출 횟수와 중간 결과가 차지하는 메모리의 차이를 봅니다.

이 강의를 마치면:

- 파이프라인과 파이프라인 브레이커를 쿼리 계획에서 찾습니다.
- 세 처리 모델과 pull/push 방향의 조합을 설명합니다.
- zone map, 멀티 인덱스 스캔, 핼러윈 문제, exchange 연산자 세 종류를 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 파이프라인 | 컨베이어 벨트 | 한 단계의 결과를 곧바로 다음 단계가 받아 처리하도록 연결한 연산의 흐름 |
| 파이프라인 브레이커 | 벨트 끝 창고 | 자식 입력을 다 받아야 출력 가능(해시 조인 build, 정렬) |
| 반복자 모델 | 한 개씩 건네기 | 연산자마다 `next()`가 튜플 하나를 반환 |
| 물질화 모델 | 상자째 건네기 | 연산자가 결과 전체를 한 번에 반환 |
| 벡터화 모델 | 쟁반으로 건네기 | `next()`가 튜플 배치(예: 1024개)를 반환 |
| pull / push | 손님이 가져감 / 직원이 갖다줌 | 위에서 `next()`로 당김 / 아래에서 결과를 위로 밀어냄 |
| zone map | 상자 겉면의 최솟값·최댓값 라벨 | 블록별 통계로 볼 필요 없는 블록 건너뛰기 |
| exchange | 분배기·합류기 | 병렬 스트림을 모으거나(Gather) 나누거나(Distribute) 재분배(Repartition) |

## 2. 구조: 쿼리 계획과 파이프라인

**그림 10-1. 논리 구조: 쿼리 계획과 파이프라인**

```mermaid
flowchart BT
    SR["scan R"] --> F1["filter"]
    F1 --> BUILD["hash join build<br/>(파이프라인 브레이커)"]
    SS["scan S"] --> F2["filter S.value > 100"]
    F2 --> PROBE["hash join probe"]
    BUILD -. "해시 테이블" .-> PROBE
    PROBE --> PROJ["projection"]
    PROJ --> OUT["결과"]
```

**그림 10-2. 물리 구조: 병렬 실행 스레드와 공유 메모리**

```mermaid
flowchart TB
    subgraph NODE["DB 서버 한 대"]
        W1["워커 1 (코어 1)"]
        W2["워커 2 (코어 2)"]
        W3["워커 3 (코어 3)"]
        MEM[("공유 메모리<br/>해시 테이블 · exchange 버퍼")]
        BP[("버퍼 풀<br/>테이블 페이지")]
    end
    BP -- "조각 나눠 읽기" --> W1
    BP --> W2
    BP --> W3
    W1 --> MEM
    W2 --> MEM
    W3 --> MEM
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class W1,W2,W3 proc
    class MEM,BP store
```

파이프라인 1: scan R → filter → build. 파이프라인 2: scan S → filter → probe → projection. 파이프라인 2는 1이 끝나야 시작합니다.

## 3. 동작 흐름: 반복자 모델 vs 병렬 실행

**그림 10-3. 동작 흐름: 반복자 모델의 next() 호출**

```mermaid
sequenceDiagram
    autonumber
    participant P as projection
    participant J as hash join
    participant L as scan R
    participant R as scan S
    P->>J: next()
    loop R이 끝날 때까지
        J->>L: next()
        L-->>J: 튜플 하나 → 해시 테이블에 넣음
    end
    J->>R: next()
    R-->>J: 튜플 하나 → 탐사, 일치하면
    J-->>P: 결과 튜플 하나
```

**그림 10-4. 논리 구조: 조각·exchange·공유 해시 테이블로 나눈 병렬 실행**

```mermaid
flowchart LR
    A1["A 조각1 → filter → build"] --> EX1["exchange<br/>(배리어)"]
    A2["A 조각2 → filter → build"] --> EX1
    A3["A 조각3 → filter → build"] --> EX1
    EX1 --> HT["공유 해시 테이블"]
    B1["B 조각1 → filter → probe"] --> EX2["exchange<br/>Gather"]
    B2["B 조각2 → filter → probe"] --> EX2
    B3["B 조각3 → filter → probe"] --> EX2
    HT -.-> B1
    HT -.-> B2
    HT -.-> B3
    EX2 --> OUT["결과"]
```

## 4. 기능 한눈에

| 주제 | 강의 포인트 |
| --- | --- |
| 반복자(Volcano, Graefe 1990) | PostgreSQL·MySQL·SQLite·BusTub. 단순, `LIMIT` 쉬움. 단점: 튜플마다 함수 호출 |
| 물질화 | MonetDB. 연산자 융합(scan에 filter 합치기) 필수. OLTP·인메모리에 좋고 큰 중간 결과에서 무너짐 |
| 벡터화(Boncz 2005, MonetDB/X100 → VectorWise) | 현대 OLAP 전부. SIMD, 분기 적은 루프 |
| push | HyPer·Umbra, DuckDB(pull로 시작해 push로 전환), ClickHouse, Snowflake |
| 접근 방법 | 순차 스캔, 인덱스 스캔, 멀티 인덱스 스캔(PostgreSQL bitmap scan, MySQL index merge) |
| 순차 스캔 최적화 | 프리페치·스캔 공유, 버퍼 풀 우회, 병렬화, zone map, 늦은 실체화, 벡터화, 코드 특화 |
| 핼러윈 문제(System R 1976) | `UPDATE ... salary+100 WHERE salary < 1100`을 salary 인덱스로 스캔하면 갱신된 행을 또 만남 → 수정한 record ID 추적 |
| 식 평가 | 식 트리 순회는 느림 → 평탄화, JIT. 상수 접기, 공통 부분식 제거 |
| PostgreSQL JIT 데모 | 5천만 행 집계 jit=off 약 4초 → jit=on 약 2.7초. DuckDB 단일 스레드는 1초 미만(JIT 없이 push·열·벡터화) |
| 프로세스 모델 | 워커당 프로세스(PostgreSQL), 워커당 스레드(현대 표준), 임베디드(SQLite, RocksDB) |
| 쿼리 간 병렬 | MySQL은 쿼리 하나를 코어 하나로. PostgreSQL은 쿼리 간 + 쿼리 내 |
| 쿼리 내 병렬 | 수평(같은 연산자 여러 인스턴스, 가장 흔함), 수직(파이프라인), 부시(둘 다) |
| I/O 병렬 | RAID 0(스트라이핑) vs RAID 1(미러링), PostgreSQL tablespace |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　한 번에 처리하는 행 수 → 함수 호출 수와 합계

1. **Skydive에 요청** “이 실습에서 ‘한 번에 처리하는 행 수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘5-1. 함수 호출 수 비교’입니다.
3. **결과 확인** **함수 호출 수와 합계**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 해시 조인에서 파이프라인 브레이커는 어느 쪽이고, 왜인가요?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 함수 호출 수 비교

```bash
source databases/db-internals/labs/env.sh
dbi model --rows 100000 --batch 1024
```

예상 출력:

<!-- lab: expect -->
```text
SELECT SUM(v) FROM t WHERE v % 10 = 0, 행 100,000개
  반복자(Volcano) 모델: 연산자 next() 호출 210,000회, 결과 499950000
  벡터화 모델(배치 1024): next() 호출 294회, 결과 499950000
  물질화(materialization) 모델: 연산자마다 결과 전체를 한 번에 넘김 -> 호출은 연산자 수만큼, 대신 중간 결과 메모리 큼
```

같은 결과를 내는데 `next()` 호출이 21만 번에서 294번으로 줄었습니다. 호출 하나하나가 가상 함수 호출과 분기라서, 벡터화는 CPU 캐시와 분기 예측에 훨씬 유리합니다.

### 5-2. zone map으로 블록 건너뛰기

```bash
python3 - <<'PY'
import random
random.seed(5)
blocks = []
for b in range(10):                       # 시간순으로 쌓인 데이터: 블록마다 값 범위가 다름
    vals = [b * 100 + random.randint(0, 99) for _ in range(1000)]
    blocks.append((min(vals), max(vals), vals))
q = 600
read = [i for i, (lo, hi, _) in enumerate(blocks) if hi > q]
hits = sum(v > q for i in read for v in blocks[i][2])
print(f"WHERE val > {q}: 블록 10개 중 zone map(max > {q})을 통과한 블록 {len(read)}개만 읽음 -> {read}")
print(f"결과 {hits}행. 나머지 {10 - len(read)}개 블록은 열지도 않음")
PY
```

예상 출력:

<!-- lab: expect -->
```text
WHERE val > 600: 블록 10개 중 zone map(max > 600)을 통과한 블록 4개만 읽음 -> [6, 7, 8, 9]
결과 3989행. 나머지 6개 블록은 열지도 않음
```

### 5-3. 핼러윈 문제 재현

```bash
python3 - <<'PY'
import bisect
salaries = {"a": 900, "b": 1000, "c": 1050}
index = sorted((s, n) for n, s in salaries.items())   # salary 인덱스(정렬된 목록)
i, updates = 0, []
while i < len(index):                                  # 인덱스를 순서대로 스캔하며 갱신
    s, n = index[i]
    if s < 1100:
        index.pop(i)
        bisect.insort(index, (s + 100, n))             # 갱신된 값이 인덱스 뒤쪽으로 이동
        salaries[n] = s + 100
        updates.append(n)
        continue                                       # 같은 위치를 다시 봄
    i += 1
print("순진한 갱신 횟수:", updates)
print("결과:", salaries, " <- 한 번씩만 +100 되어야 하는데 여러 번 올라감")
PY
```

예상 출력:

<!-- lab: expect -->
```text
순진한 갱신 횟수: ['a', 'a', 'b', 'c']
결과: {'a': 1100, 'b': 1100, 'c': 1150}  <- 한 번씩만 +100 되어야 하는데 여러 번 올라감
```

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| 한 엔진 한 모델 | 처리 모델을 섞으면 유지보수 지옥. Oracle·SQL Server는 행 엔진과 별도 열 엔진 |
| 반복자 모델 | 튜플당 호출 비용 때문에 대규모 스캔에 불리 |
| 프로세스 모델 | 프로세스 간 공유 메모리·IPC 비용. PostgreSQL은 스레드 전환 논의 중 |
| 병렬 쿼리 | 작은 쿼리는 병렬화 오버헤드가 더 큼 |
| 결과 캐시 | PostgreSQL 물질화 뷰는 수동 REFRESH, 증분 유지 없음 |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| PostgreSQL에서 병렬 워커가 안 뜸 | 테이블이 작거나 max_parallel_workers_per_gather=0 | EXPLAIN에서 Gather 노드 확인 |
| JIT 켰더니 짧은 쿼리가 더 느림 | 컴파일 시간 오버헤드(데모에서 약 0.38초) | jit_above_cost 조정 |
| 같은 쿼리가 DuckDB에서 훨씬 빠름 | 열 저장 + 벡터화 + push | 분석 쿼리는 OLAP 엔진으로([DuckDB 코스](../../duckdb/README.md)) |

## 8. 확인 문제

1. 해시 조인에서 파이프라인 브레이커는 어느 쪽이고, 왜인가요?

<details><summary>답</summary>
build 쪽입니다. 해시 테이블을 다 만들어야 probe 쪽 튜플이 일치 여부를 판단할 수 있으므로, build 입력을 모두 받기 전에는 결과를 낼 수 없습니다.
</details>

2. 벡터화 모델이 반복자 모델보다 빠른 이유 두 가지는?

<details><summary>답</summary>
함수 호출 수가 배치 크기만큼 줄고, 배치 안의 반복이 분기가 적은 타이트 루프라서 SIMD와 CPU 캐시를 잘 활용합니다.
</details>

3. 핼러윈 문제를 막는 방법은?

<details><summary>답</summary>
이번 쿼리에서 이미 수정한 record ID를 기록해 두고 다시 만나면 건너뜁니다. 또는 갱신 대상을 먼저 모두 모은 뒤(물질화) 갱신합니다.
</details>
