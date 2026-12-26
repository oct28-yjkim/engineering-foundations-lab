# 06. B+트리와 인덱스 — 세상에서 가장 좋은 자료구조

[학습 순서](../learning-path.md) · [← 05 해시 테이블](05-hash-tables.md) · [다음: 07 인덱스 동시성 →](07-index-concurrency.md)

[용어 사전](../glossary.md#06-b트리와-인덱스) · 원 강의 [#08 B+Trees](https://www.youtube.com/watch?v=u7ii_Lvm9rM) · [#09 Vector Indexes + Inverted Indexes + Skip Lists + Bloom Filters](https://www.youtube.com/watch?v=PjST2n7abAY) · 노트 [08-indexes1.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/08-indexes1.pdf) · [09-indexes2.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/09-indexes2.pdf)

특정 날짜의 첫 주문을 찾은 다음, 그 주의 주문을 순서대로 읽고 싶습니다. **B+트리**는 위에서 아래로 내려가 첫 위치를 찾고, 맨 아래에서 옆으로 연결된 페이지를 따라 나머지를 읽습니다.

이 강의를 마치면:

- B+트리의 노드 규칙(최소 절반)과 삽입 시 분할이 위로 번지는 과정을 추적합니다.
- 클러스터드 인덱스, 복합 키 접두사 조회, 커버링 인덱스를 설명합니다.
- 블룸 필터·트라이·역인덱스·벡터 인덱스가 각각 어떤 질문을 위한 것인지 고릅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| B+트리 | 사전의 인덱스 탭 | 위쪽 노드에서 찾을 범위를 좁히고, 맨 아래에서 키 순서로 연결된 노드를 읽는 인덱스 |
| 팬아웃 | 갈림길 수 | 노드 하나의 자식 수. 8KB 페이지면 수백 |
| 분할 | 꽉 찬 서랍을 둘로 | 노드가 넘치면 반으로 나누고 구분 키를 부모로 |
| 병합 | 빈 서랍 합치기 | 절반 미만이면 이웃에서 빌리거나 합침 |
| 클러스터드 인덱스 | 이름순으로 꽂은 책장 | 테이블 자체가 인덱스 순서로 정렬(MySQL InnoDB) |
| 커버링 인덱스 | 인덱스만 보고 답하기 | 필요한 열이 인덱스에 다 있어 테이블을 안 봄 |
| 블룸 필터 | 출입 명부 대충 보기 | "확실히 없음" 또는 "아마 있음". 거짓 음성 없음 |
| 트라이 | 글자별 갈림길 | 키의 앞부분을 공유하는 트리. 모양이 삽입 순서와 무관 |
| 역인덱스 | 책 뒤 찾아보기 | 단어 → 그 단어가 나오는 문서 목록 |
| 벡터 인덱스 | 비슷한 사진 찾기 | 임베딩 근사 최근접 검색(HNSW, IVF) |

## 2. 구조

**그림 6-1. 논리 구조: B+트리 노드와 형제 포인터**

```mermaid
flowchart TB
    R["루트 N3: 30 | 50 | 70"]
    R --> L1["리프 N1: 10 20 25"]
    R --> L2["리프 N2: 30 35 40"]
    R --> L3["리프 N4: 50 60"]
    R --> L4["리프 N5: 70 80"]
    L1 -- "형제 포인터" --> L2
    L2 --> L3
    L3 --> L4
```

**그림 6-2. 물리 구조: 노드 하나 = 페이지 하나**

```mermaid
flowchart TB
    subgraph BP["버퍼 풀"]
        RF["frame: 루트 페이지 N3"]
        LF["frame: 리프 페이지 N2"]
    end
    subgraph LEAF["리프 페이지 N2 내부"]
        HD["헤더<br/>키 수 · 형제 page_id"]
        KS["키 배열 30 35 40"]
        VS["값 배열<br/>레코드 ID 또는 튜플"]
    end
    RF -- "자식 page_id로 이동" --> LF
    LF -.-> LEAF
    DF[("인덱스 파일<br/>페이지 0, 1, 2 …")] -- "없으면 읽어 옴" --> BP
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class RF,LF,HD,KS,VS store
```

규칙: M-way 트리에서 루트를 뺀 모든 노드는 키를 ⌈M/2⌉−1개 이상 M−1개 이하로 가집니다. 내부 노드의 키는 구분자일 뿐이라 삭제된 키가 내부 노드에 남아 있어도 괜찮습니다. 리프 값은 record ID(PostgreSQL), 튜플 자체(InnoDB 클러스터드), 또는 기본 키(InnoDB 보조 인덱스)입니다.

## 3. 동작 흐름: 삽입이 루트까지 번지는 경우

**그림 6-3. 동작 흐름: 삽입이 루트까지 번지는 경우**

```mermaid
sequenceDiagram
    autonumber
    participant I as 삽입 40
    participant L as 리프 [10 20 30]
    participant P as 부모(없음)
    I->>L: 리프에 넣으면 키 4개 > 최대 3
    L->>L: 반으로 분할 [10 20] | [30 40]
    L->>P: 오른쪽 첫 키 30을 "복사"해서 올림(리프 분할)
    P->>P: 부모가 없으니 새 루트 생성 → 높이 +1
    Note over P: 내부 노드가 넘치면 가운데 키를 "밀어" 올림(복사 아님)
```

## 4. 기능 한눈에

| 주제 | 강의 포인트 |
| --- | --- |
| 역사 | Bayer·McCreight(보잉) 1970년경, Comer "The Ubiquitous B-Tree"(1979), Lehman·Yao의 B-link tree(1981, CMU). PostgreSQL nbtree가 Lehman·Yao 구현이라고 [README](https://github.com/postgres/postgres/blob/master/src/backend/access/nbtree/README)에 명시 |
| B-tree vs B+tree | B-tree는 값이 내부 노드에도(공간 효율, 깊이 우선이라 임의 I/O), B+tree는 리프에만(순차 스캔, 동시성 유리) |
| 복합 키 (a,b,c) | 전체 키, 접두사(a만) 가능. b만이면 skip scan(Oracle, PostgreSQL 18) |
| 중복 키 | 숨은 record ID를 키에 붙여 유일하게(PostgreSQL) |
| 비클러스터 인덱스 | 결과 record ID를 페이지 순으로 정렬해 한 번씩만 읽기 → PostgreSQL bitmap heap scan |
| 노드 내 탐색 | 선형, SIMD, 이진, 보간(조밀할 때만) |
| 가변 길이 키 | 노드 안 슬롯 배열(표준), 접두사 압축 |
| 쓰기 최적화 | B^ε-tree(노드마다 수정 로그 버퍼, TokuDB·SplinterDB) |
| 블룸 필터 | 삽입·조회만. 카운팅 블룸(삭제 가능), 쿠쿠 필터, SuRF(범위) |
| 스킵 리스트 | 동전 던지기로 레벨, 기대 O(log n). RocksDB·SingleStore MemTable |
| 트라이·ART | DuckDB·HyPer의 ART, 긴 키 점 조회에 강함. 범위 스캔은 B+트리 |
| 역인덱스 | Lucene(FST 사전 + posting list), PostgreSQL GIN, pg_trgm |
| 벡터 | IVF(k-means 중심별 목록), HNSW(스킵 리스트 닮은 계층 그래프). pgvector |
| 부분·포함 인덱스 | `WHERE` 부분 인덱스, `INCLUDE`로 커버링 → index-only scan(PostgreSQL; MySQL은 INCLUDE 없음) |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　키 삽입 순서와 노드 용량 → 분할 시점과 트리 높이

1. **Skydive에 요청** “이 실습에서 ‘키 삽입 순서와 노드 용량’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘5-1. 삽입·분할·검색·범위’입니다.
3. **결과 확인** **분할 시점과 트리 높이**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 리프 분할과 내부 노드 분할에서 위로 올라가는 키의 처리 방식이 다른 이유는?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 삽입·분할·검색·범위

```bash
source databases/db-internals/labs/env.sh
dbi btree --order 4 --keys "10 20 30 40 50 60 70 80 25 35" --find 35 --range 20 55
```

예상 출력:

<!-- lab: expect -->
```text
차수 4(노드당 키 최대 3개), 삽입 순서 [10, 20, 30, 40, 50, 60, 70, 80, 25, 35]
  40 삽입: 리프 N1 분할 -> [10, 20] | [30, 40], 30 복사해 위로
  루트 분할 -> 새 루트 N3, 트리 높이 +1
  60 삽입: 리프 N2 분할 -> [30, 40] | [50, 60], 50 복사해 위로
  80 삽입: 리프 N4 분할 -> [50, 60] | [70, 80], 70 복사해 위로

[트리]
  깊이 0: N3[30, 50, 70]
  깊이 1: N1[10, 20, 25]  N2[30, 35, 40]  N4[50, 60]  N5[70, 80]

[검색 35] 있음: N3[30, 50, 70] -> leaf N2[30, 35, 40]
[범위 20..55] [20, 25, 30, 35, 40, 50]  (리프 3개를 형제 포인터로 이동)
```

범위 조회는 루트에서 20이 있을 리프까지 한 번 내려간 뒤, 형제 포인터로 옆으로만 이동합니다. 위로 다시 올라가지 않습니다.

### 5-2. 실제 크기 감각

```bash
source databases/db-internals/labs/env.sh
dbi fanout --page 8192 --entry 16
```

예상 출력:

<!-- lab: expect -->
```text
페이지 8192B / 항목 16B = 팬아웃 약 512
  높이 1: 최대 512개 키 -> 검색에 페이지 1번(루트·내부는 보통 버퍼 풀에 상주)
  높이 2: 최대 262,144개 키 -> 검색에 페이지 2번(루트·내부는 보통 버퍼 풀에 상주)
  높이 3: 최대 134,217,728개 키 -> 검색에 페이지 3번(루트·내부는 보통 버퍼 풀에 상주)
  높이 4: 최대 68,719,476,736개 키 -> 검색에 페이지 4번(루트·내부는 보통 버퍼 풀에 상주)
```

높이 3이면 1억 개 키를 페이지 3번 읽고 찾습니다. 루트와 내부 노드는 보통 버퍼 풀에 있으므로 실제 디스크 I/O는 1번 정도입니다.

### 5-3. 블룸 필터 거짓 양성

```bash
python3 - <<'PY'
import sys; sys.path.insert(0, "databases/db-internals/labs")
from minidb.storage import Bloom
b = Bloom(m=64, k=3)
members = [f"user{i}" for i in range(10)]
for m in members: b.add(m)
others = [f"guest{i}" for i in range(1000)]
fp = sum(b.may_contain(o) for o in others)
print("넣은 키는 모두 '아마 있음':", all(b.may_contain(m) for m in members))
print(f"넣지 않은 키 1000개 중 거짓 양성 {fp}개 ({fp/10:.1f}%)")
print("이론값 (1-e^(-kn/m))^k =", round((1 - 2.718281828 ** (-3 * 10 / 64)) ** 3 * 100, 1), "%")
PY
```

예상 출력:

<!-- lab: expect -->
```text
넣은 키는 모두 '아마 있음': True
넣지 않은 키 1000개 중 거짓 양성 66개 (6.6%)
이론값 (1-e^(-kn/m))^k = 5.2 %
```

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| 쓰기 비용 | 인덱스마다 삽입·갱신 시 함께 고쳐야 함. 인덱스가 많을수록 쓰기가 느림 |
| 점유율 | 절반 규칙을 지키면 평균 약 69% 채움 |
| 병합 지연 | 실제 시스템은 삭제 시 즉시 병합하지 않고 약간의 불균형을 허용 |
| 함수 적용 | `WHERE val + 0 = ...`처럼 열에 식을 걸면 인덱스를 못 씀(11강 데모) |
| 블룸 필터 | 삭제 불가(카운팅 블룸 제외), 크기를 미리 정해야 함 |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| (a, b) 인덱스가 있는데 `WHERE b = 1`이 느림 | 접두사가 아님 | (b) 인덱스 추가, 또는 skip scan 지원 버전 |
| MySQL 보조 인덱스 조회가 두 번 탐색 | 보조 인덱스 리프에 기본 키가 들어 있음 | 커버링 인덱스로 설계 |
| `LIKE '%Pavlo%'`가 느림 | B+트리는 앞부분이 고정되어야 사용 가능 | 역인덱스(GIN, pg_trgm) |
| PostgreSQL CLUSTER 효과가 사라짐 | CLUSTER는 1회성 정렬, 이후 유지 안 함 | 주기적 재실행 또는 클러스터드 저장 엔진 |

## 8. 확인 문제

1. 리프 분할과 내부 노드 분할에서 위로 올라가는 키의 처리 방식이 다른 이유는?

<details><summary>답</summary>
리프는 모든 키를 가지고 있어야 하므로 구분 키를 복사해서 올립니다. 내부 노드의 키는 이정표일 뿐이라 가운데 키를 밀어 올려도 정보가 사라지지 않습니다.
</details>

2. 해시 인덱스 대신 B+트리가 기본 인덱스가 된 이유 두 가지는?

<details><summary>답</summary>
범위 조회(정렬된 리프 스캔)와 복합 키의 접두사 조회가 가능하기 때문입니다. 해시는 등호 조회만, 키 전체가 있어야만 됩니다.
</details>

3. 블룸 필터를 LSM 읽기 경로에 두면 무엇을 아끼나요?

<details><summary>답</summary>
키가 없는 SSTable을 디스크에서 읽어 이진 탐색하는 일을 건너뜁니다. "확실히 없음"이면 그 파일을 열지 않아도 됩니다.
</details>
