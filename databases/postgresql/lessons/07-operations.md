# 07. 운영과 장애 대응 — 증상에서 원인까지 좁히기

[← 06 백업과 복제](06-backup-replication.md) · [학습 순서](../learning-path.md) · [심화 트랙 →](../learning-path.md#4-심화-트랙)

[용어 사전](../glossary.md) · [공식 문서: 통계 뷰](https://www.postgresql.org/docs/18/monitoring-stats.html) · [pg_stat_statements](https://www.postgresql.org/docs/18/pgstatstatements.html) · [접속 설정](https://www.postgresql.org/docs/18/runtime-config-connection.html) · [클라이언트 타임아웃](https://www.postgresql.org/docs/18/runtime-config-client.html)

조회가 늦다는 신고를 받으면 먼저 서버에 연결할 수 있는지, 연결한 뒤 무엇을 기다리는지 확인합니다. 실습에서는 접속 한도와 느린 쿼리, 시간 초과를 차례로 재현해 어떤 상태 정보에서 원인을 찾을 수 있는지 확인합니다.

이 강의를 마치면:

- `pg_stat_statements`로 "가장 많은 시간을 쓴 쿼리"를 찾습니다.
- `max_connections`를 일부러 작게 해서 `too many clients` 오류를 재현합니다.
- `statement_timeout`과 `idle_in_transaction_session_timeout`으로 문제 세션이 자동으로 정리되는 것을 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| `pg_stat_activity` | 지금 일하는 직원 명단 | 접속마다 상태(active, idle, idle in transaction), 실행 중 쿼리, 대기 이유 |
| `pg_stat_statements` | 쿼리별 누적 근무 기록 | 같은 모양 쿼리(숫자는 `$1`로)를 묶어 호출 수·총 시간·읽은 블록 누적 |
| idle in transaction | 계산대 앞에서 딴짓 | 트랜잭션을 시작한 뒤 다음 요청을 기다리는 연결 상태. 이전에 얻은 잠금을 계속 보유할 수 있습니다. |
| connection pool | 공용 직원 대기실 | 접속을 미리 만들어 두고 돌려 씀. PgBouncer 또는 앱의 풀 |
| `statement_timeout` | 쿼리 시간 제한 | 이 시간을 넘긴 쿼리를 취소(`57014`) |
| `idle_in_transaction_session_timeout` | 딴짓 시간 제한 | 트랜잭션 안에서 이 시간 동안 놀면 접속을 끊음 |
| wait event | 지금 무엇을 기다리나 | `Lock`, `IO`, `LWLock`, `Client` 등. 느린 이유의 첫 단서 |

## 2. 구조: 증상별로 볼 곳

**그림 7-1. 논리 구조: 증상별로 볼 통계 뷰**

```mermaid
flowchart TB
    SYM{"증상"} --> C1["접속 거절<br/>too many clients"]
    SYM --> C2["전부 멈춤"]
    SYM --> C3["특정 기능만 느림"]
    SYM --> C4["테이블·디스크가 커짐"]
    SYM --> C5["복제 지연·WAL 증가"]
    C1 --> V1["pg_stat_activity<br/>state별 개수"]
    C2 --> V2["pg_stat_activity<br/>wait_event + pg_blocking_pids<br/>(03강)"]
    C3 --> V3["pg_stat_statements<br/>→ EXPLAIN (ANALYZE, BUFFERS)<br/>(04강)"]
    C4 --> V4["pg_stat_user_tables<br/>.n_dead_tup<br/>backend_xmin (05강)"]
    C5 --> V5["pg_stat_replication<br/>pg_replication_slots (06강)"]
```

**그림 7-2. 물리 구조: 운영 중 관측 지점**

```mermaid
flowchart TB
    APP["애플리케이션 연결들"] -- "TCP 5432" --> PM["postmaster와 backend들"]
    subgraph SHM["공유 메모리"]
        ST[("누적 통계 (PG15부터 공유 메모리)<br/>pg_stat_* 뷰의 원천")]
        PSS[("pg_stat_statements<br/>쿼리별 누적")]
        LK[("잠금 테이블<br/>pg_locks")]
    end
    PM --> ST
    PM --> PSS
    PM --> LK
    PM --> LOG[("서버 로그<br/>느린 쿼리·checkpoint·잠금 대기")]
    PM --> WAL[("pg_wal 디스크<br/>복제 슬롯이 붙잡으면 계속 증가")]
    WAL -- "walsender" --> REP["복제본"]
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class APP ext
    class PM,REP proc
    class ST,PSS,LK,LOG,WAL store
```

| 뷰 | 한 줄 용도 |
| --- | --- |
| `pg_stat_activity` | 지금 이 순간: 누가, 무엇을, 왜 기다리나 |
| `pg_stat_statements` | 누적: 어떤 쿼리가 시간을 가장 많이 썼나 |
| `pg_stat_user_tables` / `_indexes` | 테이블별 스캔·변경·청소, 안 쓰는 인덱스 |
| `pg_stat_io` | 백엔드 종류별 읽기·쓰기·fsync 양 |
| `pg_stat_database` | DB별 commit/rollback, 임시 파일, deadlock 수 |
| `pg_locks` | 잠금 상세 |
| 서버 로그 | 오류, 느린 쿼리(`log_min_duration_statement`), checkpoint, 잠금 대기 |

## 3. 동작 흐름: "서비스가 느려요" 호출을 받았을 때

**그림 7-3. 동작 흐름: "서비스가 느려요" 호출을 받았을 때**

```mermaid
sequenceDiagram
    autonumber
    participant O as 운영자
    participant A as pg_stat_activity
    participant S as pg_stat_statements
    participant E as EXPLAIN
    O->>A: state, wait_event_type별 개수
    alt Lock 대기가 많음
        O->>A: pg_blocking_pids로 맨 앞 세션 → cancel/terminate (03강)
    else active인데 대기 없음 (CPU)
        O->>S: total_exec_time 상위 쿼리
        S-->>O: 평소보다 calls·mean이 늘어난 쿼리
        O->>E: 그 쿼리 EXPLAIN (ANALYZE, BUFFERS)
        E-->>O: 추정 오차·Seq Scan·디스크 정렬 (04강)
    else idle in transaction이 많음
        O->>A: xact_start 오래된 순 → 앱 코드 확인, 타임아웃 설정
    end
    O->>O: 조치 후 같은 지표로 회복 확인
```

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 상태별 접속 수 | `SELECT state, count(*) FROM pg_stat_activity WHERE backend_type = 'client backend' GROUP BY 1;` |
| 오래 걸리는 쿼리 | `SELECT pid, now() - query_start AS dur, left(query, 60) FROM pg_stat_activity WHERE state = 'active' ORDER BY dur DESC;` |
| 시간을 많이 쓴 쿼리 | `SELECT calls, total_exec_time, mean_exec_time, query FROM pg_stat_statements ORDER BY total_exec_time DESC LIMIT 10;` |
| 통계 초기화 | `SELECT pg_stat_statements_reset();` |
| 느린 쿼리 로그 | `ALTER SYSTEM SET log_min_duration_statement = '500ms'; SELECT pg_reload_conf();` |
| 역할별 타임아웃 | `ALTER ROLE app SET statement_timeout = '5s';` |
| 세션 정리 | `pg_cancel_backend(pid)`, `pg_terminate_backend(pid)` |
| 안 쓰는 인덱스 | `SELECT indexrelname, idx_scan, pg_size_pretty(pg_relation_size(indexrelid)) FROM pg_stat_user_indexes WHERE idx_scan = 0;` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　지연이 발생한 요청 → 대기 원인과 조치 뒤 같은 쿼리의 결과

1. **Skydive에 요청** “이 실습에서 ‘지연이 발생한 요청’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. 가장 시간을 많이 쓴 쿼리 찾기’입니다.
3. **결과 확인** **대기 원인과 조치 뒤 같은 쿼리의 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** LAB 7-4에서 api-&#42; 중 일부의 blocked&#95;by에 forgot-commit이 직접 보이지 않습니다. 왜 그런가요?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/postgresql/labs/env.sh   # 저장소 루트에서
lab_up                                   # 기동 + Healthy 대기 + 실험 스키마 dd
```

### LAB 7-1. 가장 시간을 많이 쓴 쿼리 찾기

compose 설정에서 `pg_stat_statements`가 이미 로드되어 있습니다(`shared_preload_libraries`).

```bash
pg -qc "CREATE EXTENSION IF NOT EXISTS pg_stat_statements" -c "SELECT pg_stat_statements_reset()" >/dev/null
for i in $(seq 1 20); do
  pg -qAt -c "SELECT count(*) FROM commerce.order_items oi JOIN commerce.products p USING (product_id) WHERE p.category = 'books'" >/dev/null
  pg -qAt -c "SELECT * FROM commerce.orders WHERE order_id = $i" >/dev/null
done
pg -c "SELECT calls, round(total_exec_time::numeric, 1) AS total_ms, round(mean_exec_time::numeric, 2) AS mean_ms,
              shared_blks_hit + shared_blks_read AS blocks, left(query, 60) AS query
       FROM pg_stat_statements WHERE query ILIKE '%commerce%' ORDER BY total_exec_time DESC LIMIT 3;"
```

예상 출력(시간은 환경마다 다름):

<!-- lab: expect -->
```text
 calls | total_ms | mean_ms | blocks |                            query
-------+----------+---------+--------+--------------------------------------------------------------
    20 |    382.8 |   19.14 |  50440 | SELECT count(*) FROM commerce.order_items oi JOIN commerce.p
    20 |      1.1 |    0.05 |    120 | SELECT * FROM commerce.orders WHERE order_id = $1
(2 rows)
```

`order_id = 1`, `= 2`, … 20개의 서로 다른 쿼리가 `$1`로 묶여 한 줄이 됐습니다. 조인 쿼리는 한 번에 2,500블록(약 20MB)을 읽어 총 시간의 99%를 차지합니다. 이 쿼리를 [04강](04-planner-indexes.md) 방식으로 `EXPLAIN (ANALYZE, BUFFERS)`해 보고, `order_items(product_id)` 인덱스가 없다는 것을 확인하는 것이 다음 단계입니다.

### LAB 7-2. 접속 한도 초과 재현

`max_connections`는 재시작이 필요한 설정입니다.

```bash
pg -Atc "ALTER SYSTEM SET max_connections = 5"
docker compose -f "$PG_COMPOSE_FILE" restart postgres >/dev/null 2>&1 && pg_up >/dev/null
pg -Atc "SHOW max_connections"
for i in 1 2 3 4 5 6 7 8; do
  pg -qAt -c "SELECT pg_sleep(3)" >/dev/null 2>"/tmp/pgconn.$i.err" &
done
sleep 1
pg -Atc "SELECT 'client backend: ' || count(*) FROM pg_stat_activity WHERE backend_type = 'client backend'" 2>&1
wait
cat /tmp/pgconn.*.err | sed 's/.*FATAL/FATAL/' | sort | uniq -c
# 되돌리기
pg -Atc "ALTER SYSTEM RESET max_connections"
docker compose -f "$PG_COMPOSE_FILE" restart postgres >/dev/null 2>&1 && pg_up >/dev/null
pg -Atc "SHOW max_connections"
rm -f /tmp/pgconn.*.err
```

예상 출력(형태, 거절된 개수는 실행마다 다를 수 있음):

<!-- lab: expect -->
```text
ALTER SYSTEM
5
...
FATAL:  sorry, too many clients already
ALTER SYSTEM
100
```

5자리가 모두 차서 나머지 접속이 거절됐습니다. 운영에서는 이 오류가 나면 ① `pg_stat_activity`에서 `idle`·`idle in transaction` 접속이 자리를 차지하고 있는지 보고 ② 앱 서버 수 × 풀 크기가 `max_connections`보다 작은지 계산합니다. 단순히 `max_connections`를 크게 올리면 프로세스 수만큼 메모리가 늘어나므로, 보통 PgBouncer 같은 풀러를 앞에 둡니다.

### LAB 7-3. 타임아웃으로 문제 세션 자동 정리

<!-- lab: expect-fail -->
```bash
echo "== statement_timeout"
pg -c "SET statement_timeout = '500ms'" -c "SELECT pg_sleep(2)"

echo "== idle_in_transaction_session_timeout"
pg <<'SQL'
SET idle_in_transaction_session_timeout = '1s';
BEGIN;
SELECT 'BEGIN 후 2초 쉬기';
\! sleep 2
SELECT '아직 살아 있나?';
SQL
```

예상 출력:

<!-- lab: expect -->
```text
== statement_timeout
SET
ERROR:  canceling statement due to statement timeout
== idle_in_transaction_session_timeout
SET
BEGIN
     ?column?
-------------------
 BEGIN 후 2초 쉬기
(1 row)

FATAL:  terminating connection due to idle-in-transaction timeout
server closed the connection unexpectedly
	This probably means the server terminated abnormally
	before or while processing the request.
connection to server was lost
```

`statement_timeout`은 쿼리만 취소하고 접속은 남깁니다. `idle_in_transaction_session_timeout`은 트랜잭션을 열어 둔 채 노는 세션의 **접속을 끊어** 잠금과 스냅샷을 풀어 줍니다([03강](03-locks.md), [05강](05-vacuum-hot.md)의 원인 세션을 자동으로 막는 장치). 운영에서는 `ALTER ROLE app SET ...`처럼 앱 역할에만 겁니다.

### LAB 7-4. 종합 장애 훈련

아래 스크립트는 문제 세 개를 동시에 일으킵니다. 스크립트를 실행한 뒤 **답을 보지 말고** 2장의 표와 4장의 명령으로 원인 세션을 찾아 정리합니다.

```bash
pg -q -c "DROP TABLE IF EXISTS dd.drill" -c "CREATE TABLE dd.drill (id int PRIMARY KEY, v int)" \
      -c "INSERT INTO dd.drill SELECT g, 0 FROM generate_series(1, 1000) g"
pg -qAt -c "SET application_name = 'forgot-commit'; BEGIN; UPDATE dd.drill SET v = 1 WHERE id = 1; SELECT pg_sleep(120);" >/dev/null 2>&1 &
sleep 0.5
for i in 1 2 3; do
  pg -qAt -c "SET application_name = 'api-$i'; UPDATE dd.drill SET v = v + 1 WHERE id = 1;" >/dev/null 2>&1 &
done
pg -qAt -c "SET application_name = 'report'; SELECT count(*) FROM commerce.order_items a, commerce.order_items b WHERE a.order_id < 3000 AND b.order_id < 3000 AND a.unit_price > b.unit_price;" >/dev/null 2>&1 &
sleep 2
echo "장애 발생. 지금부터 원인을 찾으세요."
```

<details><summary>풀이 보기</summary>

```bash
pg -c "SELECT pid, application_name AS app, state, wait_event_type AS wait, pg_blocking_pids(pid) AS blocked_by,
              now() - xact_start AS xact_age, left(query, 50) AS query
       FROM pg_stat_activity WHERE backend_type = 'client backend' AND pid <> pg_backend_pid()
       ORDER BY xact_start;"
```

예상 출력(PID와 api 순서는 실행마다 다름). 보통 5줄이지만, 빠른 CPU에서는 `report`가 2초 안에 끝나 4줄일 수 있습니다:

<!-- lab: expect -->
```text
 pid |      app      | state  |  wait   | blocked_by |    xact_age     |                       query
-----+---------------+--------+---------+------------+-----------------+----------------------------------------------------
  79 | forgot-commit | active | Timeout | {}         | 00:00:02.514346 | SET application_name = 'forgot-commit'; BEGIN; UPD
...
```

- `api-*` 세 개가 `Lock` 대기입니다. 사슬(107 → 105·106 → 105 → 80)을 따라가면 맨 앞은 `forgot-commit`입니다. 이 세션을 정리합니다.
- `report`는 대기 없이 CPU를 쓰는 무거운 쿼리입니다(자기 조인). 취소합니다. 취소 결과가 2줄로 나오면 병렬 워커가 같은 이름으로 함께 보인 것입니다.

```bash
pg -c "SELECT application_name, pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name = 'forgot-commit';"
pg -c "SELECT application_name, pg_cancel_backend(pid)    FROM pg_stat_activity WHERE application_name = 'report';"
sleep 1
pg -c "SELECT count(*) AS still_waiting FROM pg_stat_activity WHERE wait_event_type = 'Lock';"
pg -Atc "SELECT 'id=1 v=' || v FROM dd.drill WHERE id = 1"
```

예상 출력: `still_waiting = 0`, `id=1 v=3`. `forgot-commit`의 UPDATE는 롤백되고 api 3건이 차례로 반영됐습니다. 회복 확인까지 해야 훈련이 끝납니다.

</details>

### 정리

```bash
pg -c "DROP TABLE IF EXISTS dd.drill"
pg -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE application_name IN ('forgot-commit', 'report')" >/dev/null
```

코스 전체를 마쳤다면 `lab_down`으로 데이터까지 지웁니다. 다시 `lab_up`하면 초기 데이터가 새로 만들어집니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| `max_connections` 변경은 재시작 필요 | 장애 중에 바로 늘릴 수 없음 | 평소에 풀러 도입, 앱 풀 크기 합계 관리 |
| 슈퍼유저 예약 자리(`superuser_reserved_connections` 3) | 일반 역할은 `max_connections - 3`에서 거절, 슈퍼유저는 접속 가능 | 장애 대응용 관리자 접속 경로 확보 |
| `pg_stat_statements`는 서버 기동 시 로드 | 나중에 쓰려면 재시작 필요 | 처음부터 `shared_preload_libraries`에 포함 |
| `pg_stat_statements`는 상한 5,000종류 | 동적 SQL이 많으면 오래된 항목이 밀려남 | `pg_stat_statements.max` 조정, 쿼리 파라미터화 |
| 통계 뷰의 `n_live_tup` 등은 추정치 | 정확한 행 수와 다름 | 정확한 값이 필요하면 `count(*)` |
| 타임아웃을 서버 전체에 짧게 | 백업·인덱스 생성·배치까지 끊김 | 역할·DB 단위로 설정 |
| `pg_terminate_backend` 남용 | 앱이 오류를 받고 재시도 폭주 가능 | 원인 세션만 정확히, cancel 먼저 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `FATAL: sorry, too many clients already` | `SELECT state, application_name, count(*) FROM pg_stat_activity GROUP BY 1,2 ORDER BY 3 DESC;` |
| `FATAL: remaining connection slots are reserved` | 일반 역할 자리가 다 참. 슈퍼유저로 접속해 원인 확인 |
| 전부 멈춤 | `wait_event_type = 'Lock'` 세션의 `pg_blocking_pids` 사슬 맨 앞 ([03강](03-locks.md)) |
| CPU 100% | `state = 'active'`이고 wait 없는 세션, `pg_stat_statements` 상위 쿼리 |
| `temporary file` 로그가 많음 | `pg_stat_database.temp_bytes`, 해당 쿼리의 `Sort Method: external merge` → `work_mem` |
| 디스크가 차 오름 | `pg_wal` 크기(슬롯·archive), 큰 테이블의 dead tuple, 임시 파일 |
| 재시작 후 느림 | shared buffers가 비어 있음(00강 LAB 0-3). 시간이 지나면 회복, 필요하면 `pg_prewarm` |

## 확인 문제

1. LAB 7-4에서 `api-*` 중 일부의 `blocked_by`에 `forgot-commit`이 직접 보이지 않습니다. 왜 그런가요?
2. 앱 서버 10대가 각각 풀 크기 20으로 접속합니다. `max_connections = 100`이면 어떤 일이 생기나요?
3. `idle_in_transaction_session_timeout`을 앱 역할에 30초로 걸었습니다. 어떤 문제를 막아 주나요?

<details><summary>답 보기</summary>

1. 같은 행을 기다리는 세션들은 줄을 섭니다. 뒤에 온 세션은 앞에서 기다리는 다른 api 세션에 막힌 것으로 보입니다. `pg_blocking_pids` 사슬을 끝까지 따라가야 진짜 원인이 나옵니다.
2. 최대 200개를 열려고 하므로 약 100개가 거절됩니다. 풀 크기를 줄이거나 PgBouncer로 접속을 모읍니다.
3. commit을 잊은 세션이 잠금(03강)과 스냅샷(05강, VACUUM 방해)을 무한히 붙잡는 것을 막습니다. 30초 뒤 접속이 끊기며 트랜잭션이 롤백됩니다.

</details>

---

[← 06 백업과 복제](06-backup-replication.md) · [학습 순서](../learning-path.md) · [심화 트랙 →](../learning-path.md#4-심화-트랙)

다음 강의는 [주문 3번은 사라졌는데 다음 번호는 왜 4번일까?](08-objects-and-ownership.md)입니다.
