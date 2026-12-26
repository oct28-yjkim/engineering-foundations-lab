# 12. 동시성 제어 이론과 2PL — 동시에 실행해도 혼자 실행한 것처럼

[학습 순서](../learning-path.md) · [← 11 쿼리 최적화](11-query-optimization.md) · [다음: 13 낙관적 제어와 MVCC →](13-occ-mvcc.md)

[용어 사전](../glossary.md#12-동시성-제어와-2pl) · 원 강의 [#17 Concurrency Control Theory](https://www.youtube.com/watch?v=tMFAgvDViAI) · [#18 Two-Phase Locking](https://www.youtube.com/watch?v=drStlhNbfHI) · 노트 [17-concurrencycontrol.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/17-concurrencycontrol.pdf) · [19-twophaselocking.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/19-twophaselocking.pdf)

두 사람이 동시에 같은 값을 고쳤습니다. 한 사람씩 차례로 처리해도 같은 결과가 나올 수 있을까요? **2단계 잠금(2PL)**은 먼저 필요한 잠금을 얻고, 잠금을 풀기 시작하면 새로 얻지 않는 규칙으로 작업 순서를 제어합니다.

이 강의를 마치면:

- ACID 네 글자를 예제로 설명합니다.
- 세 가지 충돌(R-W, W-R, W-W)과 이상 현상을 짝짓고, 선행 그래프로 충돌 직렬성을 판정합니다.
- 교착 탐지(대기 그래프)와 예방(wait-die, wound-wait), 의도 잠금을 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 트랜잭션 | 계좌 이체 한 건 | DB에 대한 읽기·쓰기의 묶음. 전부 되거나 전혀 안 됨 |
| 원자성(A) | 송금은 반쯤 되지 않음 | 한 작업에 속한 변경을 모두 반영하거나 모두 취소하는 성질. 변경 기록(WAL)이나 그림자 페이징으로 구현합니다. |
| 일관성(C) | 잔액은 음수가 아님 | 무결성 제약을 지킨 상태에서 다른 정합 상태로 |
| 격리성(I) | 칸막이 창구 | 다른 트랜잭션이 없는 것처럼 |
| 지속성(D) | 영수증 | 커밋되면 크래시 후에도 남음 |
| 스케줄 | 실행 순서표 | 여러 트랜잭션 연산의 섞인 순서 |
| 직렬 가능 | 줄 서서 한 명씩 한 것과 결과가 같음 | 어떤 직렬 스케줄과 동등 |
| 선행 그래프 | 누가 먼저여야 하나 화살표 | Ti의 연산이 Tj의 충돌 연산보다 먼저면 Ti→Tj |
| 2PL | 잠금 늘리기 → 줄이기 | 처음에는 잠금을 얻기만 하고, 하나라도 풀면 그 뒤로는 새 잠금을 얻지 않는 규칙 |
| 교착 | 외나무다리 두 사람 | 서로 상대의 잠금을 기다리는 순환 |
| 의도 잠금 | "안쪽 방 쓰는 중" 표지 | 테이블에 IS/IX를 걸어 하위 튜플 잠금을 알림 |

## 2. 구조: 잠금 관리자와 계층

**그림 12-1. 논리 구조: 잠금 관리자와 잠금 계층**

```mermaid
flowchart TB
    T1["T1"] -- "X(A) 요청" --> LM["잠금 관리자<br/>객체 → 보유자·대기 큐"]
    T2["T2"] -- "S(A) 요청 → 대기" --> LM
    LM --> WFG["대기 그래프<br/>주기적으로 순환 검사"]
    subgraph HIER["잠금 계층"]
        DB["DB"] --> TBL["테이블: IS / IX / SIX"]
        TBL --> PG["페이지"]
        PG --> TUP["튜플: S / X"]
    end
```

**그림 12-2. 물리 구조: 잠금 테이블이 메모리에 놓인 모습**

```mermaid
flowchart TB
    subgraph MEM["DBMS 공유 메모리"]
        HT["잠금 해시 테이블<br/>객체 ID → 잠금 항목"]
        E1["항목: 테이블 T<br/>보유 IX(T1) · 대기 없음"]
        E2["항목: 튜플 A<br/>보유 X(T1) · 대기 큐 S(T2)"]
        TX["트랜잭션 표<br/>T1·T2가 보유한 잠금 목록"]
    end
    HT --> E1
    HT --> E2
    TX -.-> E2
    DD["교착 탐지 스레드<br/>주기적으로 대기 그래프 검사"] --> TX
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class HT,E1,E2,TX store
    class DD ctrl
```

| 호환 | IS | IX | S | SIX | X |
| --- | --- | --- | --- | --- | --- |
| IS | O | O | O | O | X |
| IX | O | O | X | X | X |
| S | O | X | O | X | X |
| SIX | O | X | X | X | X |
| X | X | X | X | X | X |

## 3. 동작 흐름: 교착과 탐지

**그림 12-3. 동작 흐름: 교착과 탐지**

```mermaid
sequenceDiagram
    autonumber
    participant T1
    participant LM as 잠금 관리자
    participant T2
    T1->>LM: X(A) 획득
    T2->>LM: X(B) 획득
    T1->>LM: X(B) 요청 → T2가 보유, 대기(T1→T2)
    T2->>LM: X(A) 요청 → T1이 보유, 대기(T2→T1)
    LM->>LM: 대기 그래프 순환 발견
    LM->>T2: 희생자로 중단(가장 늦게 시작, 진행량 적음 등)
    LM->>T1: X(B) 승인 → 진행
```

## 4. 기능 한눈에

| 주제 | 강의 포인트 |
| --- | --- |
| 충돌 3종 | R-W: 반복 불가 읽기, W-R: 더티 읽기, W-W: 갱신 분실. 그 밖에 팬텀(13강), 쓰기 치우침(13강) |
| 포함 관계 | 직렬 ⊂ 충돌 직렬 가능 ⊂ 뷰 직렬 가능 ⊂ 전체. 뷰 직렬성은 구현한 시스템이 없음 |
| ACID 명명 | Härder·Reuter 1983 |
| 원자성 구현 | 로깅(평상시 빠르고 복구 느림) vs 그림자 페이징(반대) |
| 2PL(Gray 등 1976) | 충돌 직렬 가능 보장. 문제: 연쇄 중단(cascading abort) |
| 강한 엄격 2PL | 모든 잠금을 커밋·중단 때 해제. 연쇄 중단 없음, 되돌리기 쉬움. SQL에 UNLOCK이 없는 이유 |
| 교착 탐지 | 백그라운드로 대기 그래프 검사. 희생자: 나이, 진행량, 보유 잠금 수 |
| wait-die | "늙은이는 기다리고 젊은이는 죽는다". 요청자가 더 오래됐으면 대기 |
| wound-wait | "젊은이는 기다리고 늙은이는 상처 입힌다". 요청자가 더 오래됐으면 보유자를 중단 |
| 기아 방지 | 중단된 트랜잭션은 원래 타임스탬프로 재시작 → 결국 가장 오래된 것이 됨 |
| 잠금 단위 | 튜플·테이블 잠금이 흔함. SQLite는 쓰기 트랜잭션이 DB 전체 하나. 너무 많으면 상위로 승격(escalation) |
| SQL 힌트 | `SELECT ... FOR UPDATE`, PostgreSQL `FOR SHARE`, `SKIP LOCKED`(DB 기반 작업 큐) |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　트랜잭션의 읽기·쓰기 순서 → 충돌 관계와 잠금 대기

1. **Skydive에 요청** “이 실습에서 ‘트랜잭션의 읽기·쓰기 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘5-1. 선행 그래프로 판정’입니다.
3. **결과 확인** **충돌 관계와 잠금 대기**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** wait-die에서 젊은 트랜잭션이 늙은 트랜잭션의 잠금을 요청하면?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. 선행 그래프로 판정

```bash
source databases/db-internals/labs/env.sh
dbi serial --schedule "T1:R(A) T2:W(A) T2:R(B) T1:W(B)"
dbi serial --schedule "T1:R(A) T1:W(A) T2:R(A) T2:W(A) T1:R(B) T1:W(B) T2:R(B) T2:W(B)"
```

예상 출력:

<!-- lab: expect -->
```text
스케줄: T1:R(A) T2:W(A) T2:R(B) T1:W(B)
  충돌 T1:R(A) -> T2:W(A)  R-W(반복 불가 읽기)  => 간선 T1->T2
  충돌 T2:R(B) -> T1:W(B)  R-W(반복 불가 읽기)  => 간선 T2->T1
선행 그래프에 순환 T1 -> T2 -> T1 => 충돌 직렬 가능하지 않음
스케줄: T1:R(A) T1:W(A) T2:R(A) T2:W(A) T1:R(B) T1:W(B) T2:R(B) T2:W(B)
  충돌 T1:R(A) -> T2:W(A)  R-W(반복 불가 읽기)  => 간선 T1->T2
  충돌 T1:W(A) -> T2:R(A)  W-R(더티 읽기)  => 간선 T1->T2
  충돌 T1:W(A) -> T2:W(A)  W-W(갱신 분실)  => 간선 T1->T2
  충돌 T1:R(B) -> T2:W(B)  R-W(반복 불가 읽기)  => 간선 T1->T2
  충돌 T1:W(B) -> T2:R(B)  W-R(더티 읽기)  => 간선 T1->T2
  충돌 T1:W(B) -> T2:W(B)  W-W(갱신 분실)  => 간선 T1->T2
순환 없음 => 충돌 직렬 가능. 동등한 직렬 순서: T1 -> T2
```

두 번째 스케줄은 섞여 있지만 모든 충돌이 T1→T2 방향이라 "T1 다음 T2"와 결과가 같습니다.

### 5-2. 교착 탐지와 예방

```bash
source databases/db-internals/labs/env.sh
dbi 2pl --schedule "T1:W(A) T2:W(B) T1:W(B) T2:W(A)"
```

예상 출력:

<!-- lab: expect -->
```text
[detect] 시작 순서(우선순위) ['T1', 'T2']
  T1 X(A) 획득
  T2 X(B) 획득
  T1 X(B) 대기 <- T2가 보유
  T2 X(A) 대기 <- T1가 보유
    대기 그래프 순환 T2 -> T1 -> T2: 교착! 가장 늦게 시작한 T2 중단
  중단: ['T2']

[wait-die] 시작 순서(우선순위) ['T1', 'T2']
  T1 X(A) 획득
  T2 X(B) 획득
  T1(더 오래됨) X(B) -> T2를 기다림
  T2(더 젊음) X(A) -> 기다리지 않고 스스로 중단(die)
  중단: ['T2']

[wound-wait] 시작 순서(우선순위) ['T1', 'T2']
  T1 X(A) 획득
  T2 X(B) 획득
  T1(더 오래됨) X(B) -> T2를 중단시키고 락 뺏음(wound)
  중단: ['T2']
```

세 방식 모두 T2를 중단시켰지만 시점이 다릅니다. 탐지는 순환이 생긴 뒤에, wait-die는 T2가 요청한 순간에, wound-wait는 T1이 요청한 순간에 T2를 중단합니다.

### 5-3. SQLite의 데이터베이스 단위 잠금

```bash
python3 - <<'PY'
import sqlite3, tempfile, os
path = os.path.join(tempfile.mkdtemp(), "t.db")
a = sqlite3.connect(path, timeout=0, isolation_level=None)
b = sqlite3.connect(path, timeout=0, isolation_level=None)
a.execute("CREATE TABLE t(x)")
a.execute("BEGIN IMMEDIATE"); a.execute("INSERT INTO t VALUES (1)")
try:
    b.execute("BEGIN IMMEDIATE")
except sqlite3.OperationalError as e:
    print("두 번째 쓰기 트랜잭션:", e)
print("읽기는 가능:", b.execute("SELECT count(*) FROM t").fetchone())
a.execute("COMMIT")
b.execute("BEGIN IMMEDIATE"); print("첫 트랜잭션 커밋 후 두 번째 쓰기 시작 성공"); b.execute("COMMIT")
PY
```

예상 출력:

<!-- lab: expect -->
```text
두 번째 쓰기 트랜잭션: database is locked
읽기는 가능: (0,)
첫 트랜잭션 커밋 후 두 번째 쓰기 시작 성공
```

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| 2PL은 비관적 | 직렬 가능하지만 2PL이 허용하지 않는 스케줄도 있음 |
| 교착 탐지 주기 | 자주 하면 CPU, 드물게 하면 대기 시간 |
| 고정 크기 DB 가정 | 이번 강의는 삽입·삭제 없음. 팬텀은 13강 |
| 외부 효과 | DBMS는 자기가 관리하는 데이터만 되돌림. 보낸 이메일은 못 되돌림 |
| 기본 격리 수준 | 대부분 DB 기본은 직렬 가능이 아님(13강) |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| PostgreSQL `deadlock detected` | 두 트랜잭션이 반대 순서로 행을 잠금 | 항상 같은 순서(예: id 오름차순)로 갱신 |
| 잔액 갱신에서 값이 사라짐(갱신 분실) | 읽고-계산하고-쓰기 사이에 다른 쓰기 | `SELECT ... FOR UPDATE` 또는 `UPDATE ... SET x = x - 25` |
| 작업 큐 테이블에서 워커가 줄줄이 대기 | 같은 행을 잠그려 경합 | `FOR UPDATE SKIP LOCKED` |
| SQLite `database is locked` | 쓰기 트랜잭션은 한 번에 하나 | busy_timeout, 짧은 트랜잭션, WAL 모드 |

## 8. 확인 문제

1. 2PL이 연쇄 중단을 일으키는 예를 들고, 강한 엄격 2PL이 왜 이를 막는지 설명하세요.

<details><summary>답</summary>
T1이 A를 쓰고 X 잠금을 줄이기 단계에서 풀면, T2가 그 값을 읽습니다. 이후 T1이 중단되면 T2는 존재하지 않게 될 값을 읽었으므로 같이 중단돼야 합니다. 강한 엄격 2PL은 잠금을 커밋 때까지 안 풀어 T2가 미커밋 값을 읽을 수 없습니다.
</details>

2. wait-die에서 젊은 트랜잭션이 늙은 트랜잭션의 잠금을 요청하면?

<details><summary>답</summary>
기다리지 않고 스스로 중단(die)합니다. 대기는 늘 늙은 쪽이 젊은 쪽을 기다리는 한 방향이라 순환이 생기지 않습니다.
</details>

3. 테이블 전체를 읽으면서 몇 행만 고치는 트랜잭션에 맞는 테이블 잠금은?

<details><summary>답</summary>
SIX입니다. 테이블 전체에 S(읽기)를 걸면서, 고칠 튜플에만 X를 걸겠다는 의도(IX)를 함께 표시합니다.
</details>
