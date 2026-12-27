# 03. 트랜잭션·WAL·동시성 딥다이브 — 누가 언제 쓸 수 있나

[← 02 실행 엔진](02-execution.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [다음: 04 외부 파일 →](04-external-data.md)

[용어 사전](../glossary.md) · [공식 문서: Concurrency](https://duckdb.org/docs/2.0/connect/concurrency) · [Transactions](https://duckdb.org/docs/2.0/sql/statements/transactions)

같은 DuckDB 파일에 두 연결이 동시에 쓸 수 있을까요? 두 연결이 한 프로세스 안에 있는지에 따라 답이 달라집니다. 파일 잠금이 작동하는 범위와 변경 사항이 WAL을 거쳐 본 파일에 저장되는 시점을 구분합니다.

이 강의를 마치면:

- `BEGIN`/`COMMIT`/`ROLLBACK`과 오류 뒤 트랜잭션 상태를 직접 확인합니다.
- 두 연결이 같은 행을 고칠 때 생기는 `Conflict on update`를 재현합니다.
- 프로세스를 강제로 죽인 뒤 WAL로 데이터가 복구되는 과정을 봅니다.
- "프로세스 하나가 쓰기, 여럿이 읽기 전용" 규칙을 터미널 두 개로 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 트랜잭션 | 은행 이체 한 건 | 여러 변경을 "전부 되거나 전부 안 되게" 묶은 단위 |
| MVCC / 스냅샷 | 시작할 때 찍은 사진을 보며 일하기 | 트랜잭션이 시작 시점의 데이터를 계속 봄. 다른 사람의 이후 변경은 안 보임 |
| 쓰기 충돌 | 같은 서류를 두 사람이 동시에 고침 | 두 트랜잭션이 같은 행을 바꾸면 나중 쪽이 실패(낙관적 동시성) |
| WAL | 금고에 넣기 전 임시 장부 | `shop.duckdb.wal`. 커밋된 변경을 먼저 순서대로 적어 두는 파일 |
| 체크포인트 | 임시 장부를 본 장부에 옮기고 비우기 | WAL 내용을 본 파일 블록에 반영하고 WAL 삭제 |
| 파일 잠금 | 문서를 "편집 중"으로 잠그기 | 같은 파일을 여러 프로세스가 동시에 수정하지 못하게 하는 장치. 읽기 전용이면 여러 프로세스가 열 수 있습니다. |

## 2. 구조

**그림 3-1. 물리 구조: 프로세스·연결·WAL과 DB 파일 잠금**

```mermaid
flowchart LR
    subgraph PROC["프로세스 1 (쓰기 모드)"]
        C1["연결 A"] --> TM["Transaction Manager<br/>스냅샷·충돌 검사"]
        C2["연결 B"] --> TM
        TM --> UNDO["메모리의 변경 전 값<br/>(다른 트랜잭션용 옛 버전)"]
        TM --> WALW["WAL 기록"]
    end
    WALW --> WAL[("shop.duckdb.wal")]
    WAL -- "체크포인트" --> DB[("shop.duckdb")]
    P2["프로세스 2 (쓰기 모드)"] -. "잠금 실패" .-> DB
    subgraph RO["읽기 전용 프로세스들"]
        R1["-readonly 1"]
        R2["-readonly 2"]
    end
    RO -. "쓰기 프로세스가 없을 때만" .-> DB
```

**그림 3-2a. 논리 구조: B가 값을 바꿀 때 남기는 두 버전**

```mermaid
flowchart TB
    B["트랜잭션 B<br/>UPDATE 후 t2에 커밋"] -->|"새 값 저장"| V[("테이블 본체")]
    B -->|"옛 값 보관"| U[("undo 버퍼")]
```

**그림 3-2b. 논리 구조: 먼저 시작한 A가 읽는 값**

```mermaid
flowchart TB
    A["트랜잭션 A<br/>t1에 시작"] -->|"행 확인"| V[("테이블 본체")]
    V -.->|"t2에 바뀐 값"| U[("undo에서 이전 버전 확인")]
```

A는 t1에 이미 커밋된 값만 봅니다. B가 바꾼 값은 t2에 커밋됐으므로 A는 옛 값을 읽습니다. C가 B와 동시에 같은 행을 바꾸려 하면 쓰기 충돌이 납니다.

| 규칙 | 결과 |
| --- | --- |
| 쓰기 모드 프로세스 1개 | 그 안에서 연결(Python `cursor()`, 스레드) 여러 개가 동시에 읽고 씀 |
| 읽기 전용 프로세스 여러 개 | 동시에 읽기 가능. 단, 쓰기 모드 프로세스가 열려 있으면 못 엶 |
| 쓰기 1 + 다른 프로세스 | 다른 프로세스는 읽기든 쓰기든 `Could not set lock on file` |

여러 프로그램이 동시에 써야 하면 DuckDB 2.0의 **Quack 서버 모드**(`duckdb -serve`)로 한 프로세스가 파일을 잡고 나머지는 클라이언트로 붙습니다(LAB 3-6).

## 3. 동작 흐름

### 커밋과 체크포인트

**그림 3-3. 동작 흐름: 커밋과 체크포인트**

```mermaid
sequenceDiagram
    autonumber
    participant A as 연결 A
    participant TM as Transaction Manager
    participant W as shop.duckdb.wal
    participant F as shop.duckdb
    A->>TM: BEGIN
    A->>TM: UPDATE acct ... (메모리에서 변경, 옛 값 보관)
    A->>TM: COMMIT
    TM->>TM: 충돌 검사 통과
    TM->>W: 변경 내용 추가 기록 + fsync
    TM-->>A: 커밋 완료
    Note over W: 설정한 WAL 기준에 도달하거나<br/>CHECKPOINT 또는 정상 종료 시
    TM->>F: 변경된 row group을 새 블록에 쓰기
    TM->>W: WAL 비우기 (파일 삭제)
```

- 그림은 파일 DB에서 소량의 UPDATE를 WAL로 보호하는 경우입니다. 커밋과 체크포인트는 서로 다른 단계입니다.
- 프로세스가 체크포인트 전에 죽으면, 다음에 파일을 열 때 남아 있는 WAL에서 커밋된 변경을 다시 적용(replay)합니다.

### 쓰기 충돌

**그림 3-4. 동작 흐름: 쓰기 충돌**

```mermaid
sequenceDiagram
    autonumber
    participant A as 연결 A
    participant B as 연결 B
    participant T as acct 테이블 (id=1, bal 100)
    A->>T: BEGIN#59; UPDATE bal-10 WHERE id=1
    Note over T: id=1에 A의 미커밋 변경 표시
    B->>T: BEGIN#59; UPDATE bal-20 WHERE id=1
    T-->>B: TransactionContext Error: Conflict on update!
    B->>B: ROLLBACK (재시도는 애플리케이션 몫)
    A->>T: COMMIT → bal 90
```

DuckDB는 잠금을 걸고 **기다리지 않습니다.** 충돌을 발견하면 바로 실패시키고(낙관적), 재시도는 프로그램이 합니다. PostgreSQL·MySQL처럼 행 잠금 대기·교착 상태(deadlock)가 생기지 않는 대신, 같은 행을 자주 동시에 고치는 OLTP 업무에는 맞지 않습니다.

### 쓰기 경로를 작업별로 따라가기

| 요청 | 엔진 안에서 바뀌는 것 | 확인할 것 |
| --- | --- | --- |
| `INSERT … VALUES` | 대상 열에 맞춰 타입과 제약 조건을 검사하고 새 행을 현재 트랜잭션의 변경분에 추가합니다. | 커밋 전 다른 연결에서 행 수가 늘었나요? |
| `COPY … FROM`, `INSERT … SELECT`, `CREATE TABLE … AS` | 리더나 SELECT가 만드는 행 묶음을 테이블 저장 형식으로 적재합니다. 대량 추가에서는 완성한 row group을 압축해 디스크 블록에 미리 쓸 수 있습니다. | 새 표가 필요한지, 기존 표에 추가할지 먼저 결정합니다. |
| `UPDATE` | 조건을 통과한 행의 열 값을 변경합니다. 일반적인 값 수정은 이전 버전을 복원할 정보를 남깁니다. 인덱스가 걸린 열 등의 갱신은 기존 행 삭제와 새 행 삽입으로 처리될 수 있습니다. | 같은 행을 두 연결이 갱신하면 어떤 요청이 실패하나요? |
| `DELETE` | 삭제 정보를 표시합니다. 이전 스냅샷이 필요로 하는 값은 즉시 없애지 않습니다. | 조회 행 수와 DB 파일 크기가 같이 줄었나요? |

**읽는 쪽의 판단**. MVCC는 현재 트랜잭션의 변경과 스냅샷에서 볼 수 있는 커밋을 기준으로 값을 돌려줍니다. [두 연결로 쓰기 실험](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#write)에서 A가 120을 170으로 바꾸면 같은 순간 A는 170을, B는 120을 봅니다. A가 롤백하면 B의 다음 조회는 120, 커밋하면 170입니다. 여기서는 B의 각 SELECT가 새 트랜잭션입니다. B가 이미 읽은 명시적 트랜잭션을 유지하면 기존 스냅샷을 계속 봅니다.

**쓰는 쪽의 판단**. 같은 행에 양립할 수 없는 변경이 있으면 낙관적 동시성 제어가 충돌을 알립니다. 실패한 트랜잭션을 롤백한 뒤, 새로 읽은 값으로 계산부터 다시 해야 합니다. 예전 잔액에서 계산한 최종값만 덮어쓰면 다른 변경을 잃을 수 있습니다.

**파일에 남기는 시점**. 파일 DB는 복구에 필요한 변경을 WAL에 남깁니다. 대량 적재로 이미 쓴 블록은 참조 정보를 기록할 수 있어 WAL 크기가 입력 CSV 크기와 일치할 필요가 없습니다. 체크포인트는 커밋된 상태를 본 파일에 정리하고 불필요해진 로그를 줄입니다. 롤백은 진행 중인 변경을 취소합니다. 브라우저 실습은 값이 보이는 시점을 검증합니다. 디스크 복구는 아래 `crash.py` 실험과 [08강 재개방 검사](08-connectors.md)로 따로 확인하세요.

[DuckDB의 버전 관리와 대량 쓰기](https://duckdb.org/2024/10/30/analytics-optimized-concurrent-transactions) · [Appender의 버퍼와 트랜잭션](https://duckdb.org/docs/current/data/appender)

## 4. 기능 한눈에

| 기능 | 명령 |
| --- | --- |
| 트랜잭션 | `BEGIN TRANSACTION;` … `COMMIT;` / `ROLLBACK;` |
| 체크포인트 | `CHECKPOINT;` (실행 중인 트랜잭션 기다림), `FORCE CHECKPOINT;` |
| 자동 체크포인트 크기 | `SET wal_autocheckpoint = '16MB';` (기본 16MB) |
| 읽기 전용으로 열기 | `duckdb -readonly shop.duckdb`, Python `duckdb.connect(path, read_only=True)` |
| 다른 연결 만들기 (Python) | `con.cursor()` |
| 서버 모드 (2.0) | `duckdb -serve`, 클라이언트 `duckdb -connect` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　트랜잭션 경계와 재접속 시점 → 여전히 조회되는 레코드

1. **Skydive에 요청** “이 실습에서 ‘트랜잭션 경계와 재접속 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** Bash에서 실습 파일을 준비한 뒤 DuckDB 입력창에서 쿼리를 하나씩 실행하세요. 입력 조건과 결과를 한 쌍씩 기록하세요. 첫 실습은 ‘LAB 3-1. 커밋·롤백과 오류 뒤 상태’입니다.
3. **결과 확인** **여전히 조회되는 레코드**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** Python 웹 서버의 워커 프로세스 4개가 같은 .duckdb 파일에 쓰려고 합니다. 무엇이 문제이고 어떻게 바꿔야 할까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 6 / 기본 제외 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
cd "$DUCKDB_LAB" && ls conflict.py crash.py    # lab_up이 복사해 둔 스크립트
```

LAB 3-3, 3-4는 Python 패키지가 필요합니다([환경 준비 2단계](../labs/README.md#2-python-패키지-선택)).

### LAB 3-1. 커밋·롤백과 오류 뒤 상태

`duckdb shop.duckdb`를 열고 실행합니다.

```sql
CREATE OR REPLACE TABLE acct (id INT PRIMARY KEY, owner VARCHAR, bal INT);
INSERT INTO acct VALUES (1, 'kim', 100), (2, 'lee', 100);

BEGIN TRANSACTION;
UPDATE acct SET bal = bal - 30 WHERE id = 1;
UPDATE acct SET bal = bal + 30 WHERE id = 2;
SELECT * FROM acct ORDER BY id;     -- 트랜잭션 안: 70 / 130
ROLLBACK;
SELECT * FROM acct ORDER BY id;     -- 되돌아감: 100 / 100
```

이제 트랜잭션 중간에 오류를 냅니다.

<!-- lab: expect-fail -->
```sql
BEGIN TRANSACTION;
INSERT INTO acct VALUES (3, 'park', 50);
INSERT INTO acct VALUES (1, 'dup', 0);     -- 기본 키 중복 → Constraint Error
SELECT * FROM acct;                         -- Current transaction is aborted (please ROLLBACK)
```

<!-- lab: skip reason="앞 블록과 같은 CLI 세션이 전제(러너는 블록마다 새 세션)" -->
```sql
ROLLBACK;
SELECT * FROM acct ORDER BY id;     -- park도 없음: 트랜잭션 전체가 취소됨
```

**오류가 한 번 나면 그 트랜잭션은 어떤 문장도 못 하는 상태**가 됩니다. `ROLLBACK`으로 끝내고 처음부터 다시 해야 합니다.

### LAB 3-2. 파일 잠금 규칙 (터미널 두 개)

`duckdb` 프롬프트는 닫고 bash로 돌아옵니다.

<!-- lab: skip reason="다른 터미널" -->
```bash
# 터미널 1: 쓰기 모드로 열어 둠 (프롬프트를 그대로 둠)
duckdb "$DUCKDB_LAB/shop.duckdb"
```

<!-- lab: skip reason="다른 터미널" -->
```bash
# 터미널 2
cd "$DUCKDB_LAB"
duckdb shop.duckdb -c "SELECT 1"              # 쓰기 모드: 잠금 실패
duckdb -readonly shop.duckdb -c "SELECT 1"    # 읽기 전용도 실패
ps aux | grep '[d]uckdb'                       # 잠금을 쥔 프로세스(PID) 확인
```

예상 오류: `IO Error: Could not set lock on file ".../shop.duckdb": Conflicting lock is held in .../duckdb (PID 1234)`. 오류 메시지에 **잠금을 쥔 프로그램과 PID**가 나옵니다.

터미널 1을 `.exit`로 닫고, 이번에는 읽기 전용 두 개 + 쓰기 하나를 시도합니다.

```bash
cd "$DUCKDB_LAB"
(sleep 30 | duckdb -readonly shop.duckdb > /dev/null) &   # 읽기 전용 1 (30초 유지)
(sleep 30 | duckdb -readonly shop.duckdb > /dev/null) &   # 읽기 전용 2
sleep 1
duckdb -readonly shop.duckdb -c "SELECT 'third reader ok'"   # 성공
duckdb shop.duckdb -c "SELECT 1"                             # 실패: 읽는 프로세스가 있으면 쓰기 불가
wait
```

쓰기 실패 메시지 끝에 `you would be able to open this database in read-only mode`라는 안내가 붙습니다.

### LAB 3-3. 스냅샷과 쓰기 충돌 (Python 연결 두 개)

```bash
cd "$DUCKDB_LAB" && python3 conflict.py
```

예상 출력:

<!-- lab: expect -->
```text
A 시작 시 잔액: (100,)
B 변경 후 A가 본 잔액: (100,)
A 커밋 후 다시 읽기: (0,)
B 실패: TransactionContext Error: Conflict on update!
최종: [(1, 'kim', 90), (2, 'lee', 100)]
서로 다른 행: [(1, 'kim', 91), (2, 'lee', 101)]
```

- 둘째 줄: B가 0으로 바꿨지만 A의 스냅샷은 그대로 100입니다.
- 셋째 줄: 커밋 뒤 새 트랜잭션은 최신 값 0을 봅니다.
- 마지막 줄: 서로 다른 행은 두 연결이 동시에 고칠 수 있습니다.

[conflict.py](../labs/conflict.py)를 열어 각 출력이 어느 줄에서 나왔는지 대조합니다.

### LAB 3-4. 강제 종료와 WAL 복구

```bash
cd "$DUCKDB_LAB"
python3 crash.py                     # WAL에 기록만 하고 강제 종료
ls -l shop.duckdb*                   # shop.duckdb.wal 파일이 남아 있음
duckdb shop.duckdb -c "SELECT count(*), max(i) FROM crash_test"
ls -l shop.duckdb*                   # CLI가 정상 종료하며 체크포인트 → .wal 사라짐
```

| 시점 | 예상 |
| --- | --- |
| crash.py 직후 | `shop.duckdb.wal`이 수 KB로 남음 |
| 다시 열어 조회 | `1001 \| 424242` — 커밋된 데이터가 WAL replay로 살아남 |
| CLI 종료 후 | `.wal` 파일 없음 |

**절대 하지 말 것:** `.wal` 파일만 지우거나 `.duckdb` 파일만 복사하기. 커밋된 변경을 잃습니다. 백업은 프로세스를 닫은 뒤(또는 `CHECKPOINT` 뒤) 하거나 `EXPORT DATABASE`를 씁니다.

### LAB 3-5. 체크포인트를 직접 보기

```sql
SET wal_autocheckpoint = '1GB';
CREATE OR REPLACE TABLE wal_demo AS SELECT range AS i FROM range(500000);
SELECT wal_size FROM pragma_database_size();    -- WAL에 쌓임
CHECKPOINT;
SELECT wal_size FROM pragma_database_size();    -- 0 bytes
DROP TABLE wal_demo;
RESET wal_autocheckpoint;
```

### LAB 3-6. 여러 프로세스가 써야 할 때: Quack 서버 (2.0)

<!-- lab: skip reason="다른 터미널(서버), quack 확장 다운로드" -->
```bash
# 터미널 1: 서버 (이 프로세스가 파일을 잡음, localhost만 열림)
cd "$DUCKDB_LAB" && duckdb -serve shop.duckdb
```

<!-- lab: skip reason="다른 터미널(클라이언트)" -->
```bash
# 터미널 2, 3: 클라이언트 여러 개가 동시에 접속
duckdb -connect
```

처음 실행하면 `quack` 확장을 인터넷에서 내려받습니다. 서버는 기본으로 localhost에서만 받으므로, 다른 서버에서 붙어야 하면 TLS 리버스 프록시를 앞에 둡니다. 옵션과 토큰 설정은 [DuckDB 2.0 발표의 Quack 절](https://duckdb.org/2026/10/21/announcing-duckdb-200)을 봅니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 쓰기 프로세스는 하나 | 웹 서버 워커 여러 개가 각자 파일을 열면 잠금 오류 | 프로세스 하나가 소유하고 나머지는 그 프로세스에 요청, 또는 Quack 서버 |
| 충돌은 기다리지 않고 실패 | 같은 행 동시 수정이 잦으면 실패·재시도가 반복 | 쓰기를 한 곳으로 모으기, 재시도 로직 |
| 오류 난 트랜잭션은 사용 불가 | 이후 모든 문장이 `Current transaction is aborted` | `ROLLBACK` 후 재실행 |
| 체크포인트 전 WAL 보존 | `.wal`만 따로 잃으면 최근 커밋 손실 | `.duckdb`와 `.wal`을 같이 다루기, 백업 전 `CHECKPOINT` |
| NFS·네트워크 드라이브 | OS 파일 잠금이 제대로 안 돼 손상 위험 | 로컬 디스크에 두기 |
| 긴 읽기 트랜잭션 | 옛 버전을 오래 보관해 메모리 증가, 체크포인트 지연 | 분석 쿼리는 자동 커밋으로, 트랜잭션은 짧게 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `Could not set lock on file ... (PID n)` | 메시지의 PID 프로세스(`ps -p n -o pid,cmd`), Jupyter 커널·백그라운드 스크립트 |
| `Conflict on update!` | 같은 행을 고치는 동시 작업, 재시도 여부 |
| `Current transaction is aborted` | 앞에서 실패한 문장, `ROLLBACK` 실행 |
| `.wal` 파일이 사라지지 않음 | 열린 채 남은 프로세스, 긴 트랜잭션 |
| 다시 열 때 오래 걸림 | 큰 WAL replay 중. 정상 종료·`CHECKPOINT` 습관 |

## 확인 문제

1. Python 웹 서버의 워커 프로세스 4개가 같은 `.duckdb` 파일에 쓰려고 합니다. 무엇이 문제이고 어떻게 바꿔야 할까요?
2. 커밋 직후 전원이 꺼졌습니다. 데이터는 남아 있을까요?
3. A가 트랜잭션 안에서 잔액을 읽는 동안 B가 그 잔액을 바꾸고 커밋했습니다. A가 다시 읽으면?

<details><summary>답 보기</summary>

1. 쓰기 모드는 프로세스 하나만 열 수 있어 나머지 워커는 잠금 오류가 납니다. 한 프로세스만 DB를 소유하게 하거나(나머지는 API로 요청), Quack 서버로 띄워 워커를 클라이언트로 붙입니다.
2. 남아 있습니다. 커밋은 WAL에 기록되고 fsync된 뒤 끝나므로, 다음에 열 때 WAL replay로 복구됩니다.
3. 같은 트랜잭션 안이면 처음 본 값(스냅샷)을 그대로 봅니다. A가 커밋하고 새 트랜잭션에서 읽어야 B의 변경이 보입니다.

</details>

---

[← 02 실행 엔진](02-execution.md) · [학습 순서](../learning-path.md) · [검증 기록](../labs/validation.md) · [다음: 04 외부 파일 →](04-external-data.md)
