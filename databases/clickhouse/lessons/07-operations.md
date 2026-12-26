# 07. 운영·장애 훈련 딥다이브 — system 테이블로 원인 좁히고 되돌리기

[← 06 JOIN·집계·근사](06-joins-and-aggregation.md) · [학습 순서](../learning-path.md) · [심화 트랙 →](../advanced/01-foundations-and-types.md)

[용어 사전](../glossary.md) · [공식 문서](https://clickhouse.com/docs/operations/system-tables)

평소보다 조회가 느려졌다면 어느 쿼리에서 시간이 늘었는지 먼저 찾습니다. ClickHouse의 **`system.*` 테이블**에는 쿼리 실행 이력과 파일 병합·수정 작업의 진행 상태가 남습니다. 평소 기록과 비교해 디스크까지 확인할 범위를 좁힙니다.

이 강의를 마치면:

- 1분 안에 서버 건강 상태를 보는 점검 쿼리 묶음을 갖습니다.
- 일부러 만든 장애 4가지(느린 쿼리, part 폭증, 멈춘 mutation, 지워지지 않는 TTL)를 system 테이블로 찾아내고 되돌립니다.
- `BACKUP`/`RESTORE`, `UNDROP`으로 지운 데이터를 되살립니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 기준선 | 평소 체온 | 정상일 때의 part 수·쿼리 시간·디스크 여유. 장애 때 비교 대상 |
| `system.query_log` | 쿼리 영수증 모음 | 쿼리별 실행 시간, 읽은 행 수와 바이트 수, 메모리 사용량, 오류를 확인하는 시스템 테이블 |
| `system.parts` | 창고 재고 목록 | 테이블별 part 이름·행 수·크기·level |
| `system.merges` | 지금 포장 중인 작업 | 진행 중인 background merge |
| `system.mutations` | 고치기 작업 대기표 | `ALTER UPDATE/DELETE` 진행 상황과 실패 이유 |
| `system.part_log` | 재고 변동 일지 | part가 생기고 합쳐지고 지워진 기록 |
| `system.metrics` / `events` | 지금 계기판 / 누적 주행 거리 | 현재 값(동시 쿼리 수) / 서버 시작 후 누적 횟수 |
| TTL | 유통기한 | 시간이 지난 행을 merge 때 지우거나 옮기는 규칙 |
| BACKUP / RESTORE | 금고에 사본 넣기 / 꺼내기 | 테이블·DB를 백업 장소에 복사하고 되살리는 SQL |
| UNDROP | 휴지통 복원 | Atomic DB에서 DROP한 테이블을 일정 시간(기본 8분) 안에 되살림 |

## 2. 구조

**그림 7-1. 논리 구조: 증상에서 system 테이블로**

```mermaid
flowchart LR
    subgraph 증상
        S1["쿼리가 느림"]
        S2["INSERT 거부·지연"]
        S3["UPDATE가 반영 안 됨"]
        S4["디스크가 안 줄어듦"]
    end
    subgraph system 테이블
        QL[("query_log<br/>processes")]
        PA[("parts<br/>part_log")]
        ME[("merges")]
        MU[("mutations")]
        DK[("disks<br/>asynchronous_metrics")]
    end
    S1 --> QL
    S2 --> PA --> ME
    S3 --> MU
    S4 --> PA
    S4 --> DK
    ME -.merge가 멈추면.-> S2
    MU -.실패 mutation은 merge도 막을 수 있음.-> ME
```

**그림 7-2. 물리 구조: 운영 중 자원과 기록 위치**

```mermaid
flowchart TB
    CL["클라이언트 INSERT·SELECT"] --> QP
    subgraph SRV["컨테이너 clickhouse (compose)"]
        QP["쿼리 스레드"]
        BG["백그라운드 풀<br/>merge · mutation"]
        SYS[("system 테이블<br/>메모리 테이블 + 로그 테이블")]
    end
    QP --> VOL[("볼륨 clickhouse-data<br/>/var/lib/clickhouse")]
    BG --> VOL
    QP -. "query_log 기록" .-> SYS
    BG -. "part_log · merges" .-> SYS
    SYS -. "로그 테이블도 part로 저장" .-> VOL
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CL ext
    class QP,BG proc
    class SYS,VOL store
```

| 확인 순서 | 볼 테이블 | 무엇을 |
| --- | --- | --- |
| 1. 지금 무엇이 돌고 있나 | `system.processes`, `system.metrics` | 오래 걸리는 쿼리, 동시 쿼리 수 |
| 2. 최근 무엇이 무거웠나 | `system.query_log` | 같은 모양 쿼리별 읽은 행 합계, 오류 |
| 3. 저장 상태 | `system.parts` | 테이블·파티션별 active part 수 |
| 4. 뒷정리 상태 | `system.merges`, `system.mutations` | 진행 중 merge, 안 끝난 mutation과 실패 이유 |
| 5. 자원 | `system.disks`, `system.asynchronous_metrics` | 디스크 여유, 파티션당 최대 part 수 |

## 3. 동작 흐름: part 폭증으로 INSERT가 거부되기까지

**그림 7-3. 동작 흐름: part 폭증으로 INSERT가 거부되기까지**

```mermaid
sequenceDiagram
    autonumber
    participant App as 앱
    participant S as ClickHouse
    participant P as part 목록
    participant M as merge 작업자
    App->>S: 작은 INSERT (1행)
    S->>P: 새 part 추가
    Note over M: merge가 멈췄거나<br/>INSERT보다 느림
    App->>S: INSERT 계속
    S->>P: part 수 증가
    alt part 수 ≥ parts_to_delay_insert
        S-->>App: 응답을 일부러 늦춤 (DelayedInserts +1)
    end
    alt part 수 ≥ parts_to_throw_insert
        S-->>App: Code 252 TOO_MANY_PARTS (RejectedInserts +1)
    end
    M->>P: merge 재개 → part 수 감소
    App->>S: INSERT 재시도 → 성공
```

- 기준은 **파티션 하나의 active part 수**입니다. 26.8 기본값은 `parts_to_delay_insert = 1000`, `parts_to_throw_insert = 3000`입니다. LAB에서는 빨리 보려고 테이블 설정으로 5와 8로 낮춥니다.
- 근본 원인은 거의 항상 "INSERT가 너무 잘게 자주 온다" 또는 "merge가 막혔다(디스크 부족, 실패 mutation, 수동 STOP)"입니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 실행 중 쿼리 | `SELECT query_id, elapsed, query FROM system.processes` |
| 쿼리 중단 | `KILL QUERY WHERE query_id = '...'` |
| 무거운 쿼리 모양 찾기 | `... FROM system.query_log GROUP BY normalized_query_hash ORDER BY sum(read_rows) DESC` |
| 테이블별 part 수 | `SELECT table, partition, count() FROM system.parts WHERE active GROUP BY ALL` |
| 테이블 하나만 merge 멈춤·재개 | `SYSTEM STOP MERGES db.t`, `SYSTEM START MERGES db.t` |
| 실패한 mutation 찾기·취소 | `SELECT latest_fail_reason FROM system.mutations WHERE NOT is_done`, `KILL MUTATION WHERE ...` |
| TTL 추가·바로 적용 | `ALTER TABLE t MODIFY TTL ts + INTERVAL 7 DAY` |
| 백업·복원 | `BACKUP TABLE t TO File('name')`, `RESTORE TABLE t AS t2 FROM File('name')` |
| 지운 테이블 되살리기 | `UNDROP TABLE db.t` |
| 쿼리에 꼬리표 달기 | URL `?log_comment=batch-a` → `system.query_log.log_comment` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　정상 질의와 장애 시점의 기록 → 복구 뒤의 결과와 지연

1. **Skydive에 요청** “이 실습에서 ‘정상 질의와 장애 시점의 기록’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. 1분 건강 점검 (기준선 적기)’입니다.
3. **결과 확인** **복구 뒤의 결과와 지연**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** TOO&#95;MANY&#95;PARTS가 났습니다. parts&#95;to&#95;throw&#95;insert를 크게 올리는 것만으로 충분할까요?

실행기 계획 · 출력 대조 10 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

기준 버전: ClickHouse 26.8.56.12. 서버는 [00](00-overview-first-query.md)에서 띄운 것을 씁니다.

```bash
# 저장소 루트에서
source databases/clickhouse/labs/env.sh
chq "CREATE DATABASE IF NOT EXISTS l07"
```

### LAB 7-1. 1분 건강 점검 (기준선 적기)

평소에 한 번 실행해 숫자를 적어 둡니다. 장애가 나면 같은 쿼리를 다시 돌려 비교합니다.

```bash
chq "SELECT version(), uptime() AS uptime_sec"
chq "SELECT database, table, count() AS parts, max(level) AS max_level
     FROM system.parts WHERE active AND database = 'lab'
     GROUP BY database, table ORDER BY parts DESC"
chq "SELECT count() AS running_merges FROM system.merges"
chq "SELECT count() AS unfinished_mutations FROM system.mutations WHERE NOT is_done"
chj "SELECT metric, round(value) AS value FROM system.asynchronous_metrics
     WHERE metric IN ('MaxPartCountForPartition', 'NumberOfTables')" | jq -c .
chq "SELECT name, formatReadableSize(free_space) AS free, formatReadableSize(total_space) AS total FROM system.disks"
```

예상 출력:

<!-- lab: expect -->
```text
26.8.56.12
lab	events	6	0
1
0
{"metric":"NumberOfTables","value":197}
...
```

- `MaxPartCountForPartition`은 서버 전체에서 **가장 part가 많은 파티션의 part 수**입니다. 평소 수십 이하가 정상이고, 수백으로 오르면 LAB 7-3 상황을 의심합니다.
- `NumberOfTables`에는 system 테이블도 포함됩니다. 다른 강의 테이블이 남아 있으면 두 값 모두 커집니다. 업타임·디스크 크기는 환경마다 다릅니다. 실행 시점에 다른 강의 테이블이 있으면 merge·part 숫자가 조금 다를 수 있습니다.

### LAB 7-2. 장애 A: 느린 쿼리 모양 찾기

같은 모양에 값만 다른 쿼리를 여러 번 보냅니다. `log_comment`로 실행마다 다른 꼬리표를 달아 이번 쿼리만 골라 봅니다.

```bash
TAG=l07-$(newid)
for u in 11 22 33; do
  chq "SELECT count() FROM lab.events WHERE user_id = $u" use_query_condition_cache=0 log_comment=$TAG >/dev/null
done
for d in 01 02 03; do
  chq "SELECT count() FROM lab.events WHERE event_type = 'purchase' AND event_date = '2026-$d-15'" use_query_condition_cache=0 log_comment=$TAG >/dev/null
done

chq "SYSTEM FLUSH LOGS"
chq "SELECT count() AS runs, sum(read_rows) AS rows_read, round(avg(query_duration_ms), 1) AS avg_ms,
            any(substring(query, 1, 60)) AS sample
     FROM system.query_log
     WHERE type = 'QueryFinish' AND log_comment = '$TAG' AND event_time > now() - INTERVAL 10 MINUTE
     GROUP BY normalized_query_hash ORDER BY rows_read DESC
     FORMAT PrettyCompactMonoBlock"
```

예상 출력:

<!-- lab: expect -->
```text
   ┌─runs─┬─rows_read─┬─avg_ms─┬─sample───────────────────────────────────────────────────────┐
1. │    3 │   1500000 │    4.3 │ SELECT count() FROM lab.events WHERE user_id = 11            │
2. │    3 │     24576 │    2.3 │ SELECT count() FROM lab.events WHERE event_type = 'purchase' │
   └──────┴───────────┴────────┴──────────────────────────────────────────────────────────────┘
```

- `normalized_query_hash`는 숫자·문자열 값을 지운 **쿼리 모양**의 해시라서 `user_id = 11`, `22`, `33`이 한 줄로 묶입니다.
- `user_id` 조건은 한 번에 50만 행(전체)을 읽습니다. 정렬 키 앞 열 조건은 8,192행(granule 1개)만 읽습니다. 시간(ms)은 작아도 데이터가 커지면 읽은 행 수에 비례해 느려지므로 **`rows_read` 순으로** 봅니다.
- 고치는 방법: 자주 쓰는 조건 열을 정렬 키 앞쪽에 둔 테이블·projection을 만들거나([05](05-engines-and-mv.md)), skip index를 답니다([02](02-mergetree-parts-index.md)).

### LAB 7-3. 장애 B: part 폭증으로 INSERT 거부

```bash
chq "CREATE TABLE l07.small (id UInt32, v String) ENGINE = MergeTree ORDER BY id
     SETTINGS parts_to_delay_insert = 5, parts_to_throw_insert = 8"
chq "SYSTEM STOP MERGES l07.small"          # merge가 막힌 상황 흉내 (이 테이블만)

for i in $(seq 1 9); do
  echo -n "insert $i: "; chq "INSERT INTO l07.small VALUES ($i, 'x')" async_insert=0; echo
done
chq "SELECT count() FROM system.parts WHERE database = 'l07' AND table = 'small' AND active"
```

예상 출력:

<!-- lab: expect -->
```text
insert 1:
insert 2:
insert 3:
insert 4:
insert 5:
insert 6:
insert 7:
insert 8:
insert 9: Code: 252. DB::Exception: Too many parts (8 with average size of 703.00 B) in table 'l07.small (961457ff-9cf1-4faf-a460-d77f1dc56ec9)'. Merges are processing significantly slower than inserts. (TOO_MANY_PARTS) (version 26.8.56.12 (official build))

8
```

- 6~8번째 INSERT는 part가 5개 이상이라 **응답이 늦게** 왔고(`DelayedInserts`), 9번째는 8개에 걸려 **거부**됐습니다.
- `async_insert=0`은 INSERT마다 바로 part를 만들게 해서 장애를 확실히 재현하려고 붙였습니다. 26.8 기본값은 `async_insert=1`이며, 동시에 들어온 작은 INSERT를 묶어 이 장애를 줄여 줍니다([04](04-insert-merge-mutation.md)).

되돌리기:

```bash
chq "SYSTEM START MERGES l07.small"
chq "OPTIMIZE TABLE l07.small FINAL"
chq "SELECT count() AS parts, sum(rows) FROM system.parts WHERE database = 'l07' AND table = 'small' AND active"
chq "INSERT INTO l07.small VALUES (100, 'y')" async_insert=0
chq "SELECT count() FROM l07.small"
```

예상 출력:

<!-- lab: expect -->
```text
1	8
9
```

merge가 재개되자 part 8개가 1개로 합쳐졌고 INSERT가 다시 성공합니다. 거부된 9번째 행은 들어가지 않았으므로 **앱이 재시도해야 합니다**(합계 8행 + 새 1행 = 9행).

### LAB 7-4. 장애 C: 반쯤 적용된 채 멈춘 mutation

```bash
chq "CREATE TABLE l07.m (id UInt32, s String, n UInt32) ENGINE = MergeTree ORDER BY id"
chq "INSERT INTO l07.m SELECT number, toString(number), 0 FROM numbers(1000)" async_insert=0
chq "INSERT INTO l07.m VALUES (5000, 'abc', 0)" async_insert=0     # 숫자가 아닌 값이 든 part

chq "ALTER TABLE l07.m UPDATE n = toUInt32(s) WHERE 1"; echo "응답 코드: $?"
sleep 3
chj "SELECT mutation_id, is_done, parts_to_do, latest_fail_reason FROM system.mutations
     WHERE database = 'l07' AND table = 'm' AND NOT is_done" | jq -c '.latest_fail_reason |= .[0:80]'
chq "SELECT count(), sum(n) FROM l07.m"
```

예상 출력:

<!-- lab: expect -->
```text
응답 코드: 0
{"mutation_id":"mutation_3.txt","is_done":0,"parts_to_do":1,"latest_fail_reason":"Code: 6. DB::Exception: Cannot parse string 'abc' as UInt32: syntax error at beg"}
1001	499500
```

- `ALTER`는 **성공 응답**을 돌려줬지만 실제 작업은 뒤에서 part별로 진행됩니다([04](04-insert-merge-mutation.md)).
- 1,000행 part는 바뀌었고(`sum(n) = 499500`), `'abc'` part 하나에서 실패해 **반쯤 적용된 상태**로 계속 재시도 중입니다(`parts_to_do = 1`).
- 실패한 mutation이 남아 있으면 그 part의 merge도 밀릴 수 있습니다.

되돌리기: 실패한 mutation을 취소하고, 실패하지 않는 식으로 다시 실행합니다.

```bash
chq "KILL MUTATION WHERE database = 'l07' AND table = 'm' AND mutation_id = 'mutation_3.txt'"
chq "ALTER TABLE l07.m UPDATE n = toUInt32OrZero(s) WHERE 1" mutations_sync=1
chq "SELECT count(), sum(n), countIf(n = 0) FROM l07.m"
chq "SELECT count() FROM system.mutations WHERE database = 'l07' AND table = 'm' AND NOT is_done"
```

예상 출력:

<!-- lab: expect -->
```text
waiting	l07	m	mutation_3.txt	(UPDATE n = toUInt32(s) WHERE 1)
1001	499500	2
0
```

`KILL MUTATION`은 **이미 바뀐 part를 되돌리지 않습니다.** 남은 part만 멈춥니다. 그래서 새 mutation은 전체에 다시 적용해도 결과가 같은 식(멱등)으로 씁니다. `n = 0`인 2행은 원래 0이었던 `id = 0`과 `'abc'` 행입니다. `mutations_sync=1`은 끝날 때까지 기다렸다 응답하게 합니다.

### LAB 7-5. 장애 D: TTL이 지났는데 행이 남아 있다

```bash
chq "CREATE TABLE l07.ttl (ts DateTime, v UInt32) ENGINE = MergeTree ORDER BY ts
     TTL ts + INTERVAL 30 DAY"
chq "SYSTEM STOP TTL MERGES l07.ttl"       # TTL 정리가 밀린 상황 흉내
chq "INSERT INTO l07.ttl SELECT now() - INTERVAL number DAY, number FROM numbers(60)" async_insert=0
sleep 2
chq "SELECT count() FROM l07.ttl"
chq "SELECT name, rows FROM system.parts WHERE database = 'l07' AND table = 'ttl' AND active"
```

예상 출력:

<!-- lab: expect -->
```text
60
all_1_1_0	60
```

30일이 넘은 30행이 아직 보입니다. **TTL은 SELECT 때 걸러 주는 기능이 아니라 merge 때 지우는 기능**이기 때문입니다.

```bash
chq "SYSTEM START TTL MERGES l07.ttl"
sleep 3
chq "SELECT count() FROM l07.ttl"
chq "SYSTEM FLUSH LOGS"
chq "SELECT event_type, merge_reason, part_name, rows FROM system.part_log
     WHERE table_uuid = (SELECT uuid FROM system.tables WHERE database = 'l07' AND name = 'ttl')
     ORDER BY event_time_microseconds"
```

예상 출력:

<!-- lab: expect -->
```text
30
NewPart	NotAMerge	all_1_1_0	60
MergePartsStart	TTLDeleteMerge	all_1_1_1	0
MergeParts	TTLDeleteMerge	all_1_1_1	30
```

- `table_uuid`로 거르는 이유: LAB을 다시 하면 같은 이름의 옛 테이블 기록도 `part_log`에 남아 있기 때문입니다.
- `TTLDeleteMerge`라는 이유로 part를 다시 쓰면서 30행을 버렸습니다. 이름 끝 level이 0 → 1로 올랐습니다.
- 막히지 않은 평소 상태에서는 INSERT 직후 거의 바로 TTL merge가 돕니다. 하지만 큰 테이블에서는 `merge_with_ttl_timeout`(기본 14400초 = 4시간) 간격으로 돌기 때문에 **정확히 만료 시각에 사라지지 않습니다.** 쿼리 결과에서 꼭 빠져야 하면 `WHERE ts > now() - INTERVAL 30 DAY`를 함께 씁니다.
- 이미 있는 테이블에 TTL을 붙이면(`ALTER TABLE ... MODIFY TTL`) 기본으로 기존 part 전체를 다시 계산하는 mutation이 돕니다(`materialize_ttl_after_modify = 1`).

### LAB 7-6. 백업·복원과 UNDROP

```bash
chq "CREATE TABLE l07.orders (id UInt32, amount UInt32) ENGINE = MergeTree ORDER BY id"
chq "INSERT INTO l07.orders SELECT number, number % 100 FROM numbers(100000)"
chq "SELECT count(), sum(amount) FROM l07.orders"

B=l07_orders_$(date +%s)
chq "BACKUP TABLE l07.orders TO File('$B')" | cut -f2

chq "TRUNCATE TABLE l07.orders"                 # 실수로 비움
chq "SELECT count() FROM l07.orders"

chq "RESTORE TABLE l07.orders AS l07.orders_restored FROM File('$B')" | cut -f2
chq "SELECT count(), sum(amount) FROM l07.orders_restored"
```

예상 출력:

<!-- lab: expect -->
```text
100000	4950000
BACKUP_CREATED
0
RESTORED
100000	4950000
```

- `File('이름')`은 서버의 `/var/lib/clickhouse/backups/이름` 디렉터리에 씁니다(이미지 기본 설정의 허용 경로). 같은 이름으로 다시 백업하면 `Code: 598 BACKUP_ALREADY_EXISTS`가 나므로 이름에 시각을 붙였습니다.
- `AS 새이름`으로 복원하면 원본을 건드리지 않고 비교한 뒤 옮길 수 있습니다.

```bash
chq "DROP TABLE l07.orders_restored"
chq "UNDROP TABLE l07.orders_restored"
chq "SELECT count() FROM l07.orders_restored"
chj "SELECT status, formatReadableSize(total_size) AS size, num_files FROM system.backups
     WHERE name LIKE '%$B%' ORDER BY start_time" | jq -c .
```

예상 출력:

<!-- lab: expect -->
```text
100000
{"status":"BACKUP_CREATED","size":"404.33 KiB","num_files":12}
{"status":"RESTORED","size":"404.33 KiB","num_files":12}
```

Atomic DB(기본)에서 `DROP TABLE`은 데이터를 바로 지우지 않고 `database_atomic_delay_before_drop_table_sec`(기본 480초) 동안 남겨 둡니다. 그 안에는 `UNDROP`으로 되살릴 수 있습니다. `DROP ... SYNC`는 즉시 지우므로 되살릴 수 없습니다.

### 정리

```bash
chq "DROP DATABASE IF EXISTS l07 SYNC"
docker compose -f databases/clickhouse/compose.yaml exec -T clickhouse sh -c 'rm -rf /var/lib/clickhouse/backups/l07_orders_*'
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| part 수 한도는 파티션 단위 | 파티션 키가 너무 잘면(시간 단위 등) 파티션마다 part가 쌓여 한도에 빨리 닿음 | 파티션은 보통 월·일 단위, INSERT는 크게 묶기 |
| `ALTER UPDATE/DELETE` 응답 = 접수 | 실패해도 응답은 성공, 일부 part만 바뀐 상태로 남을 수 있음 | `system.mutations.latest_fail_reason` 확인, 멱등 식으로 작성 |
| `KILL MUTATION`은 되돌리기가 아님 | 이미 바뀐 part는 그대로 | 큰 변경 전에 백업, 새 테이블에 쓰고 교체하는 방법 고려 |
| 정렬 키 열은 UPDATE 불가 | `Code: 420 CANNOT_UPDATE_COLUMN` | 정렬 키를 바꾸려면 새 테이블로 INSERT SELECT |
| TTL 삭제 시점이 정확하지 않음 | 만료 후에도 몇 시간 보일 수 있음 | 꼭 빠져야 하는 쿼리는 WHERE에 기간 조건 |
| `File()` 백업은 같은 서버 디스크 | 서버·디스크를 잃으면 백업도 같이 잃음 | 운영에서는 S3 등 다른 장소(`S3(...)`, `Disk('backups', ...)` 설정) |
| `Disk('backups', ...)`는 설정 필요 | 이미지 기본값으로는 `Code: 318 ... backups.allowed_disk` | 서버 설정에 백업 디스크를 추가 |
| UNDROP은 시간 제한 | 기본 480초가 지나면 데이터가 실제로 삭제됨 | 중요한 테이블은 백업을 따로 |
| query_log도 테이블 | 쌓이면 디스크를 씀, 기본 TTL은 서버 설정에 따름 | 운영에서는 `query_log`에 TTL 설정 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 | 흔한 원인 → 조치 |
| --- | --- | --- |
| 갑자기 느려짐 | `system.processes`(지금), `query_log`를 `normalized_query_hash`별 `sum(read_rows)` | 정렬 키를 못 쓰는 새 쿼리 → 정렬 키·projection·skip index |
| `Code: 252 TOO_MANY_PARTS` | `system.parts` 파티션별 count, `system.merges`, `system.mutations` | 잘게 자주 INSERT → 묶기·async insert / merge 막힘 → 원인 제거 후 `START MERGES` |
| INSERT가 가끔 수 초씩 걸림 | `system.events`의 `DelayedInserts` | part 수가 `parts_to_delay_insert` 근처 |
| UPDATE했는데 일부만 바뀜 | `system.mutations WHERE NOT is_done`의 `latest_fail_reason` | 일부 part에서 식 실패 → `KILL MUTATION` 후 안전한 식으로 재실행 |
| 오래된 데이터가 안 지워짐 | 테이블 TTL 정의, `part_log`의 `TTLDeleteMerge` | TTL merge 대기·중지 → 기다리거나 `OPTIMIZE ... FINAL` |
| `Code: 241 MEMORY_LIMIT_EXCEEDED` | `query_log.memory_usage` | 큰 GROUP BY·JOIN → [03](03-query-execution.md)·[06](06-joins-and-aggregation.md) |
| 디스크가 꽉 참 | `system.disks`, `system.parts` 크기 순, `detached_parts` | 비활성 part 정리 대기, 큰 테이블 TTL, 백업 디렉터리 |

## 8. 더 보기

- [system 테이블 목록](https://clickhouse.com/docs/operations/system-tables)
- [system.mutations](https://clickhouse.com/docs/operations/system-tables/mutations)
- [TTL](https://clickhouse.com/docs/guides/developer/ttl)
- [백업과 복원](https://clickhouse.com/docs/operations/backup)
- [UNDROP TABLE](https://clickhouse.com/docs/sql-reference/statements/undrop)
- 여러 노드 복제·장애 조치 설계: [심화 07 분산·복구](../advanced/07-distributed-and-recovery.md), 진단 쿼리 모음: [sql/03_internals.sql](../sql/03_internals.sql)

## 확인 문제

1. `TOO_MANY_PARTS`가 났습니다. `parts_to_throw_insert`를 크게 올리는 것만으로 충분할까요?
2. `ALTER TABLE ... UPDATE`가 성공 응답을 줬는데 결과가 일부만 바뀌었습니다. 어디를 보고, 어떻게 되돌릴까요?
3. TTL 30일을 걸었는데 31일 된 행이 조회됩니다. 버그일까요?

<details><summary>답 보기</summary>

1. 아닙니다. 한도를 올리면 거부만 늦출 뿐 part는 계속 쌓이고, 쿼리는 part가 많을수록 느려집니다. INSERT를 크게 묶거나(async insert 포함) merge를 막는 원인(디스크, 실패 mutation, STOP MERGES)을 없애야 합니다.
2. `system.mutations`에서 `is_done = 0`인 행의 `latest_fail_reason`과 `parts_to_do`를 봅니다. `KILL MUTATION`으로 멈추고, 이미 바뀐 part에 다시 적용돼도 결과가 같은 식으로 새 mutation을 실행합니다. KILL은 바뀐 part를 되돌리지 않습니다.
3. 아닙니다. TTL은 merge 때 지우므로 만료 후 한동안 보일 수 있습니다. 꼭 빠져야 하는 쿼리는 WHERE에 기간 조건을 넣습니다.

</details>

---

[← 06 JOIN·집계·근사](06-joins-and-aggregation.md) · [학습 순서](../learning-path.md) · [심화 트랙 →](../advanced/01-foundations-and-types.md)

다음 강의는 [접수 서버는 균등한데 왜 한 샤드만 바쁠까?](08-cluster-operations.md)입니다.
