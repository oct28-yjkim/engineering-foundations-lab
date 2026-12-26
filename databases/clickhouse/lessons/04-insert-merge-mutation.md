# 04. INSERT·merge·mutation 딥다이브 — 쓰기는 새 part, 고치기는 다시 쓰기

[← 03 쿼리 실행](03-query-execution.md) · [학습 순서](../learning-path.md) · [다음: 05 Replacing·Aggregating·MV →](05-engines-and-mv.md)

[용어 사전](../glossary.md) · [공식 문서](https://clickhouse.com/docs/guides/inserting-data)

한 행을 고치는데 왜 훨씬 많은 데이터를 다시 쓸까요? MergeTree는 정렬된 파일 묶음인 **파트**에 행을 저장합니다. `ALTER UPDATE/DELETE`로 해당 파트를 다시 쓰는 방식과 변경을 따로 기록하는 경량 방식을 비교합니다.

이 강의를 마치면:

- INSERT 횟수와 part 수의 관계를 `system.parts`로 확인하고, 작은 INSERT를 자주 하면 왜 위험한지 설명합니다.
- merge 전후 part 이름(`all_1_6_1`)의 숫자가 무엇을 뜻하는지 읽습니다.
- `async_insert`로 작은 INSERT 10번을 part 1개로 묶어 봅니다.
- mutation이 응답 뒤에 진행됨을 `system.mutations`로 확인하고, 경량 DELETE/UPDATE와의 차이를 실측합니다.
- 같은 INSERT를 재시도했을 때 중복을 막는 조건을 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Part | 정리된 서류 묶음 한 권 | 정렬 키 순서로 저장된 데이터 폴더. INSERT 블록 하나가 part 하나가 됨 |
| Block | 한 번에 넘기는 서류 뭉치 | INSERT로 들어온 행 묶음. 기본 약 100만 행(`max_insert_block_size`)마다 나뉨 |
| Merge | 얇은 묶음 여러 권을 두꺼운 한 권으로 다시 제본 | 같은 파티션의 여러 파트를 새 파트로 합친 뒤 이전 파트를 조회 대상에서 제외하는 작업 |
| Part 이름 `all_1_6_1` | 권 번호표 | `파티션_시작블록_끝블록_merge단계`. 뒤에 `_12`가 붙으면 적용된 mutation 번호 |
| `OPTIMIZE ... FINAL` | 지금 당장 전부 한 권으로 제본 | merge를 강제로 실행. 큰 테이블에선 비쌈 |
| Async insert | 택배를 모아 한 번에 발송 | 서버가 작은 INSERT를 메모리 버퍼에 모았다가 한 part로 씀 |
| Mutation | 책 전체를 다시 인쇄 | `ALTER TABLE ... UPDATE/DELETE`. 해당 part를 새로 써서 교체. 응답 뒤 백그라운드 진행 |
| 경량 DELETE | 해당 줄에 "삭제" 도장 | `DELETE FROM`. 숨김 열 `_row_exists`를 0으로 표시, 실제 제거는 merge 때 |
| 경량 UPDATE | 수정 메모를 따로 끼워 두기 | `UPDATE ... SET`. 바뀐 행만 담은 patch part를 만들고 읽을 때 덧씌움 |
| Insert 중복 제거 | 같은 송장 번호 택배는 한 번만 받기 | 같은 블록(또는 같은 token)이 다시 오면 무시. 비복제 테이블은 기본 꺼짐 |

## 2. 구조

**그림 4-1. 논리 구조: INSERT 블록·part·merge·mutation의 관계**

```mermaid
flowchart LR
    I1["INSERT (블록)"] --> P1["part all_1_1_0"]
    I2["INSERT"] --> P2["part all_2_2_0"]
    I3["INSERT"] --> P3["part all_3_3_0"]
    AI["작은 INSERT 여러 개<br/>async_insert=1"] --> BUF["서버 버퍼<br/>200ms 또는 10MiB"] --> P4["part all_4_4_0"]
    P1 & P2 & P3 & P4 --> MG["Background merge"]
    MG --> PM["part all_1_4_1<br/>(옛 part는 비활성 → 약 8분 뒤 삭제)"]
    PM --> MU["Mutation<br/>ALTER UPDATE/DELETE"] --> PN["part all_1_4_1_5<br/>(다시 쓴 part)"]
    PM --> LW["경량 DELETE/UPDATE"] --> MK["_row_exists 표시 / patch part"]
```

**그림 4-2. 물리 구조: merge 중 디스크의 part 디렉터리**

```mermaid
flowchart TB
    subgraph DIR["/var/lib/clickhouse/store/… 테이블 디렉터리"]
        A1["all_1_1_0/"]
        A2["all_2_2_0/"]
        A3["all_3_3_0/"]
        TMP["tmp_merge_all_1_3_1/<br/>merge 중 임시"]
        N["all_1_3_1/<br/>merge 결과"]
    end
    BG["백그라운드 merge 스레드 풀"] -- "읽기" --> A1
    BG -- "읽기" --> A2
    BG -- "읽기" --> A3
    BG -- "쓰기" --> TMP
    TMP -- "이름을 바꿔 활성화" --> N
    A1 -. "비활성 → old_parts_lifetime 약 8분 뒤 삭제" .-> GONE["삭제"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class BG proc
    class A1,A2,A3,TMP,N store
```

| 구성 | 하는 일 | 확인 방법 |
| --- | --- | --- |
| INSERT 경로 | 블록을 정렬·압축해 새 part로 기록, 끝나면 응답 | `system.parts`(`active`, `rows`, `level`) |
| Merge 스케줄러 | 크기가 비슷한 part를 골라 합침, 파티션 경계는 넘지 않음 | `system.merges`(진행 중), `system.part_log`(`MergeParts`) |
| Async insert 버퍼 | 같은 테이블·같은 설정의 작은 INSERT를 모아 한 번에 기록 | `system.asynchronous_inserts`, `system.asynchronous_insert_log` |
| Mutation 큐 | ALTER UPDATE/DELETE를 part마다 차례로 적용 | `system.mutations`(`is_done`, `parts_to_do`, `latest_fail_reason`) |
| 중복 제거 창 | 최근 블록 해시(또는 token)를 기억해 같은 INSERT 무시 | 테이블 설정 `non_replicated_deduplication_window` |

## 3. 동작 흐름: INSERT부터 merge, mutation까지

**그림 4-3a. 동작 흐름: INSERT와 새 part 생성**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant S as 서버
    participant D as 디스크(part)
    C->>S: INSERT (행 1,000개)
    S->>S: 정렬 키로 정렬, 열별 압축
    S->>D: 새 part all_1_1_0 기록
    S-->>C: 200 OK (이 시점에 조회 가능)
    C->>S: INSERT ×5 (각 1행)
    S->>D: part 5개 추가 (all_2_2_0 … all_6_6_0)
```

INSERT가 성공한 직후에는 작은 part가 여러 개 남아 있을 수 있습니다.

**그림 4-3b. 동작 흐름: 작은 part를 하나로 병합**

```mermaid
sequenceDiagram
    autonumber
    participant D as 디스크(part)
    participant M as Merge 스레드
    M->>D: 작은 part 6개 선택 → 합쳐서 all_1_6_1
    M->>D: 옛 part 6개 비활성 (8분 뒤 삭제)
```

이미 쓴 행을 바꾸는 작업도 백그라운드에서 진행됩니다.

**그림 4-3c. 동작 흐름: 변경 요청 접수와 실제 반영**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant S as 서버
    participant D as 디스크(part)
    participant Q as Mutation 큐
    C->>S: ALTER TABLE UPDATE ...
    S->>Q: mutation_10 등록
    S-->>C: 200 OK (아직 적용 전)
    Q->>D: part마다 다시 쓰기 → all_1_9_2_10
    Q->>Q: is_done = 1
```

- 4단계: **INSERT가 응답하면 그 데이터는 바로 조회됩니다.** merge를 기다리지 않습니다.
- 7단계: merge는 언제 할지 서버가 정합니다. 결과(행 값)는 바뀌지 않고 part 수만 줄어듭니다. 단, Replacing·Aggregating 같은 엔진은 merge 때 행을 합칩니다(05 강의).
- 11단계: `ALTER ... UPDATE`는 **등록만 하고 바로 응답합니다.** 실제 적용은 12단계에서 일어나므로 직후에 조회하면 옛 값이 보일 수 있습니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| part 목록 | `SELECT name, rows, level FROM system.parts WHERE table = 't' AND active` |
| merge 잠시 멈춤 / 재개 (테이블 단위) | `SYSTEM STOP MERGES db.t`, `SYSTEM START MERGES db.t` |
| merge 강제 | `OPTIMIZE TABLE db.t FINAL` |
| merge 기록 | `SELECT * FROM system.part_log WHERE event_type = 'MergeParts'` |
| 작은 INSERT 묶기 | `INSERT ... SETTINGS async_insert = 1, wait_for_async_insert = 1` |
| 무거운 수정·삭제(mutation) | `ALTER TABLE t UPDATE c = v WHERE ...`, `ALTER TABLE t DELETE WHERE ...` |
| mutation 끝날 때까지 기다리기 | `SETTINGS mutations_sync = 1` |
| mutation 상태 | `SELECT * FROM system.mutations WHERE table = 't'` |
| mutation 취소 | `KILL MUTATION WHERE mutation_id = '...'` |
| 경량 삭제 | `DELETE FROM t WHERE ...` |
| 경량 수정 | `UPDATE t SET c = v WHERE ...` (테이블에 `enable_block_number_column = 1` 필요) |
| INSERT 재시도 중복 막기 | 테이블 `non_replicated_deduplication_window = 100` + `insert_deduplication_token` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　삽입 배치 크기 → 새 파트 수와 병합 대기

1. **Skydive에 요청** “이 실습에서 ‘삽입 배치 크기’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 4-1. INSERT 한 번 = part 하나’입니다.
3. **결과 확인** **새 파트 수와 병합 대기**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 센서 1,000개가 1초마다 1행씩 각자 INSERT합니다. 한 시간 뒤 어떤 문제가 생길 수 있고, 어떻게 고칠까요?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

기준 버전: ClickHouse 26.8.56.12.

```bash
# 저장소 루트에서
source databases/clickhouse/labs/env.sh
chq "CREATE DATABASE IF NOT EXISTS l04"
```

### LAB 4-1. INSERT 한 번 = part 하나

merge가 바로 일어나면 관찰이 어려우므로 **이 테이블만** merge를 멈춥니다.

```bash
chq "CREATE TABLE l04.t (id UInt64, name String, amount UInt32) ENGINE = MergeTree ORDER BY id"
chq "SYSTEM STOP MERGES l04.t"

chq "INSERT INTO l04.t SELECT number, concat('u', toString(number)), number % 100 FROM numbers(1000)"
for i in 1 2 3 4 5; do chq "INSERT INTO l04.t VALUES ($((1000 + i)), 'small$i', $i)"; done
chq "SELECT name, rows, level FROM system.parts
     WHERE database = 'l04' AND table = 't' AND active ORDER BY modification_time, name"

# 300만 행을 INSERT 한 번으로
chq "INSERT INTO l04.t SELECT number + 2000, 'big', 1 FROM numbers(3000000)"
chq "SELECT name, rows FROM system.parts
     WHERE database = 'l04' AND table = 't' AND active AND rows > 100000 ORDER BY name"
```

예상 출력:

<!-- lab: expect -->
```text
all_1_1_0	1000	0
all_2_2_0	1	0
all_3_3_0	1	0
all_4_4_0	1	0
all_5_5_0	1	0
all_6_6_0	1	0
all_7_7_0
all_8_8_0
all_9_9_0
```

- 1행짜리 INSERT도 **part를 하나씩** 만듭니다. 초당 수백 번 1행씩 넣으면 part가 계속 쌓입니다.
- 반대로 300만 행 INSERT 한 번은 약 100만 행 단위 블록으로 나뉘어 **part 3개**(`all_7_7_0`~`all_9_9_0`)가 됩니다. 세 part의 행 수(예: 776094, 1111953, 1111953)는 실행마다 배분이 달라서 위 출력에서 생략했습니다.
- 이름 `all_7_7_0`: 파티션 없음(`all`), 블록 번호 7부터 7까지, merge 단계 0(갓 쓴 part).

### LAB 4-2. merge로 part가 합쳐지는 과정

```bash
chq "SYSTEM START MERGES l04.t"; sleep 5
chq "SELECT name, rows, level FROM system.parts
     WHERE database = 'l04' AND table = 't' AND active ORDER BY name"

chq "OPTIMIZE TABLE l04.t FINAL"
chq "SELECT name, rows, level FROM system.parts WHERE database = 'l04' AND table = 't' AND active"
chq "SELECT countIf(active) AS active_parts, countIf(NOT active) AS old_parts
     FROM system.parts WHERE database = 'l04' AND table = 't'"

chq "SYSTEM FLUSH LOGS"
chq "SELECT event_type, part_name, rows, length(merged_from) AS from_parts
     FROM system.part_log
     WHERE table_uuid = (SELECT uuid FROM system.tables WHERE database = 'l04' AND name = 't')
       AND event_type = 'MergeParts'
     ORDER BY event_time_microseconds"
```

예상 출력:

<!-- lab: expect -->
```text
all_1_6_1	1005	1
all_7_7_0
all_8_8_0
all_9_9_0
all_1_9_2	3001005	2
1	10
MergeParts	all_1_6_1	1005	6
MergeParts	all_1_9_2	3001005	4
```

- merge를 켜자 5초 안에 **작은 part 6개가 `all_1_6_1` 하나로** 합쳐졌습니다(블록 1~6, 단계 1). 큰 part 3개는 그대로 둡니다. 서버는 크기가 비슷한 작은 part부터 합칩니다.
- `OPTIMIZE FINAL`은 남은 4개를 강제로 합쳐 `all_1_9_2`(단계 2)를 만듭니다.
- 합쳐진 옛 part 10개는 `active = 0`으로 남아 있다가 `old_parts_lifetime`(기본 480초) 뒤 디스크에서 지워집니다. 그동안은 디스크를 두 배로 쓸 수 있습니다.

### LAB 4-3. async insert로 작은 INSERT 묶기

```bash
chq "CREATE TABLE l04.a (id UInt64, v String) ENGINE = MergeTree ORDER BY id"
chq "SYSTEM STOP MERGES l04.a"

# 일반 INSERT 10번 (async 끔)
for i in $(seq 1 10); do chq "INSERT INTO l04.a VALUES ($i, 'sync')" async_insert=0; done
# async INSERT 10번 (동시에)
for i in $(seq 11 20); do
  chq "INSERT INTO l04.a VALUES ($i, 'async')" async_insert=1 wait_for_async_insert=1 &
done; wait

chq "SELECT v, count() AS rows, uniqExact(_part) AS parts FROM l04.a GROUP BY v ORDER BY v DESC"
```

예상 출력:

<!-- lab: expect -->
```text
sync	10	10
async	10	1
```

- 일반 INSERT 10번은 part 10개, async INSERT 10번은 **part 1개**에 모였습니다(`_part`는 행이 들어 있는 part 이름을 돌려주는 숨김 열).
- 26.8은 `async_insert`의 **기본값이 1**입니다(`SELECT getSetting('async_insert')`로 확인). 그래도 한 번에 하나씩 응답을 기다리며 보내면 묶을 상대가 없어 INSERT마다 part가 생깁니다. 묶이는 것은 **비슷한 시점에 동시에 들어온** INSERT입니다. 위에서 일반 쪽은 비교를 위해 `async_insert=0`으로 껐습니다.
- 서버는 버퍼를 **최대 200 ms**(`async_insert_busy_timeout_max_ms`) 또는 **10 MiB**(`async_insert_max_data_size`)가 차면 씁니다.
- `wait_for_async_insert = 1`(기본)이면 버퍼가 디스크에 써진 뒤 응답합니다. 0으로 하면 버퍼에 넣자마자 응답하므로 빠르지만, 서버가 그 사이 죽으면 데이터가 사라집니다.

### LAB 4-4. mutation은 응답 뒤에 진행된다

```bash
chq "SELECT sum(amount) FROM l04.t WHERE name = 'big'"
chq "ALTER TABLE l04.t UPDATE amount = 7 WHERE name = 'big'"
chq "SELECT mutation_id, is_done, parts_to_do FROM system.mutations WHERE database = 'l04' AND table = 't'"
chq "SELECT sum(amount) FROM l04.t WHERE name = 'big'"     # 바로 다시 조회
sleep 3
chq "SELECT mutation_id, is_done, parts_to_do FROM system.mutations WHERE database = 'l04' AND table = 't'"
chq "SELECT sum(amount) FROM l04.t WHERE name = 'big'"
chq "SELECT name, rows FROM system.parts WHERE database = 'l04' AND table = 't' AND active"

# 끝날 때까지 기다리는 mutation
chq "ALTER TABLE l04.t DELETE WHERE id < 500" mutations_sync=1
chq "SELECT count() FROM l04.t"
chq "SELECT name, rows FROM system.parts WHERE database = 'l04' AND table = 't' AND active"
```

예상 출력:

<!-- lab: expect -->
```text
3000000
mutation_10.txt	0	1
3000000
mutation_10.txt	1	0
21000000
all_1_9_2_10	3001005
3000505
all_1_9_2_11	3000505
```

- ALTER가 응답한 직후에는 `is_done = 0`이고 합계도 **옛 값(300만)** 그대로입니다. 3초 뒤 끝나자 300만 × 7 = 2,100만이 됐습니다. 실행 속도에 따라 직후 조회에서 이미 새 값이 보일 수도 있습니다. 중요한 건 **응답이 적용 완료를 뜻하지 않는다**는 점입니다.
- mutation 번호는 블록 번호와 같은 순번을 씁니다(`mutation_10` → part 이름 끝 `_10`). 300만 행짜리 part를 통째로 다시 썼습니다.
- `mutations_sync = 1`이면 끝날 때까지 기다렸다가 응답하므로 바로 뒤 조회가 정확합니다.

### LAB 4-5. 경량 DELETE와 경량 UPDATE

```bash
chq "DELETE FROM l04.t WHERE id BETWEEN 500 AND 999"
chq "SELECT count() FROM l04.t"
chq "SELECT name, rows FROM system.parts WHERE database = 'l04' AND table = 't' AND active"
chq "SELECT command FROM system.mutations WHERE database = 'l04' AND table = 't'
     ORDER BY create_time DESC LIMIT 1 FORMAT TSVRaw"
chq "OPTIMIZE TABLE l04.t FINAL"
chq "SELECT name, rows FROM system.parts WHERE database = 'l04' AND table = 't' AND active"

# 경량 UPDATE: 일반 테이블에서
chq "UPDATE l04.t SET amount = 99 WHERE id = 1001"

# 경량 UPDATE를 허용하는 테이블
chq "CREATE TABLE l04.u (id UInt64, amount UInt32) ENGINE = MergeTree ORDER BY id
     SETTINGS enable_block_number_column = 1, enable_block_offset_column = 1"
chq "INSERT INTO l04.u SELECT number, 1 FROM numbers(1000000)"
chq "UPDATE l04.u SET amount = 99 WHERE id < 10"
chq "SELECT sum(amount) FROM l04.u"
chq "SELECT name, rows FROM system.parts WHERE database = 'l04' AND table = 'u' AND active"
chq "SELECT count() FROM system.mutations WHERE database = 'l04' AND table = 'u'"
```

예상 출력:

<!-- lab: expect -->
```text
3000005
all_1_9_2_12	3000505
(UPDATE _row_exists = 0 WHERE (id >= 500) AND (id <= 999))
all_1_9_3_12	3000005
Code: 48. DB::Exception: Lightweight updates are not supported. Lightweight updates are supported only for tables with materialized _block_number column. Run 'MODIFY SETTING enable_block_number_column = 1' command to enable it. (NOT_IMPLEMENTED) (version 26.8.56.12 (official build))
1000980
all_1_1_0	1000000
patch-f66a7fb29e113eb5444dffbf6befc91b-all_3_3_0_2	10
0
```

- 경량 DELETE 뒤 `count()`는 즉시 500행 줄었지만 **part 안에는 여전히 3,000,505행**이 있습니다. 내부적으로는 `_row_exists = 0`으로 표시하는 가벼운 mutation이고, 읽을 때 걸러 냅니다. `OPTIMIZE FINAL`(또는 자연스러운 merge) 뒤에야 실제로 3,000,005행이 됩니다.
- 경량 UPDATE는 26.8에서 **테이블에 `_block_number` 열이 있어야** 합니다. 새 테이블은 위처럼 만들고, 기존 테이블은 오류 메시지대로 `ALTER TABLE ... MODIFY SETTING enable_block_number_column = 1`을 먼저 실행합니다.
- 허용된 테이블의 `UPDATE`는 mutation을 만들지 않고(0개), **바뀐 10행만 담은 patch part**를 추가했습니다. 읽을 때 원래 part 위에 덧씌워 합계가 바로 1,000,980이 됩니다(990행 × 1 + 10행 × 99).

### LAB 4-6. 재시도한 INSERT의 중복 막기

```bash
chq "CREATE TABLE l04.d (id UInt64, v String) ENGINE = MergeTree ORDER BY id"
# (1) 기본값: 같은 INSERT 두 번
for i in 1 2; do chq "INSERT INTO l04.d VALUES (1, 'a'), (2, 'b')"; done
chq "SELECT count() FROM l04.d"

# (2) 중복 제거 창 켜기
chq "ALTER TABLE l04.d MODIFY SETTING non_replicated_deduplication_window = 100"
for i in 1 2; do chq "INSERT INTO l04.d VALUES (3, 'c'), (4, 'd')"; done
chq "SELECT count() FROM l04.d"

# (3) token: 같은 token은 한 번만, 다른 token은 같은 내용이라도 들어감
for i in 1 2; do chq "INSERT INTO l04.d VALUES (5, 'e')" insert_deduplication_token=batch-002; done
chq "INSERT INTO l04.d VALUES (5, 'e')" insert_deduplication_token=batch-003
chq "SELECT count() FROM l04.d"

# (4) insert_deduplicate=0으로 끄려고 하면?
chq "INSERT INTO l04.d VALUES (3, 'c'), (4, 'd')" insert_deduplicate=0
chq "SELECT count() FROM l04.d"

# (5) 26.8에서 실제로 끄는 설정
chq "INSERT INTO l04.d VALUES (3, 'c'), (4, 'd')" deduplicate_insert=disable
chq "SELECT count() FROM l04.d"
```

예상 출력:

<!-- lab: expect -->
```text
4
6
8
8
10
```

- (1) 비복제 MergeTree는 **기본으로 중복 제거를 하지 않아** 같은 2행이 두 번 들어갔습니다(4행).
- (2) 창을 켜면 같은 내용의 블록(해시가 같음)은 두 번째를 무시합니다(+2행만).
- (3) `insert_deduplication_token`을 주면 내용 대신 **token으로** 같은지 판단합니다. 재시도에는 같은 token, 일부러 같은 내용을 또 넣을 땐 다른 token을 씁니다.
- (4) `insert_deduplicate = 0`을 줘도 걸러졌습니다(8행 그대로). 26.8에는 새 설정 `deduplicate_insert`(기본 `enable`)가 있고, 이 값이 `insert_deduplicate`·`async_insert_deduplicate`보다 우선합니다. 옛 설정은 `deduplicate_insert = 'backward_compatible_choice'`일 때만 적용됩니다(`system.settings`의 description에 적혀 있음).
- (5) `deduplicate_insert = disable`로 주면 같은 내용도 들어갑니다(+2행 → 10행). 같은 내용을 일부러 다시 넣을 때는 이것이나 (3)처럼 다른 token을 씁니다.

### 정리

```bash
chq "DROP DATABASE IF EXISTS l04 SYNC"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 작은 INSERT가 잦으면 part 폭증 | 파티션 하나의 활성 part가 `parts_to_delay_insert`(1000)를 넘으면 INSERT가 느려지고, `parts_to_throw_insert`(3000)를 넘으면 `Too many parts` 오류 | 앱에서 모아서 넣기(초당 1번, 1만~10만 행), 또는 `async_insert = 1` |
| merge 시점은 서버가 정함 | part 수가 언제 줄지 예측 불가 | 결과 정확성을 merge에 기대지 않기. 강제는 `OPTIMIZE FINAL`(큰 테이블에선 전체를 다시 씀) |
| merge 중 디스크 일시 증가 | 새 part + 옛 part가 `old_parts_lifetime`(480초) 동안 함께 존재 | 디스크 여유를 가장 큰 파티션 크기 이상 확보 |
| merge는 파티션 경계를 넘지 않음 | 파티션을 너무 잘게 나누면 part가 줄지 않음 | 파티션은 월 단위 정도로 크게 |
| `ALTER UPDATE/DELETE`는 비동기·고비용 | 응답 후에도 옛 값이 보일 수 있고, 조건에 맞는 행이 있는 part를 통째로 다시 씀 | 잦은 수정은 피하고 Replacing 엔진(05)이나 경량 DELETE/UPDATE 사용. 확인이 필요하면 `mutations_sync = 1` |
| 실패한 mutation은 계속 재시도 | 이후 mutation과 merge가 밀림 | `system.mutations`의 `latest_fail_reason` 확인 후 `KILL MUTATION` |
| 경량 DELETE는 공간을 바로 비우지 않음 | 숨김 표시만 하므로 디스크 사용량은 merge까지 그대로 | 대량 삭제는 파티션 단위 `ALTER TABLE ... DROP PARTITION`이 가장 빠름 |
| 경량 UPDATE는 테이블 설정 필요 | `_block_number` 열이 없으면 Code 48 | `enable_block_number_column = 1`(필요 시 `enable_block_offset_column = 1`) 설정 |
| async insert 비대기 모드 | `wait_for_async_insert = 0`이면 서버 장애 시 버퍼 속 데이터 손실 | 기본값(1) 유지 |
| 비복제 테이블 중복 제거는 기본 꺼짐 | 네트워크 재시도로 같은 데이터가 두 번 들어감 | `non_replicated_deduplication_window` 설정 + `insert_deduplication_token` |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `Too many parts` 오류 / INSERT가 갑자기 느림 | 파티션별 활성 part 수(`SELECT partition, count() FROM system.parts WHERE active GROUP BY partition`), INSERT 빈도와 크기 |
| `OPTIMIZE` 후에도 part가 여러 개 | 파티션이 여러 개인가(merge는 파티션별), 진행 중 merge(`system.merges`) |
| ALTER UPDATE 했는데 값이 그대로 | `system.mutations`의 `is_done`, `parts_to_do`, `latest_fail_reason` |
| 디스크가 예상보다 큼 | `active = 0` part가 남아 있는가(480초 대기), 경량 DELETE 후 merge 전인가 |
| 재시도 후 행이 두 배 | `non_replicated_deduplication_window` 설정, 재시도 때 같은 `insert_deduplication_token`을 썼는가 |
| `UPDATE` 실행 시 Code 48 | 테이블 설정 `enable_block_number_column` |

## 8. 더 보기

- INSERT 권장 방식: [Inserting ClickHouse data](https://clickhouse.com/docs/guides/inserting-data)
- MergeTree와 part·merge: [MergeTree table engine](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree)
- 비동기 INSERT: [Asynchronous inserts](https://clickhouse.com/docs/optimize/asynchronous-inserts)
- mutation: [ALTER TABLE ... UPDATE](https://clickhouse.com/docs/sql-reference/statements/alter/update), [system.mutations](https://clickhouse.com/docs/operations/system-tables/mutations)
- 경량 삭제·수정: [DELETE Statement](https://clickhouse.com/docs/sql-reference/statements/delete), [UPDATE Statement](https://clickhouse.com/docs/sql-reference/statements/update)
- INSERT 중복 제거: [Deduplicating inserts on retries](https://clickhouse.com/docs/guides/developer/deduplicating-inserts-on-retries)

## 확인 문제

1. 센서 1,000개가 1초마다 1행씩 각자 INSERT합니다. 한 시간 뒤 어떤 문제가 생길 수 있고, 어떻게 고칠까요?
2. `ALTER TABLE t DELETE WHERE ...`가 성공 응답을 줬는데 바로 다음 `count()`가 줄지 않았습니다. 왜일까요?
3. `DELETE FROM t WHERE ...` 직후 `count()`는 줄었는데 `system.parts`의 `rows`와 디스크 사용량은 그대로입니다. 언제 줄어들까요?

<details><summary>답 보기</summary>

1. 초당 1,000개의 part가 생겨 merge가 따라가지 못하면 활성 part가 1,000개를 넘어 INSERT가 지연되고, 3,000개를 넘으면 `Too many parts`로 실패합니다. 수집기에서 모아 초당 1번 정도로 넣거나 `async_insert = 1`을 켭니다.
2. `ALTER ... DELETE`는 mutation 등록 후 바로 응답하고 실제 삭제는 백그라운드에서 part를 다시 쓰며 진행합니다. `system.mutations`의 `is_done`을 확인하거나 `mutations_sync = 1`로 실행합니다.
3. 경량 DELETE는 `_row_exists = 0` 표시만 하고 읽을 때 걸러 냅니다. 해당 part가 merge(또는 `OPTIMIZE FINAL`)로 다시 써질 때 실제로 빠지고, 옛 part가 480초 뒤 지워지면 디스크도 줄어듭니다.

</details>

---

[← 03 쿼리 실행](03-query-execution.md) · [학습 순서](../learning-path.md) · [다음: 05 Replacing·Aggregating·MV →](05-engines-and-mv.md)
