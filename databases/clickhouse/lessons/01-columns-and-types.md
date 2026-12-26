# 01. 열 저장과 자료형 딥다이브 — 읽는 열만 읽고, 작게 저장하기

[← 00 한눈에 보기와 첫 쿼리](00-overview-first-query.md) · [학습 순서](../learning-path.md) · [다음: 02 MergeTree part·granule·정렬 키 →](02-mergetree-parts-index.md)

[용어 사전](../glossary.md) · [공식 문서](https://clickhouse.com/docs/sql-reference/data-types)

국가별 구매 건수를 셀 때는 상품 설명까지 읽을 필요가 없습니다. **ClickHouse**는 같은 열의 값을 모아 저장합니다. 필요한 열만 골라 읽을 때 자료형과 압축 방식에 따라 읽는 양이 얼마나 달라지는지 비교합니다.

이 강의를 마치면:

- 쿼리에 넣은 열 수에 따라 읽는 바이트가 어떻게 달라지는지 숫자로 설명합니다.
- Decimal과 Float, String과 LowCardinality, Nullable을 쓰면 무엇이 달라지는지 결과와 크기로 비교합니다.
- `system.columns`로 열별 압축 크기를 보고 Delta·DoubleDelta·T64·ZSTD 같은 압축 방식을 고릅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 열 지향 저장 | 엑셀 시트를 세로줄마다 잘라 다른 서랍에 넣기 | 같은 열의 값을 모아 두어 조회에 필요한 열만 읽을 수 있는 저장 방식 |
| `.bin` 파일 | 서랍 속 압축 봉투 | 한 열의 값을 블록 단위로 압축한 데이터 파일 (Wide part) |
| Compact part | 작은 짐은 상자 하나에 | 작은 part는 모든 열을 `data.bin` 하나에 몰아 저장. 열 단위로 읽는 것은 같음 |
| LowCardinality | 자주 쓰는 단어에 번호 붙이기 | 값 종류가 적은 문자열을 사전(dict) + 번호로 저장 |
| Nullable | 값 옆에 "비어 있음" 표시 칸 추가 | 값 열 + NULL 여부를 담는 별도 열(1바이트/행) |
| Decimal | 원 단위까지 정확한 장부 | 정수로 저장하고 소수점 위치만 기억. 합계 오차 없음 |
| Float | 근삿값 계산기 | 2진 부동소수점. `0.1 + 0.2 ≠ 0.3` |
| CODEC | 짐 싸는 방법 | 열마다 지정하는 압축 방식. 기본은 LZ4 |
| Delta / DoubleDelta | 이전 값과의 차이만 적기 | 시간처럼 일정하게 증가하는 값을 아주 작게 만듦 |

## 2. 구조

**그림 1-1. 물리 구조: part 디렉터리 안 열 파일(Wide·Compact)**

```mermaid
flowchart LR
    T[("표 lab.events")] --> P1["part 202601_4_4_0<br/>Wide"]
    T --> P2["part 202602_6_6_0<br/>Compact"]
    P1 --> C1["event_time.bin + .cmrk2"]
    P1 --> C2["user_id.bin + .cmrk2"]
    P1 --> C3["country.bin + country.dict.bin"]
    P1 --> C4["properties.keys.bin / properties.values.bin"]
    P2 --> D1["data.bin 하나에 모든 열<br/>열별로 구역이 나뉨"]
    Q["SELECT sum duration_ms"] -. 이 열만 읽음 .-> C5["duration_ms.bin"]
    P1 --> C5
```

**그림 1-2. 논리 구조: 열 타입과 저장 표현**

```mermaid
flowchart LR
    T["열 타입"] --> N["숫자·날짜<br/>UInt32 · DateTime"] --> NB["고정 폭 값 그대로"]
    T --> LC["LowCardinality(String)"] --> LCB["사전 + 번호 열"]
    T --> NU["Nullable(T)"] --> NUB["값 열 + null 표시 열"]
    T --> MP["Map(K, V)"] --> MPB["keys 배열 열 + values 배열 열"]
    NB --> CD["열마다 코덱 압축<br/>기본 LZ4, ZSTD·Delta 선택"]
    LCB --> CD
    NUB --> CD
    MPB --> CD
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class T ctrl
    class NB,LCB,NUB,MPB,CD store
```

| 구성 | 하는 일 | 실제 파일 (Wide part) |
| --- | --- | --- |
| 열 데이터 | 값을 압축 블록으로 저장 | `<열>.bin` |
| mark | "몇 번째 행 묶음은 파일 어디부터"라는 책갈피 | `<열>.cmrk2` |
| LowCardinality 사전 | 문자열 종류 목록 | `<열>.dict.bin` |
| Map | 키 배열과 값 배열을 각각 따로 저장 | `properties%2Ekeys.bin`, `properties%2Evalues.bin` |
| 열 목록·행 수·체크섬 | part 정보 | `columns.txt`, `count.txt`, `checksums.txt` |

part 크기가 `min_bytes_for_wide_part`(기본 10MiB)보다 작으면 Compact part가 되어 열이 `data.bin` 하나에 모입니다. 파일 수만 다르고, 읽을 때는 여전히 필요한 열 구역만 읽습니다.

## 3. 동작 흐름: 열 하나를 읽는 쿼리

**그림 1-3. 동작 흐름: 열 하나를 읽는 쿼리**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant S as 서버(쿼리 실행)
    participant M as mark(.cmrk2)
    participant B as 열 파일(.bin)
    U->>S: SELECT sum(duration_ms) FROM events
    S->>S: 필요한 열 목록 계산 → duration_ms 하나
    loop part마다
        S->>M: 읽을 행 묶음의 파일 위치 조회
        S->>B: duration_ms.bin의 해당 압축 블록만 읽기
        B-->>S: 압축 해제된 값 (UInt32 × 행 수)
        S->>S: 블록 단위로 합계 누적
    end
    S-->>U: 결과 1행
    Note over S,B: event_id·properties 등 다른 열 파일은 열지 않음
```

- `read_bytes`는 **압축을 푼 뒤의 크기**입니다. `UInt32` 50만 행이면 500,000 × 4바이트 ≈ 1.91MiB입니다.
- `count()`만 하면 각 part의 `count.txt`로 답하므로 열을 하나도 읽지 않습니다.

## 4. 기능 한눈에

| 기능 | 예 |
| --- | --- |
| 열별 압축 크기 | `SELECT name, data_compressed_bytes, data_uncompressed_bytes FROM system.columns WHERE table='events'` |
| 정확한 금액 | `Decimal(12, 2)`, `toDecimal64(x, 2)` |
| 시간대가 붙은 시각 | `DateTime('UTC')`, `toTimeZone(t, 'Asia/Seoul')`, `toDate(t, 'Asia/Seoul')` |
| 종류가 적은 문자열 | `LowCardinality(String)` |
| 비어 있을 수 있는 값 | `Nullable(UInt32)`, `count(col)`은 NULL 제외 |
| 열 압축 지정 | `ts DateTime CODEC(Delta, ZSTD(1))`, `n UInt32 CODEC(T64, LZ4)` |
| 안전한 변환 | `toUInt8OrNull('300')`, `toUInt8OrZero('abc')` |
| 타입 확인 | `toTypeName(expr)` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　자료형과 선택한 열 수 → 열별 저장 크기와 읽기 비용

1. **Skydive에 요청** “이 실습에서 ‘자료형과 선택한 열 수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 쓴 열 수만큼 읽는다’입니다.
3. **결과 확인** **열별 저장 크기와 읽기 비용**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** SELECT user&#95;id, revenue FROM events와 SELECT &#42; FROM events는 같은 50만 행을 읽습니다. 왜 실행 비용이 크게 다른가요?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

기준 버전: ClickHouse 26.8.56.12. 시간(`ms`)과 메모리는 실행마다 조금씩 달라집니다.

```bash
# 저장소 루트에서
docker compose -f databases/clickhouse/compose.yaml up -d --wait clickhouse
source databases/clickhouse/labs/env.sh
chq "CREATE DATABASE IF NOT EXISTS l01"
```

### LAB 1-1. 쓴 열 수만큼 읽는다

```bash
for q in "SELECT count() FROM events" \
         "SELECT sum(duration_ms) FROM events" \
         "SELECT sum(duration_ms), uniq(user_id) FROM events" \
         "SELECT * FROM events FORMAT Null"; do
  ID=$(newid); chq "$q" query_id=$ID >/dev/null; echo "$q"; qlog $ID
done
```

예상 출력:

<!-- lab: expect -->
```text
SELECT count() FROM events
{"read_rows":1,"read_bytes":"16.00 B","result_rows":1,"ms":1,"memory":"5.08 MiB"}
SELECT sum(duration_ms) FROM events
{"read_rows":500000,"read_bytes":"1.91 MiB","result_rows":1,"ms":4,"memory":"5.19 MiB"}
SELECT sum(duration_ms), uniq(user_id) FROM events
{"read_rows":500000,"read_bytes":"3.81 MiB","result_rows":1,"ms":8,"memory":"5.92 MiB"}
SELECT * FROM events FORMAT Null
{"read_rows":500000,"read_bytes":"51.17 MiB","result_rows":500000,"ms":19,"memory":"18.50 MiB"}
```

열 하나(UInt32)는 1.91MiB, 둘이면 3.81MiB, 전체는 51MiB입니다. **`SELECT *`는 같은 행 수를 읽어도 27배 많이 읽습니다.** `count()`는 part의 행 수 메타데이터로 답해서 거의 읽지 않습니다.

### LAB 1-2. 열마다 실제 파일이 있다

```bash
P=$(chq "SELECT path FROM system.parts WHERE database='lab' AND table='events'
         AND active AND part_type='Wide' ORDER BY name LIMIT 1")
echo "$P"
docker compose -f databases/clickhouse/compose.yaml exec -T clickhouse ls "$P" | head -20

chq "SELECT name, part_type, rows, marks FROM system.parts
     WHERE database='lab' AND table='events' AND active ORDER BY name"
```

예상 출력:

<!-- lab: expect -->
```text
/var/lib/clickhouse/store/5f2/5f21d712-d8f4-4e2c-a19b-cc07b2c1c91a/202601_4_4_0/
checksums.txt
columns_substreams.txt
columns.txt
country.bin
country.cmrk2
country.dict.bin
country.dict.cmrk2
count.txt
default_compression_codec.txt
device.bin
device.cmrk2
device.dict.bin
device.dict.cmrk2
duration_ms.bin
duration_ms.cmrk2
event_date.bin
event_date.cmrk2
event_id.bin
event_id.cmrk2
event_time.bin
202601_4_4_0	Wide	86545	12
202602_6_6_0	Compact	77835	11
202603_3_3_0	Compact	85045	11
202604_2_2_0	Compact	83845	11
202605_5_5_0	Wide	86245	12
202606_1_1_0	Compact	80485	11
```

경로의 UUID는 환경마다 다릅니다. 10MiB를 넘은 part는 Wide(열마다 `.bin`), 나머지는 Compact(`data.bin` 하나)입니다. LowCardinality 열에는 `.dict.bin`(사전)이 따로 있고, Map은 `properties%2Ekeys.bin`·`properties%2Evalues.bin`으로 나뉩니다.

### LAB 1-3. 열별 압축 크기 비교

```bash
chq "SELECT name, type,
       formatReadableSize(data_compressed_bytes) AS on_disk,
       formatReadableSize(data_uncompressed_bytes) AS raw,
       round(data_uncompressed_bytes / data_compressed_bytes, 1) AS ratio
     FROM system.columns WHERE database='lab' AND table='events'
     ORDER BY data_compressed_bytes DESC"
```

예상 출력:

<!-- lab: expect -->
```text
event_id	UInt64	728.16 KiB	1.32 MiB	1.9
session_id	String	713.09 KiB	3.44 MiB	4.9
properties	Map(String, String)	689.88 KiB	11.21 MiB	16.6
event_time	DateTime(\'UTC\')	677.68 KiB	674.96 KiB	1
duration_ms	UInt32	508.36 KiB	674.96 KiB	1.3
user_id	UInt32	384.63 KiB	674.96 KiB	1.8
country	LowCardinality(String)	90.04 KiB	169.15 KiB	1.9
device	LowCardinality(String)	82.89 KiB	169.16 KiB	2
revenue	Decimal(12, 2)	27.00 KiB	60.94 KiB	2.3
event_date	Date	2.76 KiB	337.48 KiB	122.1
event_type	LowCardinality(String)	1.10 KiB	169.19 KiB	154
```

- `event_type`은 정렬 키 첫 열이라 같은 값이 길게 이어져 154배 압축됩니다.
- `event_time`은 무작위에 가까워 LZ4로 전혀 줄지 않습니다(ratio 1). LAB 1-5에서 압축 방식을 바꿔 봅니다.
- `properties`(Map)는 압축 전 11MiB로 가장 큽니다. 자주 거르는 키는 별도 열로 빼는 것이 좋습니다(LAB 1-6).

### LAB 1-4. 정확한 숫자와 시간대

```bash
# 0.10을 100만 번 더하기
chq "SELECT sum(toFloat64(x)) AS float_sum, sum(toDecimal64(x, 2)) AS decimal_sum
     FROM (SELECT '0.10' AS x FROM numbers(1000000))"
chq "SELECT 0.1 + 0.2 = 0.3, 0.1 + 0.2,
            toDecimal32(0.1, 2) + toDecimal32(0.2, 2) = toDecimal32(0.3, 2)"

# 정수 넘침과 안전한 변환
chq "SELECT toUInt8(255) + 1, toTypeName(toUInt8(255) + 1), toUInt8(300)"
chq "SELECT toUInt8OrNull('300'), toUInt8OrZero('abc')"

# 같은 순간, 다른 날짜
chq "SELECT toDateTime('2026-02-28 20:30:00', 'UTC') AS t, toDate(t) AS utc_day,
            toDate(t, 'Asia/Seoul') AS seoul_day, toTimeZone(t, 'Asia/Seoul') AS seoul_time"
chq "SELECT countIf(toDate(event_time) = '2026-01-01') AS utc_day,
            countIf(toDate(event_time, 'Asia/Seoul') = '2026-01-01') AS kst_day
     FROM events"
```

예상 출력:

<!-- lab: expect -->
```text
100000.00000000528	100000
0	0.30000000000000004	1
256	UInt16	44
\N	0
2026-02-28 20:30:00	2026-02-28	2026-03-01	2026-03-01 05:30:00
2820	1870
```

- Float 합계에 오차가 붙습니다. 금액은 `Decimal`로 저장합니다.
- `toUInt8(255) + 1`은 결과 타입을 `UInt16`으로 넓혀 256이 됩니다. 하지만 `toUInt8(300)`은 **에러 없이 44**(300 − 256)가 됩니다. 외부 문자열은 `OrNull`/`OrZero` 변환으로 받습니다.
- 같은 데이터인데 "1월 1일 이벤트 수"가 UTC 기준 2,820건, 서울 기준 1,870건입니다. 일별 집계는 **어느 시간대의 하루인지** 먼저 정합니다.

### LAB 1-5. String·LowCardinality·Nullable·CODEC 크기 비교

```bash
chq "CREATE TABLE l01.types (
  id UInt64,
  country_str String,
  country_lc LowCardinality(String),
  score_u32 UInt32,
  score_null Nullable(UInt32),
  ts DateTime,
  ts_delta DateTime CODEC(Delta, ZSTD(1)),
  ts_dd DateTime CODEC(DoubleDelta, LZ4),
  ts_zstd DateTime CODEC(ZSTD(3)),
  score_t64 UInt32 CODEC(T64, LZ4)
) ENGINE = MergeTree ORDER BY id"

chq "INSERT INTO l01.types SELECT number,
  arrayElement(['Korea','United States','Japan','Germany','Singapore'], number % 5 + 1) AS c, c,
  number % 1000, if(number % 10 = 0, NULL, number % 1000),
  toDateTime('2026-01-01 00:00:00') + number, toDateTime('2026-01-01 00:00:00') + number,
  toDateTime('2026-01-01 00:00:00') + number, toDateTime('2026-01-01 00:00:00') + number,
  number % 1000
FROM numbers(1000000)"

chq "SELECT name, type, compression_codec,
       formatReadableSize(data_compressed_bytes) AS on_disk,
       formatReadableSize(data_uncompressed_bytes) AS raw
     FROM system.columns WHERE database='l01' AND table='types' ORDER BY position"
```

예상 출력:

<!-- lab: expect -->
```text
id	UInt64		3.82 MiB	7.63 MiB
country_str	String		71.66 KiB	15.07 MiB
country_lc	LowCardinality(String)		5.40 KiB	978.54 KiB
score_u32	UInt32		257.89 KiB	3.81 MiB
score_null	Nullable(UInt32)		262.38 KiB	4.77 MiB
ts	DateTime		3.83 MiB	3.81 MiB
ts_delta	DateTime	CODEC(Delta(4), ZSTD(1))	4.36 KiB	3.81 MiB
ts_dd	DateTime	CODEC(DoubleDelta, LZ4)	4.72 KiB	3.81 MiB
ts_zstd	DateTime	CODEC(ZSTD(3))	2.53 MiB	3.81 MiB
score_t64	UInt32	CODEC(T64, LZ4)	110.28 KiB	3.81 MiB
```

- 1초씩 늘어나는 시각: 기본 LZ4는 3.83MiB, ZSTD만 써도 2.53MiB, **Delta+ZSTD는 4.36KiB**(약 900배)입니다. 차이(항상 1)만 남기 때문입니다.
- LowCardinality는 압축 전 크기부터 15MiB → 0.98MiB로 줄어듭니다(문자열 대신 1바이트 번호).
- Nullable은 압축 전 기준 행마다 1바이트(NULL 표시 열)가 더 붙습니다(3.81 → 4.77MiB).

같은 테이블에서 읽는 양도 비교합니다.

```bash
for c in country_str country_lc; do
  ID=$(newid); chq "SELECT $c, count() FROM l01.types GROUP BY $c FORMAT Null" query_id=$ID; echo $c; qlog $ID
done
chq "SELECT count(score_null), count(), avg(score_null), avg(coalesce(score_null, 0)) FROM l01.types"
```

예상 출력:

<!-- lab: expect -->
```text
country_str
{"read_rows":1000000,"read_bytes":"10.30 MiB","result_rows":5,"ms":4,"memory":"6.00 MiB"}
country_lc
{"read_rows":1000000,"read_bytes":"976.56 KiB","result_rows":5,"ms":3,"memory":"1.75 MiB"}
900000	1000000	500	450
```

LowCardinality로 GROUP BY하면 읽는 양이 10분의 1, 메모리도 크게 줄어듭니다. `avg(score_null)`은 NULL을 빼고 평균을 내므로 500, NULL을 0으로 치면 450입니다. **NULL을 허용하면 집계 정답의 정의가 바뀝니다.**

### LAB 1-6. Map에서 키 하나만 꺼내도 맵 전체를 읽는다

```bash
chq "SELECT properties['campaign'] AS campaign, count() FROM events GROUP BY campaign ORDER BY campaign"
ID=$(newid); chq "SELECT properties['campaign'], count() FROM events GROUP BY 1 FORMAT Null" query_id=$ID; qlog $ID
ID=$(newid); chq "SELECT country, count() FROM events GROUP BY 1 FORMAT Null" query_id=$ID; qlog $ID
```

예상 출력:

<!-- lab: expect -->
```text
email	125665
organic	126065
search	124615
social	123655
{"read_rows":500000,"read_bytes":"32.43 MiB","result_rows":4,"ms":12,"memory":"17.97 MiB"}
{"read_rows":500000,"read_bytes":"488.73 KiB","result_rows":5,"ms":21,"memory":"2.51 MiB"}
```

키 하나(`campaign`)를 보려고 Map의 키 배열과 값 배열을 모두 읽어 32MiB가 됩니다. 같은 GROUP BY를 LowCardinality 열(`country`)로 하면 489KiB로, 약 66분의 1입니다. 자주 쓰는 키는 `campaign LowCardinality(String)`처럼 별도 열로 둡니다.

### 정리

```bash
chq "DROP DATABASE IF EXISTS l01"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| `toUInt8(300)` 같은 변환은 넘쳐도 에러가 없음 | 값이 조용히 바뀜(300 → 44) | 외부 입력은 `toXxxOrNull`, 범위가 넉넉한 타입 사용 |
| Float 합계는 근삿값 | 금액 합계 끝자리가 틀림 | 금액·수량은 `Decimal` 또는 최소 단위 정수(원, 센트) |
| `toDate(DateTime)`은 열의 시간대(없으면 서버 시간대) 기준 | 일별 집계가 지역마다 다름 | 열을 `DateTime('UTC')`로 고정하고 보고서 쪽에서 `toDate(t, 'Asia/Seoul')` |
| LowCardinality는 종류가 많으면 이득이 사라짐 | 사전이 커져 오히려 느려질 수 있음 | 종류가 수만 개 이하인 열(국가, 상태, 기기)에만 사용 |
| Nullable은 별도 NULL 열과 분기 비용 | 크기·속도 손해, 집계 결과 정의가 바뀜 | 정말 "값 없음"을 구분해야 할 때만. 아니면 기본값(0, '') |
| Nullable 열은 정렬 키에 쓸 수 없음(기본 설정) | `ORDER BY`에 넣으면 `Code: 44 ... allow_nullable_key is disabled` 에러 | 정렬 키 열은 기본값으로 대체 |
| Map 키 접근은 맵 전체를 읽음 | 키 하나 조회도 큰 I/O | 자주 거르는 키는 별도 열로 |
| CODEC은 이후 쓰는 데이터부터 적용 | `ALTER ... MODIFY COLUMN ... CODEC` 후에도 기존 part는 그대로 | merge가 일어나거나 `OPTIMIZE ... FINAL` 후에 크기 비교 |
| Delta·DoubleDelta는 값이 고르게 변할 때만 효과 | 무작위 값에선 이득 없음 | 시간·카운터 같은 증가 열에 사용하고 `system.columns`로 확인 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 단순한 쿼리인데 `read_bytes`가 큼 | `SELECT *`나 Map·긴 String 열을 읽는지, `qlog`로 read_bytes 확인 |
| 합계 끝자리가 맞지 않음 | 열 타입이 Float인지 (`toTypeName`) |
| 일별 건수가 다른 시스템과 다름 | 시간대: `timezone()`, 열 정의의 `DateTime('...')`, `toDate`의 두 번째 인자 |
| 숫자가 이상하게 작아짐 | 좁은 타입으로 변환하며 넘침. `toXxxOrNull`로 다시 변환해 NULL이 나오는지 |
| 디스크 사용량이 예상보다 큼 | `system.columns`의 `data_compressed_bytes` 상위 열, ratio가 1에 가까운 열의 CODEC |

## 8. 더 보기

- [자료형 목록](https://clickhouse.com/docs/sql-reference/data-types)
- [LowCardinality](https://clickhouse.com/docs/sql-reference/data-types/lowcardinality)
- [Decimal](https://clickhouse.com/docs/sql-reference/data-types/decimal)
- [압축 코덱 (CREATE TABLE의 CODEC)](https://clickhouse.com/docs/sql-reference/statements/create/table)
- [system.columns](https://clickhouse.com/docs/operations/system-tables/columns)
- [Wide·Compact part 형식](https://clickhouse.com/docs/engines/table-engines/mergetree-family/mergetree)

## 확인 문제

1. `SELECT user_id, revenue FROM events`와 `SELECT * FROM events`는 같은 50만 행을 읽습니다. 왜 실행 비용이 크게 다른가요?
2. 1초 간격으로 쌓이는 센서 시각 열에 어떤 CODEC을 쓰면 좋을까요? 근거가 되는 숫자는?
3. 국가 코드 열을 `Nullable(String)`으로 만들었습니다. 바꾸면 좋은 정의와 그 이유는?

<details><summary>답 보기</summary>

1. 열마다 따로 저장하므로 쓴 열의 파일만 읽습니다. LAB 1-1에서 열 하나는 1.91MiB, 전체는 51MiB였습니다.
2. `CODEC(Delta, ZSTD(1))` 또는 `CODEC(DoubleDelta, LZ4)`. LAB 1-5에서 기본 3.83MiB가 4KiB대로 줄었습니다.
3. `LowCardinality(String)`에 기본값 `''`. 종류가 적어 사전 압축 이득이 크고, NULL 표시 열과 NULL 처리 분기가 사라지며, 정렬 키에도 넣을 수 있습니다.

</details>

---

[← 00 한눈에 보기와 첫 쿼리](00-overview-first-query.md) · [학습 순서](../learning-path.md) · [다음: 02 MergeTree part·granule·정렬 키 →](02-mergetree-parts-index.md)
