# 13. 낙관적 제어와 MVCC — 잠그지 않고 동시에 실행하기

[학습 순서](../learning-path.md) · [← 12 동시성 제어와 2PL](12-concurrency-2pl.md) · [다음: 14 로깅과 복구 →](14-logging-recovery.md)

[용어 사전](../glossary.md#13-낙관적-제어와-mvcc) · 원 강의 [#19 Timestamp Ordering](https://www.youtube.com/watch?v=risHwKeWbBM) · [#20 MVCC](https://www.youtube.com/watch?v=tUFha9-DuSk) · 노트 [20-timestampordering.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/20-timestampordering.pdf) · [21-multiversioning.pdf](https://15445.courses.cs.cmu.edu/fall2026/notes/21-multiversioning.pdf)

여러 작업이 같은 데이터를 읽고 쓸 때, 일단 실행한 뒤 확정 직전에 충돌을 검사하는 방식이 **OCC**입니다. **MVCC**는 이전 값도 남겨 읽는 작업마다 알맞은 버전을 보여 줍니다. 서로 다른 행을 고쳤는데도 전체 조건이 어긋나는 사례를 살펴봅니다.

이 강의를 마치면:

- OCC의 세 단계와 검증 조건을 설명합니다.
- 팬텀 문제와 해법(인덱스 잠금, gap 잠금)을 설명합니다.
- SQL 격리 수준 4개와 각 DBMS 기본값, 스냅샷 격리의 쓰기 치우침을 설명합니다.
- MVCC 버전 저장 방식 3가지(추가 전용, 시간 여행, 델타)와 GC를 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 타임스탬프 순서(T/O) | 번호표 순서 | 타임스탬프가 작은 트랜잭션이 직렬 순서에서 앞 |
| OCC | 일단 쓰고 제출할 때 검사 | 각자 별도로 변경을 준비하고 충돌이 없는지 검사한 다음 결과를 반영하는 방식 |
| 팬텀 | 세는 동안 손님이 들어옴 | 조건 조회를 두 번 했더니 새 행이 나타남 |
| gap 잠금 | 빈자리 예약 | 인덱스 키 사이 빈 구간에 삽입을 막는 잠금 |
| MVCC | 문서 버전 기록 | 갱신마다 새 버전, 트랜잭션은 자기 시점에 맞는 버전만 봄 |
| 스냅샷 격리 | 시작 시점 사진 | 시작할 때 커밋된 것만 보고, 같은 객체를 동시에 쓰면 먼저 커밋한 쪽이 이김 |
| 쓰기 치우침 | 당직 두 명이 동시에 "다른 사람 있으니 난 빠질게" | 서로 다른 객체를 써서 SI 검사를 통과하지만 직렬로는 불가능한 결과 |
| GC(VACUUM) | 옛 버전 파쇄 | 어떤 활성 트랜잭션도 볼 수 없는 버전 회수 |

## 2. 구조: 버전 저장 방식

**그림 13-1. 물리 구조: 버전을 저장하는 세 가지 방식**

```mermaid
flowchart LR
    subgraph AO["추가 전용(PostgreSQL)"]
        A0["A v1 전체"] --> A1["A v2 전체"] --> A2["A v3 전체"]
    end
    subgraph TT["시간 여행(SQL Server)"]
        M["메인 테이블: A 최신"] --> H["별도 테이블: 옛 버전 전체"]
    end
    subgraph DL["델타(MySQL undo, Oracle)"]
        D["메인: A 최신"] --> U1["undo: 바뀐 열만"] --> U2["undo: 그 전"]
    end
```

**그림 13-2. 논리 구조: 버전 체인과 타임스탬프 가시성**

```mermaid
flowchart LR
    V3["A v3<br/>begin 30 · end ∞"] -- "이전 버전" --> V2["A v2<br/>begin 20 · end 30"]
    V2 --> V1["A v1<br/>begin 10 · end 20"]
    T25["트랜잭션 ts=25"] -. "20 ≤ 25 < 30" .-> V2
    T35["트랜잭션 ts=35"] -. "30 ≤ 35" .-> V3
    GC["GC·VACUUM"] -. "아무도 못 보는 v1 정리" .-> V1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class V1,V2,V3 store
    class T25,T35 proc
    class GC ctrl
```

## 3. 동작 흐름: OCC와 MVCC

**그림 13-3. 동작 흐름: OCC의 읽기·검증·쓰기**

```mermaid
sequenceDiagram
    autonumber
    participant T1
    participant WS as T1 작업 공간
    participant DB as 전역 DB
    participant T2
    T1->>WS: 1) 읽기 단계: A를 복사해 와서 수정(W-TS=∞)
    T2->>DB: A 읽고 먼저 검증·커밋(쓰기 없음)
    T1->>T1: 2) 검증 단계: 이때 타임스탬프 부여, 겹치는 쓰기 집합 확인
    T1->>DB: 3) 쓰기 단계: 작업 공간 변경을 원자적으로 반영
    Note over T1,T2: 물리적으론 T1이 먼저 시작했지만 논리 순서는 T2 → T1
```

**그림 13-4. 동작 흐름: MVCC 버전 읽기와 쓰기**

```mermaid
sequenceDiagram
    autonumber
    participant T1 as T1 (ts=1)
    participant V as A의 버전 체인
    participant T2 as T2 (ts=2)
    T1->>V: R(A) → A0 [0, ∞)
    T2->>V: W(A) → A1 [2, ∞) 생성, A0 끝=2
    T1->>V: R(A) → 여전히 A0 (반복 읽기 보장)
    Note over V: 쓰기는 읽기를 막지 않고, 읽기는 쓰기를 막지 않는다
```

## 4. 기능 한눈에

| 주제 | 강의 포인트 |
| --- | --- |
| 타임스탬프 출처 | 시스템 시계(서머타임 문제), 논리 카운터, 하이브리드, GPS·원자시계(Spanner TrueTime) |
| OCC(Kung·Robinson 1981, CMU) | 검증 때 타임스탬프 부여 → 병렬성 증가. 역방향 검증(커밋된 것과 비교)이 흔함 |
| 경합과 프로토콜 | Pavlo 2014 "Staring into the Abyss"(1000코어): 경합 낮으면 OCC, 중간이면 2PL, 극한이면 모두 직렬화 |
| 팬텀 해법 | 테이블 잠금, 스캔 재실행(Hekaton), 술어 잠금(정밀 잠금, HyPer·Umbra), 인덱스 잠금(가장 흔함: 키, gap, 키 범위) |
| 격리 수준(SQL-92) | SERIALIZABLE, REPEATABLE READ(팬텀 가능), READ COMMITTED(+반복 불가 읽기), READ UNCOMMITTED(+더티 읽기) |
| 기본값 | PostgreSQL·Oracle·SQL Server = READ COMMITTED, MySQL InnoDB = REPEATABLE READ. CockroachDB·Spanner는 직렬 가능 |
| 특이점 | Oracle은 SERIALIZABLE을 요청해도 SI. PostgreSQL은 READ UNCOMMITTED를 요청해도 READ COMMITTED |
| MVCC 역사 | 1978 David Reed 박사논문(MIT), DEC Rdb, InterBase → Firebird |
| SI 비판 | Berenson 외 1995 "A Critique of ANSI SQL Isolation Levels": SQL-92가 MVCC 이상현상을 놓침 |
| 버전 체인 방향 | 오래된→새것(최신 찾으려 순회) vs 새것→오래된(헤드가 바뀔 때마다 인덱스 갱신) |
| 보조 인덱스 | 논리 포인터(MySQL: 기본 키 저장) vs 물리 포인터(record ID, 갱신마다 모든 인덱스 수정). Uber 2016 PostgreSQL→MySQL 이전 글의 주제 |
| GC | 튜플 단위(백그라운드 VACUUM, 협력 정리) vs 트랜잭션 단위. PostgreSQL VACUUM은 공간을 OS에 돌려주지 않음 |

## 5. LAB (복사해 실행)

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　두 트랜잭션의 시작과 확정 시점 → 보이는 버전과 검증에 실패한 작업

1. **Skydive에 요청** “이 실습에서 ‘두 트랜잭션의 시작과 확정 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘5-1. OCC 검증’입니다.
3. **결과 확인** **보이는 버전과 검증에 실패한 작업**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 구슬 예제에서 SI의 first-committer-wins 검사가 쓰기 치우침을 못 잡는 이유는?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### 5-1. OCC 검증

```bash
source databases/db-internals/labs/env.sh
dbi occ
```

예상 출력:

<!-- lab: expect -->
```text
트랜잭션 (읽기 집합, 쓰기 집합, 시작, 검증 시각)
  T1 검증@3: 겹침 없음 -> 쓰기 단계, 커밋
  T2 검증@4: 시작(2) 뒤 커밋한 T1가 ['A']를 씀 -> 중단 후 재시작
  T3 검증@5: 겹침 없음 -> 쓰기 단계, 커밋
```

T2는 A를 읽었는데, T2가 시작한 뒤 T1이 A를 쓰고 먼저 커밋했습니다. T2가 읽은 A는 낡은 값이므로 중단합니다. T3는 겹치는 객체가 없어 그대로 커밋합니다.

### 5-2. 스냅샷 격리의 쓰기 치우침(Jim Gray의 구슬 예제)

```bash
source databases/db-internals/labs/env.sh
dbi mvcc
```

예상 출력:

<!-- lab: expect -->
```text
초기: marble1=black, marble2=white. T1·T2 둘 다 스냅숏 ts=1에서 시작
  T1: 검은 공을 모두 흰색으로 -> 쓰기 {'marble1': 'white'}
  T2: 흰 공을 모두 검은색으로 -> 쓰기 {'marble2': 'black'}
  쓰기 집합이 겹치나? 아니오 -> SI의 first-committer-wins 검사 통과
  최종: {'marble1': 'white', 'marble2': 'black'}
  직렬 실행이면 둘 다 white 또는 둘 다 black이어야 함 -> SI는 직렬 가능하지 않음
  해결: PostgreSQL SERIALIZABLE(SSI)은 읽기-쓰기 의존 순환을 감지해 한쪽을 중단

[버전 체인] marble1: ts0:black -> ts2:white
  오래된 버전은 아무 활성 트랜잭션도 못 볼 때 GC(PostgreSQL VACUUM, MySQL purge)
```

### 5-3. SQLite에서 스냅샷 읽기 확인(WAL 모드)

```bash
python3 - <<'PY'
import sqlite3, tempfile, os
path = os.path.join(tempfile.mkdtemp(), "mvcc.db")
w = sqlite3.connect(path, isolation_level=None)
w.execute("PRAGMA journal_mode=WAL"); w.execute("CREATE TABLE acct(id INT, bal INT)"); w.execute("INSERT INTO acct VALUES (1, 100)")
r = sqlite3.connect(path, isolation_level=None)
r.execute("BEGIN"); print("읽기 트랜잭션 시작 시점 잔액:", r.execute("SELECT bal FROM acct").fetchone()[0])
w.execute("UPDATE acct SET bal = 75 WHERE id = 1")   # 다른 연결이 갱신·커밋(autocommit)
print("같은 읽기 트랜잭션에서 다시 읽기:", r.execute("SELECT bal FROM acct").fetchone()[0], "(스냅숏 유지)")
r.execute("COMMIT")
print("새 트랜잭션에서 읽기:", r.execute("SELECT bal FROM acct").fetchone()[0])
PY
```

예상 출력:

<!-- lab: expect -->
```text
읽기 트랜잭션 시작 시점 잔액: 100
같은 읽기 트랜잭션에서 다시 읽기: 100 (스냅숏 유지)
새 트랜잭션에서 읽기: 75
```

PostgreSQL에서 직접 확인하려면 [PostgreSQL 코스 02 MVCC·격리 수준](../../postgresql/lessons/02-mvcc-isolation.md)에서 `xmin`, `xmax`, `ctid`를 봅니다.

## 6. 제약사항

| 항목 | 내용 |
| --- | --- |
| OCC 고경합 | 일을 다 하고 중단 → 낭비. 작업 공간 복사 비용 |
| SI ≠ 직렬 가능 | 쓰기 치우침. PostgreSQL SERIALIZABLE(SSI)은 의존 순환을 감지해 한쪽을 중단 |
| 버전 누적 | 오래 열린 트랜잭션이 GC를 막아 테이블·undo가 부풂 |
| PostgreSQL 32비트 트랜잭션 ID | wraparound 방지를 위해 주기적 freeze 필요 |
| 추가 전용의 인덱스 비용 | 갱신마다 새 튜플 위치 → 인덱스 갱신(HOT로 일부 회피) |

## 7. 문제 해결 (자주 헷갈리는 것)

| 증상 | 원인 | 처방 |
| --- | --- | --- |
| PostgreSQL 테이블이 계속 커짐 | 긴 트랜잭션·복제 슬롯이 VACUUM을 막음 | pg_stat_activity의 오래된 xact_start 확인 |
| `could not serialize access due to read/write dependencies` | SSI가 위험한 구조 감지 | 애플리케이션에서 재시도 |
| MySQL에서 같은 쿼리를 두 번 읽었는데 다른 트랜잭션 커밋이 안 보임 | 기본이 REPEATABLE READ(스냅샷 유지) | 의도한 동작. 최신 값이 필요하면 새 트랜잭션 또는 잠금 읽기 |
| MySQL undo(history list)가 커짐 | 오래된 읽기 뷰가 purge를 막음 | 긴 트랜잭션 종료 |

## 8. 확인 문제

1. 구슬 예제에서 SI의 first-committer-wins 검사가 쓰기 치우침을 못 잡는 이유는?

<details><summary>답</summary>
T1은 marble1만, T2는 marble2만 써서 쓰기 집합이 겹치지 않기 때문입니다. 서로 상대가 쓴 객체를 읽었다는 읽기-쓰기 의존은 SI가 검사하지 않습니다.
</details>

2. REPEATABLE READ에서 팬텀이 생길 수 있는 이유는(2PL 기준)?

<details><summary>답</summary>
읽은 튜플에만 잠금을 걸고 끝까지 유지하므로 그 튜플의 값은 안 바뀌지만, 조건에 맞는 새 튜플의 삽입은 막지 못하기 때문입니다. 인덱스 gap 잠금이나 술어 잠금이 있어야 막습니다.
</details>

3. MySQL처럼 보조 인덱스에 기본 키를 저장하면 MVCC에서 무엇이 좋은가요?

<details><summary>답</summary>
튜플이 갱신되어 새 버전이 생기거나 위치가 바뀌어도 기본 키는 그대로라 보조 인덱스를 고칠 필요가 없습니다. 대신 조회 시 기본 키 인덱스를 한 번 더 탐색합니다.
</details>
