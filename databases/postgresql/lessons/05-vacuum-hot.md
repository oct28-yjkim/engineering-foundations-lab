# 05. VACUUM과 HOT 딥다이브 — 옛 버전은 언제 치워지나

[← 04 플래너와 인덱스](04-planner-indexes.md) · [학습 순서](../learning-path.md) · [다음: 06 백업과 복제 →](06-backup-replication.md)

[용어 사전](../glossary.md) · [공식 문서: 정기 VACUUM](https://www.postgresql.org/docs/18/routine-vacuuming.html) · [VACUUM 명령](https://www.postgresql.org/docs/18/sql-vacuum.html) · [HOT](https://www.postgresql.org/docs/18/storage-hot.html) · [autovacuum 설정](https://www.postgresql.org/docs/18/runtime-config-vacuum.html)

행을 많이 지우고 **`VACUUM`**까지 실행했는데 파일 크기가 그대로입니다. 일반적인 VACUUM은 더 이상 읽을 일이 없는 옛 행의 자리를 다시 쓸 수 있게 정리합니다. 오래 열린 트랜잭션이 이 정리를 언제 막는지도 살펴봅니다.

이 강의를 마치면:

- 전체 UPDATE 후 테이블이 두 배가 되고, VACUUM 후 크기는 그대로지만 다음 UPDATE에서 더 커지지 않는 것을 봅니다.
- 열린 트랜잭션 하나 때문에 VACUUM이 `dead but not yet removable`을 남기는 것을 봅니다.
- `fillfactor`와 인덱스 유무에 따라 HOT 비율이 달라지는 것을 측정합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| dead tuple | 줄 그어 지운 옛 기록 | 행을 수정하거나 삭제한 뒤 더 이상 조회할 필요가 없지만 아직 공간을 차지하는 이전 버전 |
| VACUUM | 지운 줄 자리를 빈칸으로 표시 | dead tuple 제거, 빈 공간을 FSM에 등록, Visibility Map 갱신. 파일은 안 줄어듦 |
| VACUUM FULL | 공책을 새로 옮겨 적기 | 테이블을 새 파일로 다시 씀. 크기는 줄지만 **AccessExclusive 잠금**으로 읽기·쓰기 모두 막음 |
| autovacuum | 자동 청소부 | dead tuple이 `50 + 행 수 × 20%`를 넘으면 자동으로 VACUUM·ANALYZE |
| xmin horizon | 청소 가능 경계선 | 살아 있는 스냅샷 중 가장 오래된 것. 그보다 나중에 죽은 버전은 못 치움 |
| HOT update | 같은 쪽에 고쳐 쓰고 화살표 | 인덱스 열이 안 바뀌고 같은 페이지에 자리가 있으면, 인덱스 갱신 없이 페이지 안에서 연결 |
| fillfactor | 공책 한 장에 여백 남기기 | 페이지를 몇 %까지만 채울지. 여백이 HOT update 공간이 됨 |
| bloat | 빈칸 많은 공책 | dead tuple이나 재사용 안 된 빈 공간으로 테이블·인덱스가 필요 이상 큰 상태 |
| freeze | 오래된 기록에 "영구" 도장 | XID가 한 바퀴 돌기 전에 오래된 행을 "모두에게 보임"으로 표시 |

## 2. 구조

**그림 5-1. 물리 구조: heap 페이지 칸·인덱스·FSM·VM과 autovacuum worker**

```mermaid
flowchart TB
    subgraph PAGE["heap 페이지"]
        L1["lp1 → (redirect) lp3"]
        L2["lp2: id=2 (live)"]
        L3["lp3: id=1 v2 (live)"]
        L4["lp4: id=5 (dead)"]
    end
    IDX["인덱스<br/>id=1 → lp1<br/>id=2 → lp2<br/>id=5 → lp4"] --> PAGE
    AV["autovacuum launcher"] -->|"임계값 넘은 테이블"| W["autovacuum worker"]
    W -->|"1. heap에서 dead 찾기"| PAGE
    W -->|"2. 인덱스에서 dead 항목 제거"| IDX
    W -->|"3. heap 칸 비우기"| PAGE
    W -->|"4. 빈 공간 기록"| FSM[("FSM")]
    W -->|"5. 모두 보이는 페이지 표시"| VM[("Visibility Map")]
    OLD["오래 열린 트랜잭션<br/>backend_xmin=934"] -.->|"xmin horizon을 붙잡음"| W
```

**그림 5-2. 논리 구조: 행 버전의 수명과 HOT 조건**

```mermaid
flowchart LR
    LIVE["live 버전"] -- "UPDATE·DELETE 커밋" --> DEAD["dead 버전<br/>아직 볼 수 있는 트랜잭션이 있을 수 있음"]
    DEAD -- "xmin horizon이 지나감" --> REC["정리 대상"]
    REC -- "VACUUM" --> FREE["빈 칸<br/>FSM에 기록"]
    FREE -- "새 INSERT·UPDATE가 재사용" --> LIVE
    LIVE -- "같은 페이지에 자리 있음 +<br/>인덱스 열이 안 바뀜" --> HOT["HOT update<br/>인덱스는 그대로, 옛 칸은 redirect"]
    HOT --> DEAD
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class LIVE,DEAD,FREE store
    class REC,HOT proc
```

HOT update에서는 인덱스가 계속 옛 칸(lp1)을 가리키고, 옛 칸은 새 버전(lp3)으로 가는 **redirect**가 됩니다. 인덱스를 고치지 않으니 쓰기 비용과 인덱스 부풀림이 줄어듭니다.

## 3. 동작 흐름: 긴 트랜잭션이 VACUUM을 막는 순서

**그림 5-3. 동작 흐름: 긴 트랜잭션이 VACUUM을 막는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant L as 세션 L (긴 트랜잭션)
    participant U as 세션 U
    participant V as VACUUM
    L->>L: BEGIN REPEATABLE READ#59; SELECT 1 (스냅샷, xmin=934)
    U->>U: UPDATE 1만 행 (옛 버전 1만 개 생김, XID 934 이후)
    V->>V: horizon 계산 → 934 (L의 스냅샷)
    V-->>V: 그 뒤에 지워진 버전은 L이 볼 수도 있음 → 못 치움
    Note over V: tuples: 10000 are dead but not yet removable
    L->>L: COMMIT
    V->>V: 다시 실행 → horizon 전진 → 1만 개 제거
```

L이 실제로 그 테이블을 읽지 않았어도, **데이터베이스 전체**에서 가장 오래된 스냅샷이 경계선이 됩니다. 복제본의 `hot_standby_feedback`, 사용하지 않는 복제 슬롯, 준비된 트랜잭션(`PREPARE TRANSACTION`)도 같은 방식으로 경계선을 붙잡습니다.

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| dead tuple·마지막 청소 | `SELECT relname, n_live_tup, n_dead_tup, last_autovacuum, last_autoanalyze FROM pg_stat_user_tables;` |
| HOT 비율 | `SELECT relname, n_tup_upd, n_tup_hot_upd FROM pg_stat_user_tables;` |
| 수동 청소 | `VACUUM (VERBOSE, ANALYZE) t;` |
| 진행률 | `SELECT * FROM pg_stat_progress_vacuum;` |
| 청소를 막는 세션 | `SELECT pid, backend_xmin, xact_start, state FROM pg_stat_activity WHERE backend_xmin IS NOT NULL ORDER BY age(backend_xmin) DESC;` |
| 테이블별 autovacuum 설정 | `ALTER TABLE t SET (autovacuum_vacuum_scale_factor = 0.02, fillfactor = 80);` |
| XID 나이 | `SELECT datname, age(datfrozenxid) FROM pg_database;` |
| 크기 되돌리기 | `VACUUM FULL t;`(잠금 주의) 또는 `pg_repack` 확장 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　변경한 열과 페이지 여유 → 죽은 튜플과 HOT 갱신 수

1. **Skydive에 요청** “이 실습에서 ‘변경한 열과 페이지 여유’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 5-1. UPDATE 후 부풀고, VACUUM 후 재사용’입니다.
3. **결과 확인** **죽은 튜플과 HOT 갱신 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 1천만 행 테이블을 전부 DELETE하고 VACUUM했습니다. 디스크 사용량은 어떻게 되나요?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

autovacuum이 중간에 끼어들지 않도록 실험 테이블에서만 끕니다(`autovacuum_enabled = off`).

```bash
source databases/postgresql/labs/env.sh   # 저장소 루트에서
lab_up                                   # 기동 + Healthy 대기 + 실험 스키마 dd
```

### LAB 5-1. UPDATE 후 부풀고, VACUUM 후 재사용

```bash
pg -qAt <<'SQL'
DROP TABLE IF EXISTS dd.v;
CREATE TABLE dd.v (id int PRIMARY KEY, counter int, note text) WITH (autovacuum_enabled = off);
INSERT INTO dd.v SELECT g, 0, 'n' FROM generate_series(1, 100000) g;
VACUUM ANALYZE dd.v;
SELECT '처음 크기: ' || pg_size_pretty(pg_table_size('dd.v'));
UPDATE dd.v SET counter = counter + 1;
SELECT pg_stat_force_next_flush() \gset
SELECT '전체 UPDATE 후: ' || pg_size_pretty(pg_table_size('dd.v')) || ', dead ' || n_dead_tup
  FROM pg_stat_user_tables WHERE relid = 'dd.v'::regclass;
VACUUM dd.v;
SELECT pg_stat_force_next_flush() \gset
SELECT 'VACUUM 후: ' || pg_size_pretty(pg_table_size('dd.v')) || ', dead ' || n_dead_tup
  FROM pg_stat_user_tables WHERE relid = 'dd.v'::regclass;
UPDATE dd.v SET counter = counter + 1;
SELECT '두 번째 UPDATE 후: ' || pg_size_pretty(pg_table_size('dd.v'));
SQL
```

예상 출력:

<!-- lab: expect -->
```text
처음 크기: 4368 kB
전체 UPDATE 후: 8696 kB, dead 100000
VACUUM 후: 8696 kB, dead 0
두 번째 UPDATE 후: 8696 kB
```

전체 UPDATE로 새 버전 10만 개가 추가되어 두 배가 됐습니다. VACUUM은 dead tuple을 치웠지만 **파일 크기는 그대로**입니다. 대신 그 빈자리를 두 번째 UPDATE가 재사용해서 더 커지지 않았습니다. autovacuum이 제때 돌면 테이블은 "적당히 큰 크기"에서 안정됩니다.

### LAB 5-2. 긴 트랜잭션이 VACUUM을 막는다

```bash
pg -q -c "VACUUM dd.v"
# 세션 L: 스냅샷을 잡은 채 6초 유지
pg -qAt -c "BEGIN ISOLATION LEVEL REPEATABLE READ; SELECT 1; SELECT pg_sleep(6); COMMIT;" >/dev/null &
sleep 1
pg -qAt -c "UPDATE dd.v SET counter = counter + 1 WHERE id <= 10000"
pg -c "VACUUM (VERBOSE) dd.v" 2>&1 | grep -m1 -E '^tuples:'
pg -c "SELECT pid, state, backend_xmin, now() - xact_start AS xact_age
       FROM pg_stat_activity WHERE backend_xmin IS NOT NULL AND pid <> pg_backend_pid();"
wait
pg -c "VACUUM (VERBOSE) dd.v" 2>&1 | grep -m1 -E '^tuples:'
```

예상 출력(remain은 추정치라 실행마다 조금 다름):

<!-- lab: expect -->
```text
tuples: 0 removed, 109924 remain, 10000 are dead but not yet removable
 pid | state  | backend_xmin |    xact_age
-----+--------+--------------+-----------------
 641 | active |          826 | 00:00:01.375955
(1 row)

tuples: 10000 removed, 99855 remain, 0 are dead but not yet removable
```

L이 열려 있는 동안 VACUUM은 1만 개를 **치울 수 없다고** 보고합니다. L이 끝나자 같은 VACUUM이 1만 개를 제거했습니다. 운영에서 "autovacuum이 계속 도는데 테이블이 줄지 않는다"면 거의 항상 이 경우입니다. 범인은 `pg_stat_activity`에서 `backend_xmin`이 가장 오래된 세션입니다.

### LAB 5-3. HOT update와 fillfactor

```bash
for FF in 100 70; do
pg -qAt <<SQL
DROP TABLE IF EXISTS dd.hot;
CREATE TABLE dd.hot (id int PRIMARY KEY, counter int, note text) WITH (fillfactor = $FF, autovacuum_enabled = off);
INSERT INTO dd.hot SELECT g, 0, 'n' FROM generate_series(1, 100000) g;
VACUUM ANALYZE dd.hot;
UPDATE dd.hot SET counter = counter + 1 WHERE id % 10 = 0;
SELECT pg_stat_force_next_flush() \gset
SELECT 'fillfactor=$FF: 크기 ' || pg_size_pretty(pg_table_size('dd.hot')) || ', HOT ' || n_tup_hot_upd || '/' || n_tup_upd
  FROM pg_stat_user_tables WHERE relid = 'dd.hot'::regclass;
SQL
done
# 인덱스가 걸린 컬럼을 바꾸면 HOT이 안 됨
pg -qAt <<'SQL'
CREATE INDEX hot_counter_idx ON dd.hot (counter);
UPDATE dd.hot SET counter = counter + 1 WHERE id % 10 = 1;
UPDATE dd.hot SET note = 'm' WHERE id % 10 = 2;
SELECT pg_stat_force_next_flush() \gset
SELECT '인덱스 추가 후 누적 HOT ' || n_tup_hot_upd || '/' || n_tup_upd FROM pg_stat_user_tables WHERE relid = 'dd.hot'::regclass;
SQL
```

예상 출력:

<!-- lab: expect -->
```text
fillfactor=100: 크기 4800 kB, HOT 0/10000
fillfactor=70: 크기 6248 kB, HOT 10000/10000
인덱스 추가 후 누적 HOT 20000/30000
```

`fillfactor=100`(기본)은 페이지가 꽉 차 있어 새 버전이 다른 페이지로 가야 하므로 HOT이 0건입니다. 70으로 30% 여백을 두면 테이블은 커지지만(6248 kB) 1만 건 모두 HOT입니다. `counter`에 인덱스를 만든 뒤에는 counter를 바꾼 1만 건은 HOT이 아니고, 인덱스 없는 `note`를 바꾼 1만 건은 HOT이라 누적이 20000/30000이 됐습니다. **자주 바뀌는 열에 꼭 필요하지 않은 인덱스를 걸지 않는 것**이 HOT을 지키는 방법입니다.

### LAB 5-4. autovacuum 기준과 XID 나이

```bash
pg -c "SELECT name, setting FROM pg_settings
       WHERE name IN ('autovacuum_vacuum_threshold', 'autovacuum_vacuum_scale_factor',
                      'autovacuum_naptime', 'autovacuum_max_workers', 'autovacuum_freeze_max_age');"
pg -c "SELECT datname, age(datfrozenxid) AS xid_age FROM pg_database ORDER BY 2 DESC;"
```

예상 출력(xid_age는 환경마다 다름):

<!-- lab: expect -->
```text
              name              |  setting
--------------------------------+-----------
 autovacuum_freeze_max_age      | 200000000
 autovacuum_max_workers         | 3
 autovacuum_naptime             | 60
 autovacuum_vacuum_scale_factor | 0.2
 autovacuum_vacuum_threshold    | 50
(5 rows)

  datname  | xid_age
-----------+---------
 postgres  |      94
 lab       |      94
 template1 |      94
 template0 |      94
(4 rows)
```

10만 행 테이블은 dead tuple이 50 + 100,000 × 0.2 = 20,050개를 넘으면 autovacuum 대상입니다. 1억 행 테이블이면 2천만 개가 쌓여야 돌기 때문에, 큰 테이블은 `autovacuum_vacuum_scale_factor`를 테이블별로 낮춥니다. `xid_age`가 2억(`autovacuum_freeze_max_age`)에 가까워지면 autovacuum이 강제로 동결 작업을 시작합니다.

### 정리

```bash
pg -c "DROP TABLE IF EXISTS dd.v, dd.hot"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 일반 VACUUM은 파일을 거의 못 줄임 | 한 번 부푼 테이블은 그 크기 유지 (끝부분 빈 페이지만 반환) | 부풀기 전에 autovacuum 튜닝. 줄여야 하면 `pg_repack` 또는 점검 시간에 VACUUM FULL |
| VACUUM FULL은 AccessExclusive | 실행 동안 SELECT도 막힘, 디스크 2배 필요 | 운영 중에는 `pg_repack`(짧은 잠금만) |
| 긴 트랜잭션·버려진 슬롯 | dead tuple이 계속 쌓임 | `idle_in_transaction_session_timeout`, 슬롯 감시([06강](06-backup-replication.md)) |
| XID 고갈(wraparound) | 동결이 계속 실패하면 약 20억에서 쓰기 거부 | `age(datfrozenxid)` 경보(예: 10억), 동결을 막는 원인 제거 |
| autovacuum을 끄면 | 통계도 안 갱신되어 계획까지 나빠짐 | 끄지 말고 테이블별로 조정 |
| 인덱스도 부풂 | HOT이 아닌 UPDATE마다 인덱스 항목 추가 | `REINDEX CONCURRENTLY idx` |
| `fillfactor` 변경은 새로 쓰는 페이지부터 | 기존 페이지는 그대로 | 변경 후 `pg_repack`이나 VACUUM FULL로 재작성 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 테이블이 계속 커짐 | `n_dead_tup`, `last_autovacuum`. VACUUM VERBOSE의 `dead but not yet removable` → 오래된 `backend_xmin`, `pg_replication_slots`, `pg_prepared_xacts` |
| autovacuum이 한 테이블에서 몇 시간째 | `pg_stat_progress_vacuum`의 phase, `autovacuum_vacuum_cost_limit`(속도 제한) |
| 로그에 `must be vacuumed within N transactions` | XID 고갈 임박. 막는 원인 제거 후 해당 DB에 `VACUUM (FREEZE, VERBOSE)` |
| Index Only Scan의 Heap Fetches 증가 | Visibility Map이 비었음 → VACUUM 주기 |
| UPDATE가 느리고 WAL이 많음 | `n_tup_hot_upd / n_tup_upd` 비율. 자주 바뀌는 열의 인덱스 재검토, fillfactor |

## 확인 문제

1. 1천만 행 테이블을 전부 DELETE하고 VACUUM했습니다. 디스크 사용량은 어떻게 되나요?
2. 개발자가 BEGIN만 하고 점심을 먹으러 갔습니다. 테이블과 무관한 세션인데 왜 문제가 되나요?
3. `status` 열을 자주 바꾸는 테이블에 `status` 인덱스를 추가했더니 쓰기가 느려졌습니다. 이유는?

<details><summary>답 보기</summary>

1. 거의 줄지 않습니다. VACUUM은 빈 공간을 재사용 가능하게 표시할 뿐이고, 파일 끝의 완전히 빈 페이지만 OS에 돌려줍니다. 실제로 줄이려면 TRUNCATE(전부 지울 때)나 VACUUM FULL·pg_repack이 필요합니다.
2. 그 세션의 스냅샷(backend_xmin)이 데이터베이스 전체의 청소 경계선을 붙잡아, 모든 테이블의 dead tuple을 치울 수 없게 됩니다. `idle in transaction` 세션은 XID를 받기 전이라도 스냅샷을 잡은 상태면 같은 문제를 일으킵니다.
3. 인덱스가 걸린 열이 바뀌면 HOT update가 불가능해져, 매 UPDATE마다 모든 인덱스에 새 항목을 넣고 WAL도 늘어납니다.

</details>

---

[← 04 플래너와 인덱스](04-planner-indexes.md) · [학습 순서](../learning-path.md) · [다음: 06 백업과 복제 →](06-backup-replication.md)
