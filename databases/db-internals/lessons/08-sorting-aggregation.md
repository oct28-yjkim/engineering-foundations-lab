# 08. 정렬과 집계 — 메모리보다 큰 데이터를 정렬하는 법

[학습 순서](../learning-path.md) · [← 07 인덱스 동시성](07-index-concurrency.md) · [다음: 09 조인 알고리즘 →](09-joins.md)

[용어 사전](../glossary.md#08-정렬과-집계) · 원 강의 [#11 Sorting & Aggregation](https://www.youtube.com/watch?v=LzyKTpeIgts) · 노트 [11-sorting.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/11-sorting.pdf)

가장 비싼 주문 몇 건만 필요하다면 현재 상위권인 주문만 기억해도 됩니다. 모든 주문을 순서대로 보여 줘야 하고 메모리가 부족하다면, 일부씩 정렬해 디스크에 쓴 뒤 합칩니다. 두 방식의 차이를 보고 같은 값끼리 묶는 집계에도 적용해 봅니다.

이 강의를 마치면:

- 외부 병합 정렬의 패스 수와 I/O를 공식으로 계산합니다.
- top-N 힙 정렬이 데이터를 한 번만 읽는 이유를 설명합니다.
- 외부 해시 집계의 두 단계(분할, 재해시)를 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| run | 정리된 묶음 | 한 번에 정렬해 둔 데이터 묶음. 정렬이 끝난 여러 묶음을 나중에 하나로 합칩니다. |
| 패스 | 한 바퀴 | 데이터 전체를 한 번 읽고 쓰기 |
| 외부 병합 정렬 | 카드 묶음을 나눠 정렬 후 합치기 | 패스 0에서 B페이지씩 정렬, 이후 (B−1)개씩 병합 |
| 이중 버퍼링 | 한 손으로 읽는 동안 다른 손으로 다음 장 넘기기 | 버퍼 절반으로 처리, 나머지로 다음 데이터 미리 읽기 |
| top-N 힙 | 상위 4명만 기억하는 명단 | 크기 N 힙만 유지하며 한 번 스캔 |
| 이른 실체화 | 카드에 정보 다 적기 | 정렬 값으로 튜플 전체(행 저장) |
| 늦은 실체화 | 카드에 주소만 | 정렬 값으로 record ID(열 저장) |
| 외부 해시 집계 | 우편번호별로 먼저 나눈 뒤 집계 | h1으로 파티션을 디스크에, 파티션마다 h2로 메모리 해시 테이블 |

## 2. 구조: 외부 병합 정렬 (N=108, B=5)

**그림 8-1. 논리 구조: 외부 병합 정렬의 패스 (N=108, B=5)**

```mermaid
flowchart LR
    IN[("입력 108페이지")] --> P0["패스 0<br/>5페이지씩 정렬<br/>run 22개"]
    P0 --> P1["패스 1<br/>4개씩 병합<br/>run 6개"]
    P1 --> P2["패스 2<br/>run 2개"]
    P2 --> P3["패스 3<br/>run 1개 = 정렬 완료"]
```

**그림 8-2. 물리 구조: 버퍼 5페이지와 디스크의 run 파일**

```mermaid
flowchart TB
    subgraph MEM["메모리 버퍼 B = 5페이지"]
        I1["입력 버퍼 1"]
        I2["입력 버퍼 2"]
        I3["입력 버퍼 3"]
        I4["입력 버퍼 4"]
        O["출력 버퍼 1"]
    end
    subgraph DISK["디스크"]
        R1[("run 1")]
        R2[("run 2")]
        R3[("run 3")]
        R4[("run 4")]
        NR[("새 run")]
    end
    R1 --> I1
    R2 --> I2
    R3 --> I3
    R4 --> I4
    I1 --> O
    I2 --> O
    I3 --> O
    I4 --> O
    O -- "차면 기록" --> NR
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class I1,I2,I3,I4,O proc
    class R1,R2,R3,R4,NR store
```

병합할 때 버퍼 B개 중 1개는 출력용이라 B−1개 run을 동시에 합칩니다. 패스 수 = 1 + ⌈log<sub>B−1</sub>⌈N/B⌉⌉, 총 I/O = 2N × 패스 수.

## 3. 동작 흐름: 외부 해시 집계

**그림 8-3. 동작 흐름: 외부 해시 집계**

```mermaid
sequenceDiagram
    autonumber
    participant S as 스캔
    participant P as 1단계 분할(h1)
    participant D as 디스크 파티션 B-1개
    participant H as 2단계 재해시(h2)
    participant O as 출력
    S->>P: SELECT cid, AVG(gpa) ... GROUP BY cid
    P->>D: h1(cid) mod (B-1) 파티션에 기록, 가득 찬 페이지는 디스크로
    loop 파티션마다
        D->>H: 파티션 하나를 읽어 메모리 해시 테이블(h2)
        H->>H: cid별 (합계, 개수) 누적
        H->>O: AVG = 합계/개수 출력
    end
    Note over P,H: 같은 cid는 반드시 같은 파티션 → 파티션끼리 독립
```

h2는 h1과 달라야 합니다. 같은 함수면 한 파티션 안의 키가 모두 같은 버킷으로 몰립니다.

## 4. 기능 한눈에

| 주제 | 강의 포인트 |
| --- | --- |
| 정렬이 필요한 곳 | ORDER BY, DISTINCT, 정렬-병합 조인, B+트리 일괄 구축 |
| 메모리 내 정렬 | quicksort, Timsort(파이썬은 3.11부터 Powersort 병합 규칙) |
| top-N | `ORDER BY sid FETCH FIRST 4 ROWS WITH TIES`: 힙 크기 4, 동점이면 힙 확장 |
| 작업 메모리 | PostgreSQL work_mem은 연산자당 고정. 상용 DB는 유연하게 빌려 씀 |
| 이중 버퍼링 | I/O 대기를 숨김. 대신 run이 작아짐. SSD는 큐 깊이가 커야 빠름 |
| 비교 최적화 | 타입별 비교 함수 특화(PostgreSQL은 Perl 스크립트로 생성), 문자열 접두사 먼저 비교, 키 정규화(DuckDB) |
| 인덱스로 정렬 | 클러스터드 B+트리면 리프 스캔이 곧 정렬. 비클러스터면 튜플마다 임의 I/O라 나쁨 |
| 정렬 vs 해시 집계 | 1970년대부터 논쟁. 지금은 해시가 보통 우세, 단 ORDER BY가 있으면 정렬에 편승 |
| 정렬 집계 | 정렬 후 "직전 키와 같은가"만 보면 중복 제거·그룹 경계 판단 |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　정렬용 메모리와 입력 크기 → 중간 파일 수와 최종 집계

1. **Skydive에 요청** “이 실습에서 ‘정렬용 메모리와 입력 크기’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘5-1. 패스 수 계산’입니다.
3. **결과 확인** **중간 파일 수와 최종 집계**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** N=108, B=5에서 패스 0이 만든 run 22개는 각각 몇 페이지인가요?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 패스 수 계산

```bash
source databases/db-internals/labs/env.sh
dbi sort --pages 108 --buffers 5
dbi sort --pages 1000000 --buffers 100
```

예상 출력:

<!-- lab: expect -->
```text
N=108페이지, B=5버퍼
  패스 0: B페이지씩 읽어 정렬 -> 길이 5의 정렬 run 22개
  패스 1: 4개씩 병합(출력 버퍼 1개) -> run 6개
  패스 2: 4개씩 병합(출력 버퍼 1개) -> run 2개
  패스 3: 4개씩 병합(출력 버퍼 1개) -> run 1개
  총 패스 4, I/O = 2 x N x 패스 = 864
  공식 확인: 1 + ceil(log_4(22)) = 4
N=1000000페이지, B=100버퍼
  패스 0: B페이지씩 읽어 정렬 -> 길이 100의 정렬 run 10000개
  패스 1: 99개씩 병합(출력 버퍼 1개) -> run 102개
  패스 2: 99개씩 병합(출력 버퍼 1개) -> run 2개
  패스 3: 99개씩 병합(출력 버퍼 1개) -> run 1개
  총 패스 4, I/O = 2 x N x 패스 = 8,000,000
  공식 확인: 1 + ceil(log_99(10000)) = 4
```

버퍼를 20배 늘리면 패스 수가 극적으로 줄어듭니다. 100만 페이지(8KB면 약 8GB)도 버퍼 100개(800KB)로 4패스에 끝납니다. 패스 수는 로그로만 늘어납니다.

### 5-2. top-N 힙

```bash
python3 - <<'PY'
import heapq
data = [3, 4, 6, 2, 9, 1, 4, 8]
heap = []                       # 최대 4개만 유지(작은 값 4개를 원하므로 음수로 최대 힙)
for v in data:
    if len(heap) < 4:
        heapq.heappush(heap, -v); act = "추가"
    elif v < -heap[0]:
        out = -heapq.heapreplace(heap, -v); act = f"추가, {out} 밀려남"
    else:
        act = "건너뜀"
    print(f"{v}: {act:12} 힙={sorted(-x for x in heap)}")
print("ORDER BY v LIMIT 4 =", sorted(-x for x in heap), "(데이터는 한 번만 읽음)")
PY
```

예상 출력:

<!-- lab: expect -->
```text
3: 추가           힙=[3]
4: 추가           힙=[3, 4]
6: 추가           힙=[3, 4, 6]
2: 추가           힙=[2, 3, 4, 6]
9: 건너뜀          힙=[2, 3, 4, 6]
1: 추가, 6 밀려남    힙=[1, 2, 3, 4]
4: 건너뜀          힙=[1, 2, 3, 4]
8: 건너뜀          힙=[1, 2, 3, 4]
ORDER BY v LIMIT 4 = [1, 2, 3, 4] (데이터는 한 번만 읽음)
```

강의 예제처럼 `WITH TIES`면 4번째 값과 같은 값(4)이 들어올 때 힙을 늘려 둘 다 내보냅니다.

### 5-3. SQL에서 확인

```bash
python3 - <<'PY'
import sqlite3, random
random.seed(1)
db = sqlite3.connect(":memory:")
db.execute("CREATE TABLE enrolled(sid INT, cid TEXT, grade TEXT, gpa REAL)")
db.executemany("INSERT INTO enrolled VALUES (?,?,?,?)",
    [(i, random.choice(["15-445", "15-721", "15-826"]), random.choice("ABC"), round(random.uniform(2, 4), 2)) for i in range(200)])
print(db.execute("EXPLAIN QUERY PLAN SELECT DISTINCT cid FROM enrolled WHERE grade IN ('B','C') ORDER BY cid").fetchall())
for row in db.execute("SELECT cid, COUNT(*), ROUND(AVG(gpa), 2) FROM enrolled GROUP BY cid ORDER BY cid"):
    print(row)
PY
```

예상 출력:

<!-- lab: expect -->
```text
[(7, 0, 216, 'SCAN enrolled'), (12, 0, 0, 'USE TEMP B-TREE FOR DISTINCT')]
('15-445', 68, 3.03)
('15-721', 55, 2.98)
('15-826', 77, 2.97)
```

SQLite는 DISTINCT용 임시 B-tree 하나(`USE TEMP B-TREE FOR DISTINCT`)를 만들고, 그 정렬 순서를 ORDER BY에도 그대로 씁니다. 따로 정렬하는 단계가 없습니다.

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| 크기 추정 | 중간 결과 크기를 미리 몰라 메모리를 넉넉히 잡음 |
| 해시 집계 쏠림 | 한 키에 값이 몰리면 파티션 하나가 메모리를 넘음 |
| 정렬 안정성 | SQL은 ORDER BY 키가 같은 행 사이의 순서를 보장하지 않음 |
| 연구 주제 | DuckDB가 2025년에 정렬을 다시 작성했을 정도로 아직 개선 중 |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| PostgreSQL EXPLAIN ANALYZE에 `external merge Disk:` | work_mem 부족으로 외부 정렬 | 세션 단위로 work_mem 올리기 |
| `ORDER BY ... LIMIT 10`인데 전체 정렬? | top-N 최적화가 안 되는 형태(식, 함수) | `Sort Method: top-N heapsort` 확인 |
| GROUP BY 결과가 정렬되어 나오다 갑자기 안 됨 | 해시 집계로 바뀜 | 순서가 필요하면 반드시 ORDER BY |

## 8. 확인 문제

1. N=108, B=5에서 패스 0이 만든 run 22개는 각각 몇 페이지인가요?

<details><summary>답</summary>
21개는 5페이지, 마지막 1개는 3페이지입니다(108 = 5×21 + 3).
</details>

2. 외부 해시 집계에서 파티션끼리 독립적으로 처리해도 되는 이유는?

<details><summary>답</summary>
같은 키는 h1이 같으므로 반드시 같은 파티션에 들어갑니다. 다른 파티션에 같은 그룹의 일부가 있을 수 없습니다.
</details>

3. 열 저장 DB가 정렬할 때 늦은 실체화를 선호하는 이유는?

<details><summary>답</summary>
정렬에 필요한 키와 record ID만 옮기면 되어 데이터 이동량이 적기 때문입니다. 나머지 열은 최종 결과에서만 가져옵니다.
</details>
