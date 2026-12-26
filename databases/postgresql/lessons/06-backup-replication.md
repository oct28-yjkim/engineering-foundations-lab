# 06. 백업과 복제 딥다이브 — 살릴 수 있는 사본 만들기

[← 05 VACUUM과 HOT](05-vacuum-hot.md) · [학습 순서](../learning-path.md) · [다음: 07 운영과 장애 대응 →](07-operations.md)

[용어 사전](../glossary.md) · [공식 문서: 백업과 복원](https://www.postgresql.org/docs/18/backup.html) · [pg_basebackup](https://www.postgresql.org/docs/18/app-pgbasebackup.html) · [스트리밍 복제](https://www.postgresql.org/docs/18/warm-standby.html#STREAMING-REPLICATION) · [복제 슬롯](https://www.postgresql.org/docs/18/warm-standby.html#STREAMING-REPLICATION-SLOTS)

다른 버전의 서버로 옮길 때는 `pg_dump`로 표의 구조와 데이터를 내보낼 수 있습니다. 장애에 대비해 대기 서버를 두려면 `pg_basebackup`으로 데이터 파일을 복사하고 이후 변경 기록을 계속 받습니다. 대기 서버가 주 서버 역할을 넘겨받는 과정까지 확인합니다.

이 강의를 마치면:

- `pg_dump`로 백업하고 다른 DB에 복원해 합계로 검증합니다.
- 두 번째 컨테이너에 `pg_basebackup`으로 복제본을 만들고, 주 서버의 INSERT가 복제본에 보이는 것을 확인합니다.
- 복제본을 멈췄을 때 복제 슬롯이 WAL을 붙잡는 것을 보고, promote 후 타임라인이 바뀌는 것을 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 논리 백업 | 장부를 손으로 옮겨 적기 | `pg_dump`. 테이블 정의와 데이터를 SQL/아카이브로 꺼냄. 한 DB 단위 |
| 물리 백업 | 장부를 통째로 복사기에 | `pg_basebackup`으로 데이터 디렉터리 전체를 복사한 백업. 같은 메이저 버전에서 사용합니다. |
| primary | 원본 장부 | 쓰기를 받는 주 서버 |
| standby (replica) | 실시간 사본 | WAL을 받아 계속 재생하는 서버. 읽기만 가능 |
| streaming replication | 영수증을 실시간 전달 | primary의 walsender → standby의 walreceiver로 WAL 전송 |
| replication slot | "이 사본이 받아 갈 때까지 영수증 보관" 예약 | standby가 아직 안 받은 WAL을 primary가 지우지 않게 함 |
| promote | 사본을 원본으로 승격 | standby가 복구를 멈추고 쓰기를 받기 시작 |
| timeline | 역사가 갈라진 지점 번호 | promote하면 1 → 2. WAL 파일 이름 앞 8자리 |
| PITR | 특정 시각으로 되감기 | 물리 백업 + 보관된 WAL을 원하는 시점까지만 재생 |
| RPO / RTO | 잃어도 되는 양 / 복구까지 걸리는 시간 | 백업 전략을 정하는 두 기준 |

## 2. 구조

**그림 6-1. 물리 구조: primary·standby 컨테이너와 WAL 전송**

```mermaid
flowchart LR
    subgraph P["primary (compose 서비스 postgres)"]
        PB["backend<br/>INSERT/UPDATE"] --> PW[("pg_wal")]
        PW --> WS["walsender"]
        SL[("slot replica1<br/>restart_lsn")]
        WS --- SL
    end
    subgraph S["standby (컨테이너 pg-replica)"]
        WR["walreceiver"] --> SW[("pg_wal")]
        SW --> ST["startup 프로세스<br/>WAL 재생"]
        ST --> SD[("데이터 파일")]
        RO["읽기 전용 backend"] --> SD
        SIG["standby.signal<br/>primary_conninfo"]
    end
    WS -- "TCP 5432<br/>replication 프로토콜" --> WR
    PD["pg_dump"] -- "SQL 수준 읽기" --> PB
    PD --> DUMP[("commerce.dump")]
```

**그림 6-2. 논리 구조: 백업·복제 방법별 복구 범위**

```mermaid
flowchart LR
    DB["운영 DB"] --> D1["pg_dump<br/>논리 백업"]
    DB --> D2["pg_basebackup<br/>파일 사본"]
    DB --> D3["스트리밍 복제<br/>WAL 실시간 전송"]
    D2 --> AR["WAL 보관<br/>archive_command<br/>·archive_library"]
    D1 --> R1["백업 시점으로 복구<br/>다른 메이저 버전에도 가능"]
    AR --> R2["원하는 시점으로 복구 (PITR)"]
    D3 --> R3["promote로 즉시 전환<br/>실수한 DROP도 그대로 복제됨"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class D1,D2,D3,AR proc
    class R1,R2,R3 store
```

**백업 범위와 버전 이동**

| 방법 | 단위 | 다른 메이저 버전으로 |
| --- | --- | --- |
| `pg_dump` / `pg_restore` | DB·스키마·테이블 | 가능 (업그레이드에 사용) |
| `pg_basebackup` + WAL 보관 | 클러스터 전체 | 불가 |
| 스트리밍 복제본 | 클러스터 전체 | 불가 |

**복구 시점과 속도**

| 방법 | 특정 시점 복구 | 복구 속도(큰 DB) |
| --- | --- | --- |
| `pg_dump` / `pg_restore` | 불가 (백업 시점만) | 느림 (인덱스 재생성) |
| `pg_basebackup` + WAL 보관 | 가능 (PITR) | 빠름 (파일 복사 + WAL 재생) |
| 스트리밍 복제본 | — (항상 최신을 따라감) | 가장 빠름 (promote만) |

복제본은 **백업이 아닙니다.** primary에서 실수로 `DROP TABLE`하면 그 명령도 수 밀리초 만에 복제본에 재생됩니다.

## 3. 동작 흐름: 복제본 만들기부터 promote까지

**그림 6-3. 동작 흐름: 복제본 만들기부터 promote까지**

```mermaid
sequenceDiagram
    autonumber
    participant S as standby 컨테이너
    participant P as primary
    S->>P: pg_basebackup -C -S replica1 (슬롯 생성 + 체크포인트 요청)
    P-->>S: 데이터 디렉터리 전체 + 그동안의 WAL
    S->>S: -R 옵션: standby.signal, primary_conninfo 작성
    S->>S: postgres 기동 → "entering standby mode"
    S->>P: walreceiver 접속 (START_REPLICATION SLOT replica1)
    loop 계속
        P-->>S: 새 WAL 레코드
        S->>S: startup 프로세스가 재생
        S-->>P: 받은/재생한 위치 보고 (pg_stat_replication)
    end
    Note over P: primary 장애 가정
    S->>S: SELECT pg_promote()
    S->>S: 새 timeline 2 선택, 쓰기 허용
```

## 4. 기능 한눈에

| 기능 | 대표 명령 |
| --- | --- |
| 논리 백업 | `pg_dump -Fc -d lab -n commerce -f commerce.dump` |
| 논리 복원 | `pg_restore -d restore_test commerce.dump`, 목록만 `pg_restore -l` |
| 전체 클러스터 논리 백업 | `pg_dumpall` (역할·테이블스페이스 포함) |
| 물리 백업 | `pg_basebackup -D dir -X stream -c fast -P` |
| 복제 상태 (primary) | `SELECT * FROM pg_stat_replication;` |
| 복제 상태 (standby) | `SELECT pg_is_in_recovery(), pg_last_wal_replay_lsn(), now() - pg_last_xact_replay_timestamp();` |
| 슬롯 | `SELECT slot_name, active, restart_lsn FROM pg_replication_slots;`, `pg_drop_replication_slot('name')` |
| 승격 | `SELECT pg_promote();` |
| 백업 검증 | `pg_verifybackup dir` (pg_basebackup 결과), 복원 후 행 수·합계 비교 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　원본에 쓰고 복제본에서 읽는 시점 → 로그 재생 위치와 주문 ID

1. **Skydive에 요청** “이 실습에서 ‘원본에 쓰고 복제본에서 읽는 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 6-1. pg&#95;dump로 백업하고 복원 검증’입니다.
3. **결과 확인** **로그 재생 위치와 주문 ID**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** 복제본이 있으니 백업은 필요 없다는 의견에 어떻게 답하나요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/postgresql/labs/env.sh   # 저장소 루트에서
lab_up                                   # 기동 + Healthy 대기 + 실험 스키마 dd
pg -qc "CREATE TABLE IF NOT EXISTS dd.crash (id int, at timestamptz DEFAULT now())"
```

### LAB 6-1. pg_dump로 백업하고 복원 검증

```bash
pgsh 'pg_dump -U lab -d lab -n commerce -Fc -f /tmp/commerce.dump && du -h --apparent-size /tmp/commerce.dump'
pgsh 'dropdb -U lab --if-exists restore_test && createdb -U lab restore_test'
pgsh 'pg_restore -U lab -d restore_test /tmp/commerce.dump'
echo "원본: $(pg -Atc 'SELECT count(*), sum(total_amount) FROM commerce.orders')"
echo "복원: $(pgsh "psql -X -U lab -d restore_test -Atc 'SELECT count(*), sum(total_amount) FROM commerce.orders'")"
```

예상 출력:

<!-- lab: expect -->
```text
4.1M	/tmp/commerce.dump
원본: 100000|188203864.49
복원: 100000|188203864.49
```

7.5MB 테이블 4개가 압축 포맷(`-Fc`)으로 4.1MB가 됐습니다. **백업은 복원해서 숫자를 맞춰 봐야 끝납니다.** 파일이 있다는 것만으로는 살릴 수 있다는 증거가 되지 않습니다.

### LAB 6-2. 스트리밍 복제본 만들기

primary에 복제 접속을 허용합니다(학습용 설정. 운영에서는 복제 전용 역할과 IP 대역을 지정).

```bash
pgsh 'grep -q "^host replication all all" "$PGDATA/pg_hba.conf" || echo "host replication all all scram-sha-256" >> "$PGDATA/pg_hba.conf"'
pg -Atc "SELECT pg_reload_conf()"
pg -Atc "SHOW wal_level" -c "SHOW max_wal_senders"
```

예상 출력: `t`, `replica`, `10`. PG18 기본값이 이미 복제 가능한 설정입니다.

같은 Docker 네트워크에 복제본 컨테이너를 띄웁니다.

```bash
docker rm -f pg-replica 2>/dev/null
pg -Atc "SELECT pg_drop_replication_slot('replica1') FROM pg_replication_slots WHERE slot_name = 'replica1'"
docker run -d --name pg-replica --network "$PG_NETWORK" -e PGPASSWORD=lab_password postgres:18.7-trixie bash -c '
    D=/var/lib/postgresql/18/replica
    mkdir -p "$D" && chown postgres "$D" && chmod 700 "$D"
    gosu postgres pg_basebackup -h postgres -U lab -D "$D" -R -X stream -C -S replica1 -c fast
    exec gosu postgres postgres -D "$D"'
sleep 10
docker logs pg-replica 2>&1 | grep -E 'standby|streaming|ready'
pg -x -c "SELECT application_name, state, sync_state, sent_lsn, replay_lsn, replay_lag FROM pg_stat_replication"
```

예상 출력:

<!-- lab: expect -->
```text
d7bef7b6fee9704b9a3b304aa0c5d61fe21008f6895234dd1188c074bd5983b3
2026-12-06 08:23:23.586 UTC [27] LOG:  entering standby mode
2026-12-06 08:23:23.587 UTC [1] LOG:  database system is ready to accept read-only connections
2026-12-06 08:23:23.597 UTC [28] LOG:  started streaming WAL from primary at 0/15000000 on timeline 1
-[ RECORD 1 ]----+----------------
application_name | walreceiver
state            | streaming
sync_state       | async
sent_lsn         | 0/15000000
replay_lsn       | 0/15000000
replay_lag       | 00:00:00.000115
```

`pg_basebackup` 옵션: `-R`은 standby 설정 파일을 만들고, `-C -S replica1`은 슬롯을 만들며, `-c fast`는 체크포인트를 즉시 요청합니다(없으면 다음 정기 체크포인트까지 최대 5분 기다림).

### LAB 6-3. 복제 확인과 읽기 전용

<!-- lab: expect-fail -->
```bash
pg -c "INSERT INTO dd.crash(id) VALUES (2)"
sleep 1
pgr -Atc "SELECT pg_is_in_recovery(), array_agg(id ORDER BY id) FROM dd.crash"
pgr -c "INSERT INTO dd.crash(id) VALUES (99)"
```

예상 출력(01강 LAB을 했다면 `{1,2}`, 이 강의만 했다면 `{2}`):

<!-- lab: expect -->
```text
INSERT 0 1
t|{1,2}
ERROR:  cannot execute INSERT in a read-only transaction
```

### LAB 6-4. 복제본이 멈추면 슬롯이 WAL을 붙잡는다

```bash
docker stop pg-replica >/dev/null
pg -qc "CREATE TABLE IF NOT EXISTS dd.bulk (id int, pad text)" \
   -c "INSERT INTO dd.bulk SELECT g, repeat('w', 200) FROM generate_series(1, 100000) g"
pg -c "SELECT slot_name, active, pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained_wal FROM pg_replication_slots"
docker start pg-replica >/dev/null; sleep 5
pg -c "SELECT slot_name, active, pg_size_pretty(pg_wal_lsn_diff(pg_current_wal_lsn(), restart_lsn)) AS retained_wal FROM pg_replication_slots"
```

예상 출력(보관량은 실행마다 25~32MB 정도):

<!-- lab: expect -->
```text
 slot_name | active | retained_wal
-----------+--------+--------------
 replica1  | f      | 25 MB
(1 row)

 slot_name | active | retained_wal
-----------+--------+--------------
 replica1  | t      | 0 bytes
(1 row)
```

복제본이 꺼진 동안 primary는 복제본이 받아 갈 WAL 약 30MB를 지우지 않고 보관했고, 복제본이 다시 붙자 따라잡아 0이 됐습니다. 복제본을 **영영 버리고 슬롯을 남겨 두면** primary의 `pg_wal`이 디스크가 찰 때까지 커집니다. `max_slot_wal_keep_size`로 상한을 둘 수 있습니다.

### LAB 6-5. promote와 타임라인

primary가 죽었다고 가정하고 복제본을 승격합니다.

```bash
pgr -Atc "SELECT pg_promote()" -c "SELECT pg_is_in_recovery()"
pgr -c "INSERT INTO dd.crash(id) VALUES (3)" \
    -c "SELECT substr(pg_walfile_name(pg_current_wal_lsn()), 1, 8) AS timeline"
docker logs pg-replica 2>&1 | grep -E 'promote|new timeline'
```

예상 출력:

<!-- lab: expect -->
```text
t
f
INSERT 0 1
 timeline
----------
 00000002
(1 row)

2026-12-06 08:23:40.310 UTC [26] LOG:  received promote request
2026-12-06 08:23:40.315 UTC [26] LOG:  selected new timeline ID: 2
```

승격된 서버는 쓰기를 받고, WAL 파일 이름이 `00000002...`로 바뀌었습니다. 이제 원래 primary와 복제본은 **역사가 갈라졌습니다.** 옛 primary를 그대로 다시 켜서 쓰면 두 서버가 각자 쓰기를 받는 split-brain이 됩니다. 옛 primary는 버리고 새 primary에서 다시 복제본을 만들거나 `pg_rewind`로 되돌려 붙입니다.

### 정리

```bash
docker rm -f pg-replica
pg -Atc "SELECT pg_drop_replication_slot('replica1') FROM pg_replication_slots WHERE slot_name = 'replica1'"
pg -c "DROP TABLE IF EXISTS dd.bulk, dd.crash"
pgsh 'dropdb -U lab --if-exists restore_test; rm -f /tmp/commerce.dump'
```

**슬롯 삭제를 빼먹지 않습니다.** 컨테이너만 지우면 primary에 비활성 슬롯이 남아 WAL이 계속 쌓입니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 복제본은 백업이 아님 | 실수로 지운 데이터도 즉시 복제됨 | 물리 백업 + WAL 보관(PITR) 또는 정기 `pg_dump`를 별도로 |
| 기본 비동기 복제 | primary가 갑자기 죽으면 아직 안 보낸 commit은 사라짐 | 잃으면 안 되면 `synchronous_standby_names` (대신 쓰기 지연·복제본 장애 시 쓰기 멈춤) |
| 물리 복제는 같은 메이저 버전·같은 아키텍처만 | 17 → 18 복제 불가 | 업그레이드는 `pg_upgrade` 또는 논리 복제 |
| 버려진 슬롯 | primary 디스크가 가득 차 정지 | `max_slot_wal_keep_size` 설정, `active = f` 슬롯 감시 |
| standby에서 긴 쿼리 | WAL 재생과 충돌하면 쿼리 취소(`canceling statement due to conflict with recovery`) | `max_standby_streaming_delay` 조정 또는 `hot_standby_feedback = on`(대신 primary의 VACUUM이 늦어짐) |
| `pg_dump`는 한 시점 스냅샷 | 큰 DB는 몇 시간 걸리고 그동안 긴 트랜잭션처럼 동작 | 복제본에서 실행하거나 물리 백업 사용 |
| 자동 장애 조치 없음 | PostgreSQL 자체는 promote를 자동으로 하지 않음 | Patroni 같은 도구 + 옛 primary 격리(fencing) |
| PITR은 이 기본 트랙에서 실행하지 않음 | 보관소·archive 설정·재시작이 필요 | [심화 06 복구·복제·타임라인](../advanced/06-recovery-and-replication.md)의 별도 토폴로지 실험 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `pg_basebackup`이 `waiting for checkpoint`에서 멈춤 | `-c fast` 빠짐. 다음 정기 체크포인트(최대 `checkpoint_timeout`)까지 기다리는 중 |
| `no pg_hba.conf entry for replication connection` | primary `pg_hba.conf`에 `host replication ...` 줄, `pg_reload_conf()` |
| `replication slot "replica1" already exists` | 이전 실험의 슬롯. `pg_drop_replication_slot('replica1')` 후 재시도 |
| `replay_lag`가 계속 커짐 | standby의 디스크·CPU, 긴 쿼리와의 충돌 대기, 네트워크 |
| `requested WAL segment ... has already been removed` | 슬롯 없이 복제하다 primary가 WAL을 지움 → 복제본 재생성 |
| 복원한 DB에서 권한 오류 | `pg_dump`는 역할(role)을 포함하지 않음 → `pg_dumpall --roles-only` 먼저 복원 |

## 확인 문제

1. 복제본이 있으니 백업은 필요 없다는 의견에 어떻게 답하나요?
2. LAB 6-4에서 복제본을 다시 켜지 않고 컨테이너를 지웠다면 primary에서 무슨 일이 생기나요?
3. promote 후 옛 primary를 다시 켜서 애플리케이션 일부가 그쪽에 쓰면 어떤 문제가 생기나요?

<details><summary>답 보기</summary>

1. 복제본은 실수(DROP, 잘못된 UPDATE)와 랜섬웨어까지 그대로 복제합니다. 과거 시점으로 돌아갈 수 있는 백업(물리 백업 + WAL 보관, 또는 정기 논리 백업)이 따로 있어야 합니다.
2. 슬롯 replica1이 비활성 상태로 남아 restart_lsn 이후 WAL을 계속 보관합니다. 쓰기가 계속되면 `pg_wal`이 커져 디스크가 차고 primary가 멈출 수 있습니다. 슬롯을 지워야 합니다.
3. 두 서버가 각자 다른 쓰기를 받아 데이터가 갈라집니다(split-brain). 나중에 합칠 자동 방법이 없으므로, 옛 primary는 격리하고 새 primary 기준으로 다시 복제본을 만듭니다.

</details>

---

[← 05 VACUUM과 HOT](05-vacuum-hot.md) · [학습 순서](../learning-path.md) · [다음: 07 운영과 장애 대응 →](07-operations.md)
