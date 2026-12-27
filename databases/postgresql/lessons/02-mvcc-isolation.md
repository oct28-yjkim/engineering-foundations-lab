# 02. MVCC와 격리 수준 딥다이브 — 누가 어떤 버전을 보나

[← 01 저장소와 WAL](01-storage-wal.md) · [학습 순서](../learning-path.md) · [다음: 03 잠금과 교착 →](03-locks.md)

[용어 사전](../glossary.md) · [공식 문서: 동시성 제어](https://www.postgresql.org/docs/18/mvcc.html) · [격리 수준](https://www.postgresql.org/docs/18/transaction-iso.html) · [직렬화 실패 처리](https://www.postgresql.org/docs/18/mvcc-serialization-failure-handling.html)

같은 주문을 연달아 읽는 사이 다른 사람이 금액을 고쳤습니다. 두 번째 조회에서는 어느 금액이 보일까요? PostgreSQL은 이전 값도 남겨 두고 **스냅샷**을 기준으로 보여 줄 값을 고릅니다. 스냅샷을 갱신하는 시점은 격리 수준에 따라 다릅니다.

[01강](01-storage-wal.md#lab-client-ack)에서 응답을 잃은 주문 B를 이번에는 두 연결에서 동시에 보냅니다. [LAB 2-5](#order-isolation)에서 **둘 다 같은 주문임을 데이터베이스가 어떻게 알 수 있는지** 확인하세요.

이 강의를 마치면:

- commit 안 된 변경이 다른 세션에 어떻게 보이는지(안 보이는지) xmin/xmax로 설명합니다.
- READ COMMITTED와 REPEATABLE READ의 차이를 두 세션 실험으로 직접 봅니다.
- REPEATABLE READ에서 업무 규칙이 깨지는 write skew를 만들고, SERIALIZABLE이 이를 막는 것을 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| MVCC | 문서의 버전 기록 | 행마다 여러 버전을 두고, 각자 자기 시점 버전을 읽게 하는 방식 |
| XID | 트랜잭션 번호표 | 쓰기를 하는 트랜잭션에 붙는 32비트 번호 |
| xmin | 이 버전을 만든 번호표 | 이 버전의 행을 새로 넣거나 수정해서 만든 트랜잭션의 번호 |
| xmax | 이 버전을 지운 번호표 | tuple을 DELETE·UPDATE(또는 잠금)한 XID. 0이면 아직 살아 있음 |
| snapshot | 찍어 둔 사진 | "이 시점에 commit 끝난 XID는 여기까지, 진행 중인 XID는 이것들" |
| READ COMMITTED (RC) | 매번 새로 찍는 사진 | **문장마다** 새 스냅샷. PostgreSQL 기본값 |
| REPEATABLE READ (RR) | 처음 찍은 사진 계속 보기 | **트랜잭션의 첫 문장에서** 찍은 스냅샷을 끝까지 사용 |
| SERIALIZABLE | 심판 있는 경기 | RR + "한 줄로 세워 실행한 것과 결과가 다르면" 한쪽을 실패시킴 (SSI) |
| write skew | 둘이 각자 확인하고 동시에 빠짐 | 두 트랜잭션이 같은 조건을 읽고 서로 다른 행을 고쳐 규칙이 깨짐 |
| `40001` | "다시 해 주세요" 신호 | 직렬화 실패 SQLSTATE. 트랜잭션 **전체**를 재시도해야 함 |

## 2. 구조

**그림 2-1. 논리 구조: tuple 버전과 스냅샷의 가시성 판단**

```mermaid
flowchart LR
    subgraph HEAP["dd.acct 페이지"]
        V1["id=1 balance=100<br/>xmin=800 xmax=805"]
        V2["id=1 balance=90<br/>xmin=805 xmax=0"]
    end
    subgraph CLOG["트랜잭션 상태 (pg_xact)"]
        X800["800: committed"]
        X805["805: in progress / committed"]
    end
    A["세션 A 스냅샷<br/>xmax=805, 진행 중={805}"] -->|"805는 진행 중 → V2 안 보임<br/>V1의 xmax 무시 → V1 보임"| V1
    B["세션 B 스냅샷<br/>(805 commit 뒤 찍음)"] -->|"805 commit → V2 보임"| V2
    V1 -.-> X800
    V2 -.-> X805
```

**그림 2-2. 물리 구조: 버전·커밋 상태·스냅샷이 놓이는 곳**

```mermaid
flowchart TB
    subgraph SHM["공유 메모리"]
        PA["ProcArray<br/>backend별 진행 중 XID"]
        SB[("shared buffers<br/>heap 페이지 사본")]
        XB[("pg_xact 버퍼<br/>XID마다 커밋 상태 2비트")]
    end
    subgraph DISK["PGDATA 디스크"]
        HF[("base/… dd.acct 파일<br/>옛 버전과 새 버전 tuple")]
        XF[("pg_xact/<br/>커밋 상태 파일")]
    end
    BA["backend A"] -- "스냅샷 찍기" --> PA
    BA -- "tuple 읽기" --> SB
    BA -- "xmin·xmax 커밋 여부 확인" --> XB
    SB <--> HF
    XB <--> XF
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class BA,PA proc
    class SB,XB,HF,XF store
```

가시성 판단은 tuple의 xmin/xmax만 보지 않고, **그 XID가 commit됐는지(pg_xact)** 와 **내 스냅샷 기준으로 이미 끝난 것인지**를 함께 봅니다. 그래서 같은 tuple이 세션마다 보이기도, 안 보이기도 합니다.

## 3. 동작 흐름: RC와 RR이 갈리는 지점

**그림 2-3. 동작 흐름: RC와 RR이 갈리는 지점**

```mermaid
sequenceDiagram
    autonumber
    participant A as 세션 A
    participant DB as dd.snap
    participant B as 세션 B
    A->>DB: BEGIN
    A->>DB: SELECT count(*) → 2  (스냅샷 S1 찍음)
    B->>DB: INSERT (3, 30) 자동 commit
    alt READ COMMITTED
        A->>DB: SELECT count(*) → 스냅샷 S2 새로 찍음 → 3
    else REPEATABLE READ
        A->>DB: SELECT count(*) → S1 그대로 → 2
    end
    A->>DB: COMMIT
```

RR의 스냅샷은 `BEGIN` 순간이 아니라 **첫 번째 SELECT/UPDATE 등이 실행될 때** 찍힙니다. `BEGIN` 후 한참 있다가 첫 SELECT를 하면 그 사이의 commit은 보입니다.

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 격리 수준 지정 | `BEGIN ISOLATION LEVEL REPEATABLE READ;`, `SET default_transaction_isolation = 'serializable';` |
| 내 XID·스냅샷 | `SELECT pg_current_xact_id_if_assigned(), pg_current_snapshot();` |
| 행 버전 정보 | `SELECT ctid, xmin, xmax, * FROM t;` |
| 다른 세션의 스냅샷 기준점 | `SELECT pid, backend_xid, backend_xmin FROM pg_stat_activity;` |
| 읽으면서 잠그기 | `SELECT ... FOR UPDATE` / `FOR SHARE` / `SKIP LOCKED` ([03강](03-locks.md)) |
| SSI가 추적하는 읽기 | `SELECT * FROM pg_locks WHERE mode = 'SIReadLock';` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　두 세션의 조회 시점과 커밋 순서 → 세션별로 보이는 행 버전

1. **Skydive에 요청** “이 실습에서 ‘두 세션의 조회 시점과 커밋 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 같은 DB에 두 세션을 여세요. A의 변경을 커밋하기 전후에 B가 읽은 값을 비교하고, 격리 수준을 바꿔 같은 순서로 관찰하세요. 첫 실습은 ‘LAB 2-1. commit 전 변경은 남에게 안 보인다’입니다.
3. **결과 확인** **세션별로 보이는 행 버전**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 같은 `SERIALIZABLE`에서도 당직표의 변경은 하나가 실패하고 고객 7번의 B 두 건은 모두 저장될 수 있는 이유가 무엇일까요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

두 세션을 동시에 돌려야 하므로, 한 세션을 `&`로 **백그라운드에서 실행**하고 `pg_sleep`·`sleep`으로 순서를 맞춥니다. 터미널 두 개를 열어 손으로 해도 같은 결과가 나옵니다.

```bash
source databases/postgresql/labs/env.sh   # 저장소 루트에서
lab_up                                   # 기동 + Healthy 대기 + 실험 스키마 dd
```

### LAB 2-1. commit 전 변경은 남에게 안 보인다

```bash
pg -q -c "DROP TABLE IF EXISTS dd.acct" \
      -c "CREATE TABLE dd.acct (id int PRIMARY KEY, balance int NOT NULL)" \
      -c "INSERT INTO dd.acct VALUES (1, 100), (2, 100)"

# 세션 A: 출금 후 3초 동안 commit하지 않음
pg -qAt <<'SQL' &
BEGIN;
UPDATE dd.acct SET balance = balance - 10 WHERE id = 1;
SELECT 'A 안에서 본 값: ' || balance || ', 내 XID ' || pg_current_xact_id() FROM dd.acct WHERE id = 1;
SELECT pg_sleep(3) \gset
COMMIT;
SQL
sleep 1
# 세션 B: A가 commit하기 전
pg -c "SELECT 'B가 본 값(commit 전)' AS who, ctid, xmin, xmax, balance FROM dd.acct WHERE id = 1"
wait
pg -c "SELECT 'B가 본 값(commit 후)' AS who, ctid, xmin, xmax, balance FROM dd.acct WHERE id = 1"
```

예상 출력(형태, XID는 환경마다 다름):

<!-- lab: expect -->
```text
A 안에서 본 값: 90, 내 XID 770
         who          | ctid  | xmin | xmax | balance
----------------------+-------+------+------+---------
 B가 본 값(commit 전) | (0,1) |  769 |  770 |     100
(1 row)

         who          | ctid  | xmin | xmax | balance
----------------------+-------+------+------+---------
 B가 본 값(commit 후) | (0,3) |  770 |    0 |      90
(1 row)
```

commit 전 B는 **옛 버전**(`(0,1)`)을 봅니다. 그 버전의 `xmax=805`는 "805가 지우는 중"이라는 표시지만, 805가 아직 진행 중이므로 B에게는 여전히 살아 있는 행입니다. B는 A를 **기다리지 않고** 바로 값을 받았습니다. commit 후에는 새 버전 `(0,3)`이 보입니다.

### LAB 2-2. READ COMMITTED vs REPEATABLE READ

```bash
pg -q -c "DROP TABLE IF EXISTS dd.snap" \
      -c "CREATE TABLE dd.snap (id int PRIMARY KEY, v int)" \
      -c "INSERT INTO dd.snap VALUES (1, 10), (2, 20)"

for LEVEL in "READ COMMITTED" "REPEATABLE READ"; do
  pg -q -c "DELETE FROM dd.snap WHERE id = 3"
  pg -qAt <<SQL &
BEGIN ISOLATION LEVEL $LEVEL;
SELECT '$LEVEL 첫 조회: ' || count(*) FROM dd.snap;
SELECT pg_sleep(2) \gset
SELECT '$LEVEL 두번째 조회: ' || count(*) FROM dd.snap;
COMMIT;
SQL
  sleep 1
  pg -q -c "INSERT INTO dd.snap VALUES (3, 30)"   # 세션 B, 자동 commit
  wait
done
```

예상 출력:

<!-- lab: expect -->
```text
READ COMMITTED 첫 조회: 2
READ COMMITTED 두번째 조회: 3
REPEATABLE READ 첫 조회: 2
REPEATABLE READ 두번째 조회: 2
```

RC는 두 번째 SELECT에서 스냅샷을 새로 찍어 B의 행을 봅니다. RR은 첫 SELECT의 스냅샷을 유지해서 같은 트랜잭션 안에서는 결과가 바뀌지 않습니다. 보고서처럼 **여러 쿼리가 같은 시점을 봐야 하면 RR**을 씁니다.

### LAB 2-3. write skew: 당직 의사 두 명이 동시에 휴무

규칙: "당직 의사는 최소 1명". 두 의사가 동시에 "지금 2명이니 나는 빠져도 된다"고 판단합니다.

```bash
pg -q -c "DROP TABLE IF EXISTS dd.duty" \
      -c "CREATE TABLE dd.duty (doctor int PRIMARY KEY, on_call bool NOT NULL)"

for LEVEL in "REPEATABLE READ" "SERIALIZABLE"; do
  pg -q -c "TRUNCATE dd.duty" -c "INSERT INTO dd.duty VALUES (1, true), (2, true)"
  for D in 1 2; do
    pg -qAt -v ON_ERROR_STOP=1 <<SQL &
BEGIN ISOLATION LEVEL $LEVEL;
SELECT '의사$D 확인: 당직 ' || count(*) || '명' FROM dd.duty WHERE on_call;
SELECT pg_sleep(1) \gset
UPDATE dd.duty SET on_call = false WHERE doctor = $D;
COMMIT;
SELECT '의사$D 휴무 처리 완료';
SQL
  done
  wait
  pg -At -c "SELECT '$LEVEL 결과: 당직 ' || count(*) || '명' FROM dd.duty WHERE on_call"
done
```

예상 출력(SERIALIZABLE에서 실패하는 쪽은 매번 다름, `.` 자리는 의사 번호):

<!-- lab: expect match=regex -->
```text
의사. 확인: 당직 2명
의사. 확인: 당직 2명
의사. 휴무 처리 완료
의사. 휴무 처리 완료
REPEATABLE READ 결과: 당직 0명
의사. 확인: 당직 2명
의사. 확인: 당직 2명
ERROR:  could not serialize access due to read/write dependencies among transactions
DETAIL:  Reason code: Canceled on identification as a pivot, during .*
HINT:  The transaction might succeed if retried.
SERIALIZABLE 결과: 당직 1명
```

SERIALIZABLE 쪽에서 성공한 의사의 `의사N 휴무 처리 완료` 줄도 나오지만, 두 세션이 동시에 끝나서 `ERROR` 앞에 올지 뒤에 올지는 실행마다 다릅니다. 그래서 비교에서는 뺐습니다.

RR에서는 두 트랜잭션이 **서로 다른 행**을 고쳤으므로 충돌이 없어 둘 다 성공하고 규칙이 깨졌습니다(당직 0명). SERIALIZABLE은 "서로가 읽은 것을 상대가 바꿨다"는 의존 관계를 추적해 한쪽을 `40001`로 실패시켰습니다. 실패한 의사가 **처음부터 다시** 실행하면 "당직 1명"을 보고 휴무를 거절하게 됩니다.

### LAB 2-4. 재시도 루프 (애플리케이션 쪽 처리)

```bash
cat > /tmp/retry_duty.sh <<'EOF'
#!/usr/bin/env bash
# 사용법: retry_duty.sh <의사번호>  — 40001이면 최대 3번 전체 재시도
source databases/postgresql/labs/env.sh
D=$1
for attempt in 1 2 3; do
  OUT=$(pg -qAt -v ON_ERROR_STOP=1 2>&1 <<SQL
BEGIN ISOLATION LEVEL SERIALIZABLE;
SELECT count(*) >= 2 AS ok FROM dd.duty WHERE on_call \gset
\if :ok
SELECT pg_sleep(1) \gset
UPDATE dd.duty SET on_call = false WHERE doctor = $D;
\endif
COMMIT;
SELECT CASE WHEN on_call THEN '의사$D: 거절(마지막 당직)' ELSE '의사$D: 휴무 승인' END FROM dd.duty WHERE doctor = $D;
SQL
)
  if grep -q "could not serialize" <<<"$OUT"; then
    echo "의사$D: 시도 $attempt 직렬화 실패 → 재시도"; sleep 0.$RANDOM
  else
    echo "$OUT"; exit 0
  fi
done
echo "의사$D: 재시도 한도 초과"; exit 1
EOF
chmod +x /tmp/retry_duty.sh
pg -q -c "TRUNCATE dd.duty" -c "INSERT INTO dd.duty VALUES (1, true), (2, true)"
/tmp/retry_duty.sh 1 & /tmp/retry_duty.sh 2 & wait
pg -At -c "SELECT '최종 당직: ' || count(*) || '명' FROM dd.duty WHERE on_call"
```

예상 출력(어느 의사가 승인될지는 매번 다름, `.` 자리는 의사 번호):

<!-- lab: expect match=regex -->
```text
의사.: 시도 1 직렬화 실패 → 재시도
의사.: 거절
최종 당직: 1명
```

다른 의사의 `의사N: 휴무 승인` 줄은 실패 줄 앞이나 뒤에 섞여 나옵니다(비교에서 뺌).

재시도는 실패한 UPDATE 한 줄이 아니라 **읽기(확인)부터 전체**를 다시 합니다. 그래야 새 스냅샷으로 다시 판단합니다.

<a id="order-isolation"></a>

### LAB 2-5. SERIALIZABLE이면 같은 주문이 한 번만 들어갈까?

고객 7번의 요청 B 두 건이 동시에 도착했습니다. 둘 다 같은 책을 한 권씩, 같은 가격 700원으로 등록하려 합니다. 두 연결은 서로 다른 `order_id`를 발급받습니다. 주문 번호의 기본 키만으로 고객이 같은 버튼을 두 번 눌렀다는 사실을 알아낼 수 있을까요?

이번에는 **주문 등록 단계만** 분리합니다. 재고 차감이나 결제 요청, 사전 조회를 제외하고 두 연결이 모두 출발선에 도착한 뒤 아래 문장을 실행합니다. [실행 코드](../sql/orders/run.sh)의 `isolation`에서 각 격리 수준마다 복합 고유 제약을 뺐다가 다시 추가합니다.

```sql
INSERT INTO orders(customer_id, request_id, sku, qty, amount)
VALUES (7, 'B', 'BOOK', 1, 700)
ON CONFLICT DO NOTHING;
```

`ON CONFLICT`는 데이터베이스가 실제로 감지한 충돌에만 동작합니다. 고유 제약이 없을 때도 같은 SQL을 실행하려고 여기서는 충돌 대상을 생략했습니다. [공통 준비](../learning-path.md#order-lab)를 마쳤다면 실행하세요.

```bash
pg_orders isolation
```

<!-- lab: expect -->
```text
READ COMMITTED | without=2 with=1
REPEATABLE READ | without=2 with=1
SERIALIZABLE | without=2 with=1
same request B, customers 7 and 8 | orders=2
```

각 줄의 `without`과 `with`는 두 연결이 종료된 뒤 저장된 주문 수입니다. 실제 출력 뒤에 붙는 `retries`는 고유 제약을 둔 경우 처음 두 번을 제외한 추가 시도 횟수입니다. pgbench는 직렬화 실패나 교착 상태가 나면 트랜잭션 전체를 처음부터 다시 실행합니다. 최초 시도까지 최대 5회이며, 추가 횟수는 실행 순서에 따라 달라질 수 있습니다.

**왜 가장 강한 격리 수준에서도 2건일까요?** 제약 없이 B를 넣고 다음에 또 B를 넣어도 두 문장 모두 성공합니다. 두 트랜잭션이 차례대로 실행된 결과와 같으므로 직렬성에 어긋나지 않습니다. 앞의 당직표에서는 두 사람이 같은 당직 수를 읽고 그 값에 따라 서로 다른 결정을 내렸다는 차이가 있습니다.

마지막 줄은 고객 8번도 B를 사용한 경우입니다. `UNIQUE (customer_id, request_id)`는 `(7, B)`의 중복 저장을 막고 `(8, B)`를 허용합니다. 이것이 고객별 요청 번호에 필요한 범위입니다.

[다음 실험](03-locks.md#order-stock)에서는 같은 책을 서로 다른 고객이 주문합니다. 이제 고유 제약을 모두 통과해도 재고는 한 권뿐입니다.

### 정리

```bash
pg -c "DROP TABLE IF EXISTS dd.snap, dd.duty"
rm -f /tmp/retry_duty.sh
```

`dd.acct`는 [03강](03-locks.md)에서 다시 씁니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| READ UNCOMMITTED 없음 | 지정해도 RC로 동작. commit 안 된 데이터는 절대 안 보임 | 의도대로 동작하는 것. 설정할 필요 없음 |
| RC에서 읽고-계산하고-쓰기 | 두 세션이 같은 값을 읽고 각자 덮어써 하나가 사라짐(lost update) | `UPDATE ... SET x = x + 1`처럼 한 문장으로, 또는 `SELECT ... FOR UPDATE` |
| RR에서 같은 행을 동시에 수정 | 늦은 쪽이 `40001 could not serialize access due to concurrent update` | 트랜잭션 전체 재시도 |
| SERIALIZABLE은 거짓 양성이 있음 | 실제로는 문제없는 조합도 실패할 수 있음 | 재시도 루프 필수, 트랜잭션을 짧게 |
| 재시도는 DB 밖 일을 되돌리지 못함 | 메일·결제 API를 이미 호출했으면 중복 발생 | 외부 호출은 commit 후 또는 outbox 테이블 + 멱등 키 |
| 긴 트랜잭션은 옛 버전을 붙잡음 | 오래된 스냅샷이 있으면 VACUUM이 옛 버전을 못 치움 | 트랜잭션을 짧게, `idle_in_transaction_session_timeout` 설정([05강](05-vacuum-hot.md)) |
| XID는 32비트 | 약 20억 트랜잭션마다 한 바퀴. 동결(freeze) 안 되면 쓰기 중단 | autovacuum이 자동 동결. `age(datfrozenxid)` 감시([05강](05-vacuum-hot.md)) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `ERROR: could not serialize access ...` (40001) | 정상 동작. 애플리케이션에 전체 재시도 로직이 있는지 |
| 같은 트랜잭션에서 SELECT 결과가 달라짐 | 격리 수준이 RC인지 `SHOW transaction_isolation;` |
| 방금 commit한 값이 다른 세션에서 안 보임 | 그 세션이 RR/SERIALIZABLE 트랜잭션 안에 있는지 (`pg_stat_activity.xact_start`) |
| 동시에 실행하면 합계가 틀림 | 읽고-계산하고-쓰기 패턴인지. 한 문장 UPDATE·`FOR UPDATE`·SERIALIZABLE 중 선택 |
| 테이블이 계속 커지고 VACUUM이 안 치움 | `SELECT pid, backend_xmin, xact_start FROM pg_stat_activity WHERE backend_xmin IS NOT NULL ORDER BY xact_start;` |

## 확인 문제

1. LAB 2-1에서 B는 왜 A를 기다리지 않았나요?
2. RR 트랜잭션에서 `BEGIN` 후 10초 뒤에 첫 SELECT를 했습니다. 그 10초 동안 다른 세션이 commit한 행은 보이나요?
3. 재고 차감을 `SELECT stock` → 앱에서 계산 → `UPDATE SET stock = 계산값`으로 구현했습니다. RC에서 동시 주문 2건이 오면 어떤 문제가 생기고 어떻게 고치나요?

<details><summary>답 보기</summary>

1. MVCC에서 읽기는 잠금 없이 자기 스냅샷에 맞는 버전을 고릅니다. A가 만든 새 버전은 commit 전이라 안 보이고, 옛 버전은 아직 유효하므로 그것을 바로 읽습니다.
2. 보입니다. RR의 스냅샷은 BEGIN이 아니라 첫 문장 실행 시점에 찍힙니다.
3. 두 세션이 같은 stock을 읽고 각자 계산값으로 덮어써 차감 하나가 사라집니다(lost update). `UPDATE ... SET stock = stock - 1 WHERE id = ? AND stock >= 1`처럼 한 문장으로 하거나, `SELECT ... FOR UPDATE`로 먼저 잠급니다.

</details>

---

[← 01 저장소와 WAL](01-storage-wal.md) · [학습 순서](../learning-path.md) · [다음: 03 잠금과 교착 →](03-locks.md)
