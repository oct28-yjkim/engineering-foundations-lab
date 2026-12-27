# 03. 잠금과 교착 딥다이브 — 누가 누구를 기다리나

[← 02 MVCC와 격리 수준](02-mvcc-isolation.md) · [학습 순서](../learning-path.md) · [다음: 04 플래너와 인덱스 →](04-planner-indexes.md)

[용어 사전](../glossary.md) · [공식 문서: 명시적 잠금](https://www.postgresql.org/docs/18/explicit-locking.html) · [pg_locks](https://www.postgresql.org/docs/18/view-pg-locks.html) · [잠금 관련 설정](https://www.postgresql.org/docs/18/runtime-config-locks.html)

두 연결이 같은 주문을 동시에 고치려 하면 한쪽은 잠금이 풀릴 때까지 기다립니다. `pg_stat_activity`에서 무엇을 기다리는지 보고 `pg_blocking_pids()`로 어떤 연결이 막고 있는지 찾습니다. 서로 기다리는 **교착 상태**도 재현합니다.

[02강](02-mvcc-isolation.md#order-isolation)에서 고객별로 주문 중복을 막았습니다. 이제 서로 다른 고객 열 명이 책 한 권을 사려고 합니다. [LAB 3-6](#order-stock)에서 재고가 음수가 되지 않아도 초과 판매가 일어나는 이유를 살펴보세요.

이 강의를 마치면:

- 대기 중인 세션과 그 원인 세션을 SQL 두 줄로 찾습니다.
- deadlock을 일부러 만들고 오류 메시지를 읽습니다.
- `ALTER TABLE` 하나가 뒤따르는 모든 SELECT까지 멈추게 하는 "잠금 줄서기"를 재현하고 `lock_timeout`으로 막습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 행 잠금 | 책상 위 서류에 붙인 "작업 중" 메모 | UPDATE·DELETE·`FOR UPDATE`가 행에 표시. 행의 xmax에 기록되고 pg_locks에 행마다 보이지 않음 |
| transactionid 잠금 | "그 사람 일 끝날 때까지 대기" | 행을 잠근 작업이 끝날 때까지 기다릴 때 표시되는 잠금 |
| 테이블 잠금 | 방 출입 규칙 | 8단계 모드. SELECT도 가장 약한 `AccessShareLock`을 잡음 |
| `AccessExclusiveLock` | 방 전체 폐쇄 | `ALTER TABLE`, `DROP`, `TRUNCATE`가 잡음. SELECT까지 막음 |
| 잠금 대기열 | 줄서기 | 먼저 줄 선 강한 잠금 요청이 있으면, 뒤에 온 약한 요청도 그 뒤에 섬 |
| deadlock | 좁은 길에서 마주 선 두 차 | A는 B를, B는 A를 기다리는 순환. `deadlock_timeout`(1초) 후 검사해 한쪽을 취소 |
| `lock_timeout` | 대기 한도 | 잠금을 이 시간 안에 못 얻으면 포기(`55P03`) |
| advisory lock | 이름표 자물쇠 | 앱이 숫자 키로 직접 거는 잠금. 테이블과 무관 |

## 2. 구조

**그림 3-1. 논리 구조: 세션·잠금 대상·대기 줄**

```mermaid
flowchart TB
    subgraph SHM["공유 메모리 잠금 테이블"]
        RL["relation 잠금<br/>dd.acct: AccessShare(A) 허용"]
        XL["transactionid 잠금<br/>XID 805: A가 보유"]
    end
    A["세션 A<br/>UPDATE id=1 (commit 전)"] -->|보유| XL
    A -->|보유| RL
    B["세션 B<br/>UPDATE id=1"] -->|"행 xmax=805 확인<br/>→ 805 끝나길 대기"| XL
    C["세션 C<br/>ALTER TABLE"] -->|"AccessExclusive 요청<br/>대기"| RL
    D["세션 D<br/>SELECT"] -->|"C 뒤에 줄섬"| RL
```

**그림 3-2a. 물리 구조: 트랜잭션 A가 보유한 잠금**

```mermaid
flowchart TB
    A["백엔드 A"] -->|"약한 테이블 잠금"| FP["백엔드별 fast-path 슬롯"]
    A -->|"XID 805 잠금"| LT[("공유 메모리<br/>주 잠금 테이블")]
```

`AccessShare` 같은 약한 테이블 잠금은 fast-path 슬롯에 둘 수 있습니다. 주 잠금 테이블은 16개 파티션으로 나뉩니다.

**그림 3-2b. 물리 구조: 백엔드 B가 기다릴 대상을 찾는 과정**

```mermaid
flowchart TB
    B["백엔드 B"] -->|"행 확인"| T["heap 페이지<br/>행의 xmax = 805"]
    T -->|"XID 805 확인"| L[("공유 메모리<br/>주 잠금 테이블")]
    L -->|"대기 상태 기록"| P["백엔드 B의 PGPROC"]
```

행에서 찾은 번호가 805이므로 B는 트랜잭션 805가 끝나길 기다립니다.

| 테이블 잠금 모드 (약 → 강) | 누가 잡나 | 대표적으로 충돌하는 상대 |
| --- | --- | --- |
| AccessShare | SELECT | AccessExclusive만 |
| RowShare | SELECT FOR UPDATE/SHARE | Exclusive, AccessExclusive |
| RowExclusive | INSERT, UPDATE, DELETE | Share 이상 (예: `CREATE INDEX`) |
| ShareUpdateExclusive | VACUUM, ANALYZE, `CREATE INDEX CONCURRENTLY` | 자기 자신, Share 이상 |
| Share | `CREATE INDEX` (일반) | RowExclusive 이상 → **쓰기를 막음** |
| AccessExclusive | ALTER TABLE 대부분, DROP, TRUNCATE, VACUUM FULL | **모두** (SELECT 포함) |

## 3. 동작 흐름: 잠금 줄서기

**그림 3-3. 동작 흐름: 잠금 줄서기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 세션 A (긴 SELECT 트랜잭션)
    participant L as dd.acct 잠금
    participant C as 세션 C (ALTER TABLE)
    participant D as 세션 D (짧은 SELECT)
    A->>L: AccessShareLock 획득
    C->>L: AccessExclusiveLock 요청 → A와 충돌, 대기
    D->>L: AccessShareLock 요청
    Note over L,D: A와는 충돌 안 하지만<br/>C가 먼저 줄 서 있어서 C 뒤에서 대기
    A->>L: COMMIT (해제)
    L-->>C: 획득 → ALTER 실행 → 해제
    L-->>D: 획득 → SELECT 실행
```

운영에서 "열 하나 추가했을 뿐인데 서비스 전체가 멈췄다"는 사고의 대부분이 이 흐름입니다. ALTER 자체는 0.01초 걸리는 작업이어도, 앞의 긴 트랜잭션이 끝날 때까지 뒤의 **모든** 요청이 쌓입니다.

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 누가 막고 있나 | `SELECT pid, wait_event_type, wait_event, pg_blocking_pids(pid) FROM pg_stat_activity;` |
| 못 얻은 잠금 | `SELECT * FROM pg_locks WHERE NOT granted;` |
| 행 먼저 잠그기 | `SELECT ... FOR UPDATE`, 기다리기 싫으면 `FOR UPDATE NOWAIT`, 잠긴 행 건너뛰기 `SKIP LOCKED` |
| 대기 한도 | `SET lock_timeout = '2s';`, `SET statement_timeout = '30s';` |
| 원인 세션 정리 | `SELECT pg_cancel_backend(pid);`(현재 쿼리만 취소), `pg_terminate_backend(pid)`(접속 끊기) |
| 앱 수준 잠금 | `SELECT pg_advisory_lock(42);` … `pg_advisory_unlock(42);` |
| 대기 로그 남기기 | `ALTER SYSTEM SET log_lock_waits = on;` (`deadlock_timeout`보다 오래 기다리면 로그) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 행을 잡는 순서 → 차단한 세션과 기다리는 세션

1. **Skydive에 요청** “이 실습에서 ‘같은 행을 잡는 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 DB에서 본문이 지정한 세션을 분리하세요. A가 잠금을 유지할 때 B의 대기를 확인하고, 관측 세션에서 차단한 PID를 찾아 잠금 해제 전후를 비교하세요. 첫 실습은 ‘LAB 3-1. 행 잠금 대기와 원인 찾기’입니다.
3. **결과 확인** **차단한 세션과 기다리는 세션**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 재고가 0이라는 사실만으로 초과 판매가 없었다고 결론을 내릴 수 있을까요?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/postgresql/labs/env.sh   # 저장소 루트에서
lab_up                                   # 기동 + Healthy 대기 + 실험 스키마 dd
pg -q -c "DROP TABLE IF EXISTS dd.acct" \
      -c "CREATE TABLE dd.acct (id int PRIMARY KEY, balance int NOT NULL)" \
      -c "INSERT INTO dd.acct VALUES (1, 100), (2, 100)"
```

### LAB 3-1. 행 잠금 대기와 원인 찾기

```bash
# 세션 A: id=1을 고치고 3초간 commit 안 함
pg -qAt -c "BEGIN; UPDATE dd.acct SET balance = balance - 10 WHERE id = 1; SELECT pg_sleep(3); COMMIT;" >/dev/null &
sleep 0.5
# 세션 B: 같은 행 수정 → 대기
pg -qAt -c "SET application_name = 'B'; UPDATE dd.acct SET balance = balance + 10 WHERE id = 1;" &
sleep 0.5
# 관찰
pg -c "SELECT pid, application_name AS app, wait_event_type, wait_event,
              pg_blocking_pids(pid) AS blocked_by, left(query, 45) AS query
       FROM pg_stat_activity
       WHERE datname = 'lab' AND backend_type = 'client backend' AND pid <> pg_backend_pid()
       ORDER BY backend_start;"
pg -c "SELECT locktype, mode, granted FROM pg_locks WHERE NOT granted;"
wait
pg -At -c "SELECT id, balance FROM dd.acct ORDER BY id"
```

예상 출력(PID는 환경마다 다름):

<!-- lab: expect -->
```text
 pid | app  | wait_event_type |  wait_event   | blocked_by |                     query
-----+------+-----------------+---------------+------------+-----------------------------------------------
 290 | psql | Timeout         | PgSleep       | {}         | BEGIN; UPDATE dd.acct SET balance = balance -
 297 | B    | Lock            | transactionid | {290}      | SET application_name = 'B'; UPDATE dd.acct SE
(2 rows)

   locktype    |   mode    | granted
---------------+-----------+---------
 transactionid | ShareLock | f
(1 row)

1|100
2|100
```

B는 `Lock / transactionid`로 기다리고 있고 `blocked_by`가 A의 PID(215)입니다. 행 잠금은 "그 행을 고친 트랜잭션(XID)이 끝나길 기다리는" 형태로 보입니다. A가 commit한 뒤 B가 실행되어 최종 잔액은 -10 + 10 = 100입니다.

### LAB 3-2. deadlock 만들기

```bash
# A: 1번 → (1초 후) 2번,  B: 2번 → (1초 후) 1번
pg -qAt -c "BEGIN; UPDATE dd.acct SET balance = balance - 10 WHERE id = 1; SELECT pg_sleep(1);
            UPDATE dd.acct SET balance = balance + 10 WHERE id = 2; COMMIT; SELECT 'A 완료';" &
pg -qAt -c "BEGIN; UPDATE dd.acct SET balance = balance - 10 WHERE id = 2; SELECT pg_sleep(1);
            UPDATE dd.acct SET balance = balance + 10 WHERE id = 1; COMMIT; SELECT 'B 완료';" &
wait
```

예상 출력(어느 쪽이 실패할지는 매번 다름):

<!-- lab: expect -->
```text
ERROR:  deadlock detected
DETAIL:  Process 332 waits for ShareLock on transaction 796; blocked by process 331.
Process 331 waits for ShareLock on transaction 795; blocked by process 332.
HINT:  See server log for query details.
...
```

서로 상대의 행을 기다리는 순환이 생겼고, 약 1초(`deadlock_timeout`) 뒤 PostgreSQL이 한쪽을 `40P01`로 취소했습니다. 취소된 트랜잭션의 변경은 모두 롤백됩니다. **해결책은 모든 트랜잭션이 같은 순서(예: id 오름차순)로 행을 잠그는 것**입니다.

```bash
pg -c "UPDATE dd.acct SET balance = balance WHERE id IN (1, 2)"   # 순서는 플래너 마음대로
pg -c "SELECT id FROM dd.acct WHERE id IN (1, 2) ORDER BY id FOR UPDATE"  # 순서를 고정해 잠금
```

### LAB 3-3. `lock_timeout`으로 오래 기다리지 않기

```bash
pg -qAt -c "BEGIN; UPDATE dd.acct SET balance = balance WHERE id = 1; SELECT pg_sleep(3); COMMIT;" >/dev/null &
sleep 0.5
pg -qAt -c "SET lock_timeout = '1s'; UPDATE dd.acct SET balance = 0 WHERE id = 1;"
wait
```

예상 출력:

<!-- lab: expect -->
```text
ERROR:  canceling statement due to lock timeout
CONTEXT:  while updating tuple (0,8) in relation "acct"
```

### LAB 3-4. ALTER TABLE 잠금 줄서기 재현

```bash
pg -qAt -c "BEGIN; SELECT count(*) FROM dd.acct; SELECT pg_sleep(4); COMMIT;" >/dev/null &   # A: 긴 읽기 트랜잭션
sleep 0.5
pg -qAt -c "ALTER TABLE dd.acct ADD COLUMN memo text;" &                                      # C: DDL
sleep 0.5
pg -qAt -c "SELECT balance FROM dd.acct WHERE id = 1;" >/dev/null &                           # D: 짧은 SELECT
sleep 0.5
pg -c "SELECT pid, wait_event_type AS wait, pg_blocking_pids(pid) AS blocked_by, left(query, 40) AS query
       FROM pg_stat_activity
       WHERE datname = 'lab' AND backend_type = 'client backend' AND pid <> pg_backend_pid()
       ORDER BY backend_start;"
pg -c "SELECT pid, mode, granted FROM pg_locks WHERE relation = 'dd.acct'::regclass ORDER BY granted DESC, pid;"
wait
```

예상 출력:

<!-- lab: expect -->
```text
 pid |  wait   | blocked_by |                  query
-----+---------+------------+------------------------------------------
 383 | Timeout | {}         | BEGIN; SELECT count(*) FROM dd.acct; SEL
 390 | Lock    | {383}      | ALTER TABLE dd.acct ADD COLUMN memo text
 397 | Lock    | {390}      | SELECT balance FROM dd.acct WHERE id = 1
(3 rows)

 pid |        mode         | granted
-----+---------------------+---------
 383 | AccessShareLock     | t
 390 | AccessExclusiveLock | f
 397 | AccessShareLock     | f
(3 rows)
```

D의 SELECT는 A와는 충돌하지 않는데도 `blocked_by = {317}`, 즉 **ALTER 뒤에 줄 서서** 기다립니다. 운영에서 DDL을 할 때는 항상 `lock_timeout`을 짧게 걸고, 실패하면 잠시 후 재시도합니다.

```bash
pg -qAt -c "BEGIN; SELECT count(*) FROM dd.acct; SELECT pg_sleep(4); COMMIT;" >/dev/null &
sleep 0.5
pg -c "SET lock_timeout = '500ms'; ALTER TABLE dd.acct ADD COLUMN memo2 text;"
wait
```

예상 출력: `ERROR:  canceling statement due to lock timeout`. ALTER가 0.5초 만에 포기하므로 뒤따르는 SELECT들은 거의 영향을 받지 않습니다.

### LAB 3-5. SKIP LOCKED로 작업 큐 만들기

```bash
pg -q -c "DROP TABLE IF EXISTS dd.jobs" \
      -c "CREATE TABLE dd.jobs (id int PRIMARY KEY, done bool DEFAULT false)" \
      -c "INSERT INTO dd.jobs SELECT g FROM generate_series(1, 6) g"
for W in 1 2 3; do
  pg -qAt -c "BEGIN;
    SELECT 'worker$W 가져감: ' || string_agg(id::text, ',') FROM
      (SELECT id FROM dd.jobs WHERE NOT done ORDER BY id LIMIT 2 FOR UPDATE SKIP LOCKED) j;
    SELECT pg_sleep(1); COMMIT;" | grep worker &
done
wait
```

예상 출력(누가 어느 작업을 가져갈지와 순서는 매번 다름, `.` 자리는 번호):

<!-- lab: expect match=regex -->
```text
worker. 가져감: .,.
worker. 가져감: .,.
worker. 가져감: .,.
```

세 워커가 서로 기다리지 않고 **겹치지 않는** 작업을 가져갑니다. `SKIP LOCKED`는 잠긴 행을 건너뛰므로 "전체 데이터를 정확히 세는" 용도로는 쓰지 않습니다.

<a id="order-stock"></a>

### LAB 3-6. 마지막 한 권을 열 명이 샀는데 재고는 왜 0일까?

고객 7번부터 16번까지 각자 요청 번호 B로 `BOOK` 한 권을 주문합니다. 고객이 다르므로 모두 유효한 요청입니다. `READ COMMITTED`에서 매번 재고를 한 권으로 되돌린 뒤 세 가지 방식으로 같은 경쟁을 만듭니다.

| 방식 | 두 번째 구매자가 잠금 대기를 마치면 |
| --- | --- |
| `stale` · 미리 읽은 값으로 덮어쓰기 | 열 명 모두 재고 1을 미리 읽었습니다. 이미 계산한 `1 - 1`을 다시 기록합니다. |
| `conditional` · 조건부 갱신 | 갱신된 행에서 `available >= 1`을 다시 확인합니다. 해당 행이 없으면 주문을 취소합니다. |
| `locked` · 먼저 행 잠그기 | `FOR UPDATE`로 잠금을 얻은 뒤 최신 재고를 읽어 차감할지 결정합니다. |

[주문 함수](../sql/orders/schema.sql)의 PL/pgSQL 코드에서 수량을 한 권으로 고정한 부분입니다. 두 방식 모두 주문 등록과 재고 차감, 결제 대기 기록을 한 트랜잭션 안에서 처리합니다.

```sql
-- conditional
UPDATE stock SET available = available - 1
WHERE sku = 'BOOK' AND available >= 1;

-- locked · 주문 함수 안에서 잠근 뒤 읽은 수량을 사용
SELECT available INTO STRICT remaining FROM stock WHERE sku = 'BOOK' FOR UPDATE;
UPDATE stock SET available = remaining - 1
WHERE sku = 'BOOK' AND remaining >= 1;
```

[공통 준비](../learning-path.md#order-lab) 후 실행합니다. [구매자별 SQL](../sql/orders/buyers.sql)에서 읽기와 갱신의 순서를 바꿔 볼 수 있습니다. `stale`은 잘못된 동작을 관찰하기 위해 모든 연결이 재고를 읽을 때까지 기다렸다가 동시에 갱신을 시작합니다.

```bash
pg_orders stock
```

<!-- lab: expect -->
```text
stale | created=10 sold_out=0 stock=0 excess=9
conditional | created=1 sold_out=9 stock=0 excess=0
locked | created=1 sold_out=9 stock=0 excess=0
conditional | clients=10 committed=200
locked | clients=10 committed=200
```

세 방식 모두 마지막 재고가 0입니다. 첫 줄은 주문이 10건이고 초과 판매가 9권입니다. `CHECK (available >= 0)`도 위반하지 않았습니다. **초기 재고 = 승인한 수량 합계 + 남은 재고**를 검산해야 이 오류를 찾을 수 있습니다.

**조건 하나 바꾸기**　`pg_orders stock 10 3`으로 재고만 세 권으로 늘리세요. 잘못된 방식은 열 건을 승인하고 재고가 두 권이라고 표시합니다. 나머지 두 방식은 세 건만 승인하고 일곱 건은 품절 처리합니다. 인자는 구매자 수와 재고 수이며 각각 1~30, 1~구매자 수입니다.

#### 속도를 비교할 때는 품절을 제외합니다

출력의 마지막 두 줄은 별도 측정입니다. 같은 상품에 충분한 재고를 넣고 연결 열 개가 각 20건을 처리합니다. `tps`는 초당 완료 트랜잭션 수, `p50_ms`와 `p95_ms`는 처리 시간의 중앙값과 95백분위수입니다. [실측표와 측정 조건](../labs/validation.md#order-benchmark)에서 동시 연결 수에 따라 결과가 어떻게 달라지는지 비교하세요.

한 행의 수량만 검사한다면 조건부 갱신 한 문장으로 판단할 수 있습니다. 잠근 행을 읽고 추가 결정을 내려야 한다면 먼저 잠그는 방식도 검토하세요. 이 실험은 두 방식 모두 서버 안의 함수로 실행하므로 앱과 DB 사이에 요청을 한 번 더 보내는 비용은 포함하지 않습니다.

[다음 실험 · M14](../advanced/07-production-and-capstone.md#order-payments)에서는 재고 10권과 요청 30건을 사용합니다. 주문 재시도가 안전해도 결제 응답이 사라지면 어떤 문제가 남을까요?

### 정리

```bash
pg -c "DROP TABLE IF EXISTS dd.acct, dd.jobs"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 대부분의 `ALTER TABLE`은 AccessExclusive | 긴 트랜잭션 뒤에서 대기하며 모든 요청을 막음 | `SET lock_timeout = '2s'` + 재시도, 트래픽 적은 시간 |
| 일반 `CREATE INDEX`는 쓰기를 막음 | 인덱스 만드는 동안 INSERT/UPDATE 대기 | `CREATE INDEX CONCURRENTLY` (트랜잭션 블록 안에서는 불가, 실패 시 INVALID 인덱스 남음) |
| 행 잠금은 pg_locks에 행마다 안 보임 | 어떤 행이 잠겼는지 직접 목록으로 못 봄 | `pg_blocking_pids()`와 `transactionid` 대기로 추적 |
| deadlock 검사는 `deadlock_timeout` 후 | 최소 1초는 멈춘 뒤에야 풀림 | 잠금 순서 통일, 트랜잭션 짧게 |
| `pg_terminate_backend`는 접속을 끊음 | 롤백 자체는 바로 끝나지만(옛 버전이 그대로 남아 있음) 앱은 접속 오류를 받음 | 먼저 `pg_cancel_backend`, 안 풀리면 terminate |
| `statement_timeout`을 전역으로 짧게 | 배치·백업·인덱스 생성까지 끊김 | 역할(role)별로: `ALTER ROLE app SET statement_timeout = '5s'` |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 갑자기 모든 쿼리가 멈춤 | `pg_stat_activity`에서 `wait_event_type = 'Lock'`인 세션들의 `pg_blocking_pids` → 맨 앞 원인 세션(대개 `idle in transaction` 또는 DDL) |
| `ERROR: deadlock detected` (40P01) | 서버 로그의 두 쿼리. 같은 행들을 서로 다른 순서로 고치는 코드 경로 찾기 |
| `canceling statement due to lock timeout` (55P03) | 원인 세션이 누구였는지 `log_lock_waits = on`으로 로그 남기기 |
| 원인 세션이 `idle in transaction` | 앱이 BEGIN 후 commit을 잊었거나 트랜잭션 안에서 외부 API 호출. `idle_in_transaction_session_timeout` 설정([07강](07-operations.md)) |
| `CREATE INDEX CONCURRENTLY` 후 인덱스가 안 쓰임 | `SELECT indexrelid::regclass FROM pg_index WHERE NOT indisvalid;` → INVALID면 DROP 후 재생성 |

## 확인 문제

1. LAB 3-4에서 D의 SELECT는 A와 충돌하지 않는데 왜 기다렸나요?
2. 송금 코드가 "보내는 계좌 잠금 → 받는 계좌 잠금" 순서입니다. A→B, B→A 송금이 동시에 오면? 어떻게 고치나요?
3. `pg_cancel_backend`와 `pg_terminate_backend`의 차이는?

<details><summary>답 보기</summary>

1. 잠금 대기열은 먼저 온 순서대로 처리됩니다. ALTER의 AccessExclusive 요청이 먼저 줄 서 있었고, D의 AccessShare는 그 요청과 충돌하므로 ALTER 뒤에서 기다립니다.
2. deadlock이 납니다. 두 계좌 중 **id가 작은 쪽부터** 잠그도록 순서를 고정합니다(`SELECT ... WHERE id IN (a, b) ORDER BY id FOR UPDATE`).
3. cancel은 지금 실행 중인 쿼리만 취소하고 접속은 유지합니다. terminate는 접속 자체를 끊고 열린 트랜잭션을 롤백합니다. `idle in transaction` 세션은 실행 중인 쿼리가 없으므로 terminate해야 잠금이 풀립니다.

</details>

---

[← 02 MVCC와 격리 수준](02-mvcc-isolation.md) · [학습 순서](../learning-path.md) · [다음: 04 플래너와 인덱스 →](04-planner-indexes.md)
