# 02. MergeTree 딥다이브 — part·granule·정렬 키로 읽을 범위 줄이기

[← 01 열 저장·자료형·압축](01-columns-and-types.md) · [학습 순서](../learning-path.md) · [다음: 03 쿼리 실행·EXPLAIN·query_log →](03-query-execution.md)

[용어 사전](../glossary.md) · [공식 문서](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree)

주문 한 건을 찾으려고 표 전체를 읽어야 할까요? MergeTree는 새 데이터를 정렬해 **파트(part)**로 저장합니다. 파트 안에서는 대표 키를 보고 이번 실습의 8,192행짜리 묶음 중 어디를 읽을지 고릅니다.

이 강의를 마치면:

- `202601_1_4_1` 같은 part 이름을 읽고 INSERT·merge 이력을 설명합니다.
- primary key가 **중복을 막지 않는다**는 것을 직접 확인합니다.
- 정렬 키 앞쪽 열·뒤쪽 열·파티션 키·skip index 조건이 `read_rows`를 얼마나 줄이는지 `EXPLAIN indexes = 1`로 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| part | 한 번에 들어온 택배 상자 | INSERT 한 번(또는 merge 결과)으로 생기는 정렬된 데이터 묶음. 디렉터리 하나 |
| merge | 작은 상자를 큰 상자로 다시 포장 | 같은 파티션에 있는 여러 파일 묶음(part)을 정렬 순서를 유지하며 하나로 합치는 작업 |
| partition | 월별 서랍 | `PARTITION BY` 값이 같은 part끼리 묶음. 서로 다른 파티션은 합치지 않음 |
| granule | 책의 한 페이지 | 기본 8,192행. 읽기의 최소 단위 |
| mark | 페이지 번호 책갈피 | granule이 열 파일의 어디서 시작하는지 |
| primary index | 페이지마다 첫 단어만 적은 목차 | granule마다 정렬 키 첫 행 값만 저장(sparse). 유일성 검사 없음 |
| 정렬 키 (`ORDER BY`) | 사전의 가나다 순서 | part 안의 행 정렬 순서. 따로 `PRIMARY KEY`를 안 쓰면 이것이 목차 |
| skip index | 페이지마다 붙인 요약 쪽지 | granule 묶음마다 minmax·bloom filter 등 요약을 두어 건너뛰기 |
| level | 다시 포장한 횟수 | merge를 거칠 때마다 1씩 커짐 |

## 2. 구조

**그림 2-1. 물리 구조: 파티션·part·granule과 인덱스 파일**

```mermaid
flowchart TB
    T[("테이블 visits<br/>PARTITION BY toYYYYMM day<br/>ORDER BY user_id, day")]
    T --> PA["파티션 202601"]
    T --> PB["파티션 202602"]
    PA --> P1["part 202601_1_4_1<br/>(블록 1~4를 merge, level 1)"]
    PB --> P2["part 202602_2_2_0"]
    P1 --> G1["granule 0<br/>행 0~8191"]
    P1 --> G2["granule 1<br/>행 8192~16383"]
    P1 --> IDX["primary.cidx<br/>granule마다 첫 행의 키 값"]
    P1 --> MM["minmax_day.idx / partition.dat<br/>part의 파티션 값·최솟값·최댓값"]
    P1 --> SK["skp_idx_*.idx<br/>skip index (선택)"]
```

**그림 2-2. 논리 구조: 정렬 키로 읽을 granule 고르기**

```mermaid
flowchart LR
    Q["WHERE user_id = 42<br/>AND day >= '2026-02-01'"] --> MM["파티션 값·minmax로<br/>part 거르기"]
    MM --> PK["primary index<br/>granule 첫 키로 이진 탐색"]
    PK --> SK["skip index로<br/>granule 더 거르기 (선택)"]
    SK --> RD["남은 granule만 읽기<br/>8192행 단위"]
    ORD["ORDER BY (user_id, day)<br/>= 정렬 키 = 기본 primary key"] -.-> PK
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class Q ext
    class MM,PK,SK,RD proc
    class ORD ctrl
```

part 이름 `파티션_최소블록_최대블록_레벨`:

| 이름 | 뜻 |
| --- | --- |
| `202601_1_1_0` | 202601 파티션, 블록 번호 1번 INSERT로 생김, merge 안 됨 |
| `202601_1_4_1` | 블록 1~4번을 한 번 merge한 결과 |
| `202602_2_2_1` | 블록 2번 part 하나를 다시 쓴 결과 (`OPTIMIZE ... FINAL`은 part가 하나여도 다시 씀) |

블록 번호는 테이블 전체에서 INSERT 순서대로 늘어납니다. 파티션이 달라도 번호는 공유합니다.

## 3. 동작 흐름: WHERE 조건으로 granule 고르기

**그림 2-3. 동작 흐름: WHERE 조건으로 granule 고르기**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant P as 쿼리 계획
    participant MM as part별 minmax·partition 값
    participant PK as primary index
    participant SK as skip index
    participant R as 열 파일 읽기
    U->>P: SELECT count() FROM events WHERE event_type='purchase'
    P->>MM: 조건에 맞을 수 없는 part 제외 (Min-Max, Partition)
    MM-->>P: 남은 part 목록
    P->>PK: 각 part에서 키 범위 이진 탐색
    PK-->>P: 남은 granule (8/62)
    P->>SK: skip index가 있으면 granule 한 번 더 거르기
    SK-->>P: 최종 granule 범위
    P->>R: 남은 granule만 읽고 행 단위로 다시 필터
    R-->>U: 결과
```

- 목차는 granule마다 **첫 행 값**만 있으므로 "이 granule에 있을 수도 있다"까지만 압니다. 그래서 `read_rows`는 항상 8,192의 배수 근처이고, 실제 결과 행 수보다 큽니다.
- 정렬 키 뒤쪽 열 조건은 앞 열 값이 granule 사이에서 거의 바뀌지 않을 때만 범위를 줄입니다.

## 4. 기능 한눈에

| 기능 | 예 |
| --- | --- |
| part 목록 | `SELECT name, partition, level, rows, marks, active FROM system.parts WHERE table='visits'` |
| 목차 내용 보기 | `SELECT * FROM mergeTreeIndex('lab', 'events')` |
| 인덱스 사용 확인 | `EXPLAIN indexes = 1 SELECT ...` |
| 강제 merge | `OPTIMIZE TABLE t FINAL` (실습용. 운영에선 비용 큼) |
| 파티션 단위 관리 | `ALTER TABLE t DROP PARTITION 202601`, `DETACH/ATTACH PARTITION` |
| skip index | `INDEX idx col TYPE bloom_filter(0.01) GRANULARITY 1`, `minmax`, `set(100)` |
| 기존 데이터에 index 만들기 | `ALTER TABLE t ADD INDEX ...` 후 `ALTER TABLE t MATERIALIZE INDEX ...` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　삽입 단위와 병합 시점 → 활성 파트 수와 행 수

1. **Skydive에 요청** “이 실습에서 ‘삽입 단위와 병합 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. INSERT마다 part가 생긴다’입니다.
3. **결과 확인** **활성 파트 수와 행 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** part 이름 202603&#95;5&#95;9&#95;2는 무엇을 말해 주나요?

실행기 계획 · 출력 대조 8 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

기준 버전: ClickHouse 26.8.56.12. `read_rows`를 비교할 때는 `use_query_condition_cache=0`을 붙입니다. 26.8은 같은 WHERE 조건의 결과를 기억해 두 번째 실행부터 granule을 더 건너뛰기 때문에(LAB 2-6) 첫 실행과 숫자가 달라집니다.

```bash
docker compose -f databases/clickhouse/compose.yaml up -d --wait clickhouse
source databases/clickhouse/labs/env.sh
chq "CREATE DATABASE IF NOT EXISTS l02"
```

### LAB 2-1. INSERT마다 part가 생긴다

```bash
chq "CREATE TABLE l02.visits (day Date, user_id UInt32, url String, ms UInt32)
     ENGINE = MergeTree PARTITION BY toYYYYMM(day) ORDER BY (user_id, day)"
chq "INSERT INTO l02.visits VALUES ('2026-01-05', 1, '/a', 10), ('2026-01-06', 2, '/b', 20), ('2026-02-01', 1, '/c', 30)"
chq "INSERT INTO l02.visits VALUES ('2026-01-07', 3, '/d', 40)"
chq "SELECT name, partition, min_block_number AS min_blk, max_block_number AS max_blk, level, rows, active
     FROM system.parts WHERE database='l02' AND table='visits' ORDER BY name FORMAT PrettyCompactMonoBlock"
```

예상 출력:

<!-- lab: expect -->
```text
   ┌─name─────────┬─partition─┬─min_blk─┬─max_blk─┬─level─┬─rows─┬─active─┐
1. │ 202601_1_1_0 │ 202601    │       1 │       1 │     0 │    2 │      1 │
2. │ 202601_3_3_0 │ 202601    │       3 │       3 │     0 │    1 │      1 │
3. │ 202602_2_2_0 │ 202602    │       2 │       2 │     0 │    1 │      1 │
   └──────────────┴───────────┴─────────┴─────────┴───────┴──────┴────────┘
```

첫 INSERT 한 번에 행이 1월·2월에 걸쳐 있어 **part가 두 개**(블록 1, 2) 생겼습니다. 두 번째 INSERT는 블록 3입니다. 하나의 INSERT도 파티션 수만큼 part를 만듭니다.

### LAB 2-2. merge 후 이름과, 중복을 막지 않는 primary key

```bash
# 이미 있는 키 (user_id=1, day=2026-01-05)를 한 번 더 넣기
chq "INSERT INTO l02.visits VALUES ('2026-01-05', 1, '/a', 10)"
chq "OPTIMIZE TABLE l02.visits FINAL"
chq "SELECT name, level, rows, active FROM system.parts
     WHERE database='l02' AND table='visits' ORDER BY name FORMAT PrettyCompactMonoBlock"
chq "SELECT * FROM l02.visits ORDER BY user_id, day FORMAT PrettyCompactMonoBlock"
```

예상 출력:

<!-- lab: expect -->
```text
   ┌─name─────────┬─level─┬─rows─┬─active─┐
1. │ 202601_1_1_0 │     0 │    2 │      0 │
2. │ 202601_1_4_1 │     1 │    4 │      1 │
3. │ 202601_3_3_0 │     0 │    1 │      0 │
4. │ 202601_4_4_0 │     0 │    1 │      0 │
5. │ 202602_2_2_0 │     0 │    1 │      0 │
6. │ 202602_2_2_1 │     1 │    1 │      1 │
   └──────────────┴───────┴──────┴────────┘
   ┌────────day─┬─user_id─┬─url─┬─ms─┐
1. │ 2026-01-05 │       1 │ /a  │ 10 │
2. │ 2026-01-05 │       1 │ /a  │ 10 │
3. │ 2026-02-01 │       1 │ /c  │ 30 │
4. │ 2026-01-06 │       2 │ /b  │ 20 │
5. │ 2026-01-07 │       3 │ /d  │ 40 │
   └────────────┴─────────┴─────┴────┘
```

- 1월의 블록 1·3·4가 `202601_1_4_1`(level 1) 하나로 합쳐졌습니다. 옛 part는 `active=0`으로 남았다가 `old_parts_lifetime`(기본 480초) 뒤에 지워집니다.
- **같은 키 행이 merge 후에도 두 개입니다.** 일반 MergeTree는 정렬만 하고 중복을 지우지 않습니다. 중복 제거는 05강의 ReplacingMergeTree에서 다룹니다.

### LAB 2-3. granule과 목차 보기

```bash
chq "SELECT sum(rows) AS rows, sum(marks) AS marks,
            formatReadableSize(sum(primary_key_bytes_in_memory)) AS pk_mem,
            formatReadableSize(sum(bytes_on_disk)) AS on_disk
     FROM system.parts WHERE database='lab' AND table='events' AND active"
chq "SELECT part_name, mark_number, rows_in_granule, event_type, event_date
     FROM mergeTreeIndex('lab', 'events') WHERE part_name = '202601_4_4_0' LIMIT 4"
```

예상 출력:

<!-- lab: expect -->
```text
500000	68	584.00 B	11.27 MiB
202601_4_4_0	0	8192	add_to_cart	2026-01-01
202601_4_4_0	1	8192	add_to_cart	2026-01-14
202601_4_4_0	2	8192	add_to_cart	2026-01-27
202601_4_4_0	3	8192	page_view	2026-01-04
```

50만 행에 목차 항목은 68개(part 6개의 granule 62개 + part마다 끝 표시)뿐이고, 메모리에 올라간 목차는 584바이트입니다. 목차가 이렇게 작아서 수십억 행 테이블도 목차 전체를 메모리에 둘 수 있습니다. `events`의 정렬 키는 `(event_type, event_date, user_id, event_time)`입니다. granule 하나 안에서 `event_date`가 약 13일씩 넘어가는 것이 보입니다.

### LAB 2-4. 정렬 키 앞 열과 뒤 열 조건 비교

```bash
for w in "event_type = 'purchase'" \
         "event_date = '2026-03-03'" \
         "user_id = 4242" \
         "event_type = 'purchase' AND user_id = 4242"; do
  ID=$(newid)
  r=$(chq "SELECT count() FROM events WHERE $w" query_id=$ID use_query_condition_cache=0)
  echo "$w => $r"; qlog $ID
done
```

예상 출력:

<!-- lab: expect -->
```text
event_type = 'purchase' => 20091
{"read_rows":65536,"read_bytes":"64.21 KiB","result_rows":1,"ms":3,"memory":"5.23 MiB"}
event_date = '2026-03-03' => 2780
{"read_rows":32768,"read_bytes":"64.00 KiB","result_rows":1,"ms":6,"memory":"5.13 MiB"}
user_id = 4242 => 10
{"read_rows":500000,"read_bytes":"1.91 MiB","result_rows":1,"ms":4,"memory":"5.21 MiB"}
event_type = 'purchase' AND user_id = 4242 => 0
{"read_rows":65536,"read_bytes":"272.05 KiB","result_rows":1,"ms":5,"memory":"5.27 MiB"}
```

| 조건 | 정렬 키에서 위치 | 읽은 행 |
| --- | --- | --- |
| `event_type` | 1번째 | 65,536 (8 granule) |
| `event_date` | 2번째, 앞 열 값이 4종뿐 | 32,768 (4 granule) |
| `user_id` | 3번째, 앞 열 조합이 720종 | 500,000 (전부) |

`user_id`로 10건을 찾으려고 50만 행을 모두 읽었습니다. 정렬 키 뒤쪽 열은 앞쪽 열 값이 granule 안에서 고정될 만큼 **앞 열의 종류가 적을 때**만 도움이 됩니다. 자주 거르는 열을 정렬 키 앞에 두고, 종류가 적은 열부터 나열하는 것이 기본 원칙입니다.

`EXPLAIN`으로 어떤 단계에서 몇 granule이 남았는지 확인합니다.

```bash
chq "EXPLAIN indexes = 1 SELECT count() FROM events WHERE event_type = 'purchase' FORMAT TSVRaw" \
  | grep -E 'Min-Max|Partition|PrimaryKey|Condition|Granules'
```

예상 출력:

<!-- lab: expect -->
```text
         Parts: 6 | Granules: 8
           Min-Max
             Condition: true
             Granules: 62/62
           Partition
             Condition: true
             Granules: 62/62
           PrimaryKey
             Condition: (event_type in ['purchase', 'purchase'])
             Granules: 8/62
```

### LAB 2-5. 파티션 가지치기

```bash
ID=$(newid)
chq "SELECT count() FROM events WHERE event_time >= '2026-03-01' AND event_time < '2026-03-08'" \
  query_id=$ID use_query_condition_cache=0
qlog $ID
chq "EXPLAIN indexes = 1 SELECT count() FROM events
     WHERE event_time >= '2026-03-01' AND event_time < '2026-03-08' FORMAT TSVRaw" \
  | grep -E 'Min-Max|Partition|PrimaryKey|Parts:|Granules'
```

예상 출력:

<!-- lab: expect -->
```text
19055
{"read_rows":85045,"read_bytes":"332.21 KiB","result_rows":1,"ms":2,"memory":"5.12 MiB"}
         Parts: 1 | Granules: 10
           Min-Max
             Parts: 1/6
             Granules: 10/62
           Partition
             Parts: 1/1
             Granules: 10/10
           PrimaryKey
             Parts: 1/1
             Granules: 10/10
```

`PARTITION BY toYYYYMM(event_time)` 덕분에 3월 part 하나만 남았습니다(Min-Max 단계에서 6개 중 1개). 하지만 `event_time`은 정렬 키 맨 뒤라 primary index는 더 줄이지 못하고 **3월 전체(85,045행)** 를 읽었습니다. 7일치를 원해도 한 달치를 읽는 셈입니다.

### LAB 2-6. skip index와 조건 캐시

정렬 키에 없는 `session_id`로 찾을 때, bloom filter skip index가 있는 사본과 비교합니다.

```bash
chq "CREATE TABLE l02.events_bf (
  event_id UInt64, event_time DateTime('UTC'), user_id UInt32, session_id String,
  event_type LowCardinality(String),
  INDEX idx_session session_id TYPE bloom_filter(0.01) GRANULARITY 1
) ENGINE = MergeTree ORDER BY (event_type, event_time)"
chq "INSERT INTO l02.events_bf SELECT event_id, event_time, user_id, session_id, event_type FROM lab.events"

for t in events l02.events_bf; do
  ID=$(newid)
  r=$(chq "SELECT count() FROM $t WHERE session_id = 'session-77777'" query_id=$ID use_query_condition_cache=0)
  echo "$t => $r"; qlog $ID
done
chq "SELECT name, type_full, formatReadableSize(data_compressed_bytes) AS size
     FROM system.data_skipping_indices WHERE database='l02'"
```

예상 출력:

<!-- lab: expect -->
```text
events => 5
{"read_rows":500000,"read_bytes":"7.58 MiB","result_rows":1,"ms":9,"memory":"5.21 MiB"}
l02.events_bf => 5
{"read_rows":16384,"read_bytes":"254.25 KiB","result_rows":1,"ms":3,"memory":"5.19 MiB"}
idx_session	bloom_filter(0.01)	337.56 KiB
```

bloom filter(약 338KiB)로 62개 granule 중 2개만 읽었습니다. `EXPLAIN indexes = 1`에 `Skip ... Granules: 2/62` 단계가 추가로 보입니다.

이번에는 조건 캐시를 켠 채(기본값) 아직 실행한 적 없는 조건으로 같은 쿼리를 두 번 실행합니다.

```bash
for i in 1 2; do
  ID=$(newid); chq "SELECT count() FROM events WHERE session_id = 'session-12345'" query_id=$ID >/dev/null; qlog $ID
done
```

예상 출력:

<!-- lab: expect -->
```text
{"read_rows":500000,"read_bytes":"7.58 MiB","result_rows":1,"ms":6,"memory":"5.22 MiB"}
{"read_rows":80485,"read_bytes":"1.22 MiB","result_rows":1,"ms":3,"memory":"5.11 MiB"}
```

두 번째부터 읽는 행이 줄어듭니다. 26.8은 기본으로 켜진 query condition cache(`use_query_condition_cache=1`)에 "이 조건으로는 결과가 없던 granule"을 기억해 다음 실행에서 건너뜁니다. 인덱스 설계를 비교할 때는 이 캐시를 끄고 재야 공정합니다.

### 정리

```bash
chq "DROP DATABASE IF EXISTS l02"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| primary key는 유일성을 보장하지 않음 | 같은 키 행이 그대로 쌓임 (LAB 2-2) | 중복 제거가 필요하면 ReplacingMergeTree + 조회 시 `FINAL` 또는 집계로 처리 |
| 정렬 키는 테이블 생성 후 앞부분을 바꿀 수 없음 | 잘못 고르면 새 테이블로 옮겨야 함 | 주요 WHERE 조건을 먼저 정리하고 키 결정. `ALTER ... MODIFY ORDER BY`는 새로 추가한 열을 뒤에 붙이는 것만 가능 |
| 뒤쪽 키 열은 앞 열 종류가 많으면 무용지물 | 전체 스캔 (LAB 2-4 `user_id`) | 종류가 적은 열을 앞에, 자주 거르는 열을 앞쪽에 |
| 파티션은 merge 경계 | 파티션이 너무 잘면 part가 많아지고 merge가 못 따라감 | 보통 월 단위. 파티션 수는 수백 개 이하로 |
| 한 INSERT가 여러 파티션에 걸치면 part가 여러 개 | 파티션 수만큼 작은 part | 한 번에 넣는 데이터가 너무 많은 파티션에 걸치지 않게 (기본 상한 `max_partitions_per_insert_block`=100) |
| `OPTIMIZE ... FINAL`은 파티션 전체를 다시 씀 | 큰 테이블에선 디스크·CPU를 크게 씀 | 실습·작은 테이블에서만. 운영은 background merge에 맡김 |
| skip index는 granule 단위 요약 | 값이 granule마다 고르게 흩어져 있으면 효과 없음 | 드물게 나타나는 값 찾기에 사용, `EXPLAIN`의 `Skip` 단계로 효과 확인 |
| `ADD INDEX`는 새 데이터에만 적용 | 기존 part는 index 없이 읽힘 | `ALTER TABLE ... MATERIALIZE INDEX` 실행 |
| query condition cache | 같은 쿼리의 두 번째 실행부터 `read_rows`가 줄어 비교가 왜곡됨 | 측정 시 `use_query_condition_cache=0` |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 조건을 걸었는데 전체를 읽음 | `EXPLAIN indexes = 1`의 PrimaryKey `Granules: n/n`. 조건 열이 정렬 키 몇 번째인지, 앞 열 종류 수 |
| 같은 쿼리가 실행할 때마다 `read_rows`가 다름 | query condition cache, 그 사이에 merge가 일어나 part가 바뀌었는지 (`system.parts`) |
| 중복 행이 보임 | 엔진이 일반 MergeTree인지 (`SHOW CREATE TABLE`) |
| part 수가 계속 늘어남 | INSERT 크기·빈도, 파티션 키가 너무 잘게 쪼개졌는지. 04강에서 자세히 |
| skip index를 만들었는데 효과 없음 | 기존 part에 `MATERIALIZE INDEX`를 했는지, `EXPLAIN`의 `Skip` 단계 |

## 8. 더 보기

- [MergeTree 엔진](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree)
- [Primary index 설명 (sparse index)](https://clickhouse.com/docs/guides/best-practices/sparse-primary-indexes)
- [파티션](https://clickhouse.com/docs/partitions)
- [Data skipping index](https://clickhouse.com/docs/optimize/skipping-indexes)
- [EXPLAIN](https://clickhouse.com/docs/sql-reference/statements/explain)
- [system.parts](https://clickhouse.com/docs/operations/system-tables/parts)
- [mergeTreeIndex 테이블 함수](https://clickhouse.com/docs/sql-reference/table-functions/mergeTreeIndex)
- [Query condition cache](https://clickhouse.com/docs/operations/query-condition-cache)

## 확인 문제

1. part 이름 `202603_5_9_2`는 무엇을 말해 주나요?
2. `ORDER BY (event_type, event_date, user_id, event_time)` 테이블에서 `WHERE user_id = 4242`가 전체를 읽은 이유는?
3. 정렬 키에 없는 `session_id`로 자주 한 건씩 찾아야 합니다. 정렬 키를 바꾸지 않고 쓸 수 있는 방법과 확인 방법은?

<details><summary>답 보기</summary>

1. 2026년 3월 파티션에서 블록 5~9번 INSERT로 생긴 part들을 merge한 결과이고, 다시 쓰인 횟수(level)는 2입니다.
2. 앞 열 `(event_type, event_date)` 조합이 720종이라 granule마다 앞 열 값이 바뀝니다. 목차는 granule 첫 행만 알기 때문에 `user_id` 범위로 granule을 걸러낼 수 없습니다.
3. `INDEX ... TYPE bloom_filter GRANULARITY 1` skip index를 추가하고 기존 데이터에 `MATERIALIZE INDEX`를 실행합니다. `EXPLAIN indexes = 1`의 `Skip` 단계 Granules와 `use_query_condition_cache=0`으로 잰 `read_rows`로 확인합니다.

</details>

---

[← 01 열 저장·자료형·압축](01-columns-and-types.md) · [학습 순서](../learning-path.md) · [다음: 03 쿼리 실행·EXPLAIN·query_log →](03-query-execution.md)
