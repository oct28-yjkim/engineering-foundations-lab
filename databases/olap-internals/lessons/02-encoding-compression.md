# 02. 인코딩·압축 — 덜 저장하고, 압축된 채로 계산하기

[학습 순서](../learning-path.md) · [← 01 저장 레이아웃](01-storage-layout.md) · [다음: 03 실행 모델 →](03-execution-models.md)

[용어 사전](../glossary.md#02-인코딩압축) · 원 강의 [#02 Data Formats & Encoding I](https://www.youtube.com/watch?v=1hdynBJo3ew) 후반, [#03 Data Formats & Encoding II](https://www.youtube.com/watch?v=h3EOs7GH7hM) (82분) · 필수 논문 [FastLanes (VLDB 2023)](https://15721.courses.cs.cmu.edu/spring2024/papers/03-data2/p2132-afroozeh.pdf)

같은 값이 연속되면 값과 반복 횟수만 적어 크기를 줄일 수 있습니다. 그런데 값을 다시 읽을 때는 앞부분부터 풀어야 할 수도 있습니다. **인코딩** 방식에 따라 저장 공간과 여러 값을 동시에 복원하는 속도가 어떻게 달라지는지 봅니다.

이 강의를 마치면:

- 열의 모양(정렬됨, 고유값 적음, 자동 증가, 무작위)을 보고 가장 작은 인코딩을 고릅니다.
- DuckDB·ClickHouse가 실제로 고른 압축 방식을 확인하고, ClickHouse codec을 바꿔 크기 차이를 잽니다.
- 중첩(JSON류) 데이터를 열로 쪼개는 Dremel의 repetition/definition level을 손으로 따라갑니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Dictionary | 지역번호 표 | 고유값 목록을 두고 값 대신 작은 정수 코드를 저장 |
| RLE (Run-Length) | "빨강 ×7, 파랑 ×3" | 같은 값이 연달아 나오면 값 하나와 반복 횟수만 저장하는 방식 |
| Bit packing | 0~5만 쓰면 3비트면 충분 | 값 범위에 필요한 비트 수만 써서 빽빽하게 |
| FOR (Frame of Reference) | 기준 키 + 차이 | 묶음 최솟값을 기준으로 (값 − 기준)만 bit packing |
| Delta | 어제보다 +1 | 앞 값과의 차이를 저장. 자동 증가 키에 최고 |
| PFOR (Patched FOR) | 예외만 따로 메모 | 이상치가 비트 수를 키우지 않게 별도 저장 |
| FSST | 자주 나오는 낱말 약어 | 문자열 안의 자주 나오는 1~8바이트 조각에 코드 |
| 블록 압축 | 짐 전체를 진공 포장 | 인코딩 결과에 zstd·LZ4·Snappy를 한 번 더 |
| Repetition level | "몇 번째 칸에서 반복이 시작됐나" | 중첩 배열에서 새 레코드인지, 같은 레코드 안의 반복인지 |
| Definition level | "경로가 몇 단계까지 실제로 있나" | 중간에 NULL이 있으면 그 깊이까지만 정의됨 |

## 2. 구조: 인코딩 계층

**그림 2-1. 논리 구조: 인코딩 계층**

```mermaid
flowchart LR
    V["원본 열 값"] --> E1["1단계 가벼운 인코딩<br/>dictionary / RLE / FOR / delta"]
    E1 --> E2["2단계 bit packing<br/>(코드를 필요한 비트로)"]
    E2 --> E3["3단계 (선택) 블록 압축<br/>zstd / LZ4 / Snappy"]
    E3 --> P["page"]
    E1 -. "BtrBlocks: 결과에 다시<br/>인코딩을 재귀 적용(깊이 3)" .-> E1
```

**그림 2-2. 물리 구조: Parquet column chunk 안 page 배치**

```mermaid
flowchart TB
    subgraph CC["column chunk: city"]
        DP["dictionary page<br/>고유값 목록 (서울, 부산, …)"]
        P1["data page 1"]
        P2["data page 2"]
    end
    subgraph PG["data page 1 내부"]
        H["page header<br/>값 수 · 인코딩 · 크기"]
        DL["definition level<br/>null 표시"]
        V["값: 사전 번호를<br/>RLE·bit packing으로"]
    end
    P1 -.-> PG
    DP -. "번호 → 실제 값" .-> V
    BC["(선택) page마다 zstd·Snappy 압축"] -.-> PG
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class DP,P1,P2,H,DL,V store
    class BC ctrl
```

| 계층 | 장점 | 비용 |
| --- | --- | --- |
| 가벼운 인코딩 | 압축된 채로 비교·집계 가능(dictionary 코드끼리 비교 등) | 데이터 모양에 맞는 걸 골라야 함 |
| bit packing | SIMD로 수십 개씩 풀기 쉬움 | 이상치 하나가 비트 수를 키움(→ PFOR) |
| 블록 압축 | 범용, 추가로 2~5배 | 읽을 때 통째로 풀어야 함, CPU 사용. 빠른 디스크·네트워크에선 손해일 수 있음 |

## 3. 동작 흐름: 인코딩을 고르는 방법

**그림 2-3. 동작 흐름: 인코딩을 고르는 방법**

```mermaid
sequenceDiagram
    autonumber
    participant W as 파일 작성기
    participant S as 샘플러
    W->>S: 열 묶음(예: 64K 값)에서 샘플 추출
    S->>S: 후보 인코딩 각각으로 샘플을 압축해 크기 측정
    S-->>W: 가장 작은 후보 (BtrBlocks)
    Note over W: ORC: RLE → delta → bit packing/FOR 순서로 탐욕 선택<br/>Parquet: dictionary 우선, RLE는 8회 이상 반복일 때만
    W->>W: 선택한 인코딩 적용, 결과(코드 열)에도 재귀적으로 시도
    W->>W: page에 인코딩 종류 기록 → 읽는 쪽은 page마다 분기
```

강의가 짚은 함정: ORC는 dictionary 인코딩 방식이 넷이라 **읽을 때마다 "이 묶음은 어떻게 인코딩됐지?" 분기**가 생기고, RLE를 3회 반복부터 공격적으로 써서 SIMD로 풀기 어렵습니다. 필수 논문 실측에서는 bit packing 위주인 Parquet 쪽이 대체로 빨랐습니다.

## 4. 기능 한눈에: 인코딩 기법과 최신 연구

| 기법·연구 | 핵심 | 어디서 쓰나 |
| --- | --- | --- |
| Dictionary | 가장 흔하고 이득이 큼 | Parquet(모든 타입), ORC(문자열), DuckDB, ClickHouse `LowCardinality` |
| RLE | 정렬된 열에 강함 | Parquet(8회 이상), DuckDB `RLE`, ClickHouse 정렬 키 열 |
| FOR / delta | 숫자·날짜·ID | ClickHouse `Delta`·`DoubleDelta`·`T64`, Redshift `AZ64` |
| Pseudodecimal / ALP | 소수(float)를 정수 + 10의 지수로 | BtrBlocks(pseudodecimal), DuckDB `ALP` |
| FSST | 문자열 부분 압축, 한 값만 따로 풀 수 있음 | DuckDB `DICT_FSST`, BtrBlocks |
| Roaring bitmap | 구간별로 dense면 비트맵, sparse면 정렬 배열 | NULL 표시, 비트맵 인덱스(Pilosa/FeatureBase) |
| BtrBlocks (TUM, 2023) | 샘플로 후보를 시험, 인코딩을 재귀 적용 | 연구용 파일 형식, delta는 일부러 뺌 |
| FastLanes (CWI, 2023) | 1024비트 가상 SIMD 레지스터를 가정하고 값을 **뒤섞어** 저장 → delta·RLE도 SIMD로 풀림, 초당 1000억 개 정수 | 연구(당시 이렇게 저장하는 오픈소스 시스템 없음) |
| Bit slicing / BitWeaving | 비트 위치별로 따로 저장, SUM = Σ popcount × 2^i | Quickstep(Patel, 2013), 비트맵 인덱스 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　정렬한 열과 섞은 열 → 인코딩별 저장 크기

1. **Skydive에 요청** “이 실습에서 ‘정렬한 열과 섞은 열’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. 열 모양별로 가장 작은 인코딩 (축소판)’입니다.
3. **결과 확인** **인코딩별 저장 크기**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 이미 날짜 순으로 정렬된 열과 섞인 열에서 RLE 효과가 다른 이유는?

실행기 계획 · 실행 후 직접 확인 7 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/olap-internals/labs/env.sh
```

### LAB 2-1. 열 모양별로 가장 작은 인코딩 (축소판)

```bash
olap encode
```

| 열 모양 | 가장 작음 | 원본 대비 | 왜 |
| --- | --- | --- | --- |
| sorted_dates (날짜 순) | RLE | 1.1% | 고유값 731개가 각각 한 번씩 길게 이어짐 |
| low_card (값 3종, 섞임) | bit packing / dictionary | 3.1% | 2비트면 충분. 섞여 있어 RLE는 51%로 오히려 손해 |
| ids (자동 증가) | delta | 1.6% | 차이가 늘 1. dictionary는 127%로 원본보다 커짐 |
| random (0~99,999) | bit packing | 26.6% | 17비트면 충분. 반복이 없어 RLE·dictionary 무의미 |

"만능 인코딩은 없다"가 결론입니다. 그래서 엔진은 열·묶음마다 따로 고릅니다.

### LAB 2-2. DuckDB가 실제로 고른 압축

```bash
dq "SELECT column_name, compression, count(*) AS segments
    FROM pragma_storage_info('sales')
    WHERE segment_type <> 'VALIDITY'
    GROUP BY ALL ORDER BY column_name"
```

| 열 | DuckDB 선택 | 해석 |
| --- | --- | --- |
| sale_date | RLE | 날짜 순 정렬 → LAB 2-1의 sorted_dates와 같음 |
| sale_id, store_id, product_id, qty | BitPacking | DuckDB의 BitPacking은 FOR·delta 모드를 함께 씀 |
| price | ALP | 소수를 정수 + 지수로(BtrBlocks의 pseudodecimal과 같은 계열) |
| status, url | DICT_FSST | dictionary + FSST 문자열 조각 압축 |

### LAB 2-3. ClickHouse codec을 바꿔 크기 재기

```bash
chq "DROP TABLE IF EXISTS sales_codec"
chq "CREATE TABLE sales_codec (
  sale_id   Int64          CODEC(Delta, ZSTD(1)),
  sale_date Date32         CODEC(DoubleDelta, LZ4),
  qty       UInt8          CODEC(T64, LZ4),
  price     Float64        CODEC(Gorilla, LZ4),
  price_dec Decimal(9, 2)  CODEC(T64, ZSTD(1)),
  status    LowCardinality(String),
  url       String         CODEC(ZSTD(3))
) ENGINE = MergeTree ORDER BY sale_date"
chq "INSERT INTO sales_codec SELECT sale_id, sale_date, qty, price, price, status, url FROM sales"
chq "OPTIMIZE TABLE sales_codec FINAL"
chq "OPTIMIZE TABLE sales FINAL"
chq "SELECT table, name, formatReadableSize(data_compressed_bytes) AS size,
            round(data_uncompressed_bytes / data_compressed_bytes, 1) AS ratio, compression_codec
     FROM system.columns
     WHERE database = 'lab' AND table IN ('sales', 'sales_codec')
       AND name IN ('sale_id', 'sale_date', 'qty', 'price', 'price_dec', 'status', 'url')
     ORDER BY name, table FORMAT PrettyCompactNoEscapes"
```

| 열 | 기본(LZ4) | 바꾼 codec | 무엇을 배우나 |
| --- | --- | --- | --- |
| sale_id | 19.2 MiB | Delta+ZSTD 7.3 MiB | 자동 증가 키엔 delta |
| sale_date | 91 KiB | DoubleDelta 26 KiB | 일정 간격으로 증가하는 값엔 delta의 delta |
| qty | 11.5 MiB (Int32) | UInt8+T64 1.8 MiB | 타입 폭부터 줄이는 게 먼저(T64는 bit packing 계열) |
| price | 21.0 MiB | Gorilla 33.5 MiB | **역효과**: Gorilla는 천천히 변하는 시계열용. 무작위 가격엔 맞지 않음 |
| price_dec | (없음) | Decimal+T64 10.2 MiB | 소수를 정수로 저장하면 정수 인코딩이 통함(pseudodecimal과 같은 생각) |
| status | 3.1 MiB | LowCardinality 1.0 MiB | dictionary |
| url | 27.5 MiB | ZSTD(3) 13.5 MiB | 범용 블록 압축이 문자열엔 여전히 강함 |

codec을 잘못 고르면 더 커집니다(price). 데이터 모양을 보고 고르고, 반드시 재서 확인합니다.

### LAB 2-4. Parquet의 인코딩과 블록 압축

```bash
dq "SELECT path_in_schema, any_value(encodings) AS enc,
           sum(total_compressed_size) AS compressed, sum(total_uncompressed_size) AS raw
    FROM parquet_metadata('data/sales.parquet') GROUP BY 1 ORDER BY compressed DESC"
```

price·sale_id는 `PLAIN`(dictionary가 커서 포기)이고, 나머지는 `PLAIN_DICTIONARY`입니다. product_id·store_id는 compressed가 raw와 거의 같습니다. dictionary 코드가 이미 빽빽해서 Snappy가 더 줄일 게 없다는 뜻입니다. 강의의 "블록 압축은 생각보다 이득이 작다"를 숫자로 본 것입니다.

### LAB 2-5. Dremel shredding 손으로 따라가기

```bash
olap shred
```

`tags` 열의 `(db, r=0, d=1)`, `(olap, r=1, d=1)`은 "첫 레코드의 tags 첫 값, 같은 레코드 안 두 번째 값"이고, `(None, r=0, d=0)`은 "두 번째 레코드는 tags가 비어 있음"입니다. `owner.name`의 d=0(owner 자체가 NULL)과 d=1(owner는 있는데 name이 NULL)을 구분할 수 있습니다. 이 두 정수 열만 있으면 다른 열을 보지 않고도 원래 구조를 되살릴 수 있고, 정수 열이라 RLE·bit packing이 잘 먹힙니다.

### LAB 2-6. bit slicing으로 합계와 비교

```bash
olap bitslice
```

12개 비트 슬라이스에 popcount만 해서 합계를 구하고, `v < 2048`도 슬라이스끼리의 AND/OR로 계산합니다. 값을 하나도 "복원"하지 않고 답을 냅니다.

## 6. 제약사항

| 제약 | 무슨 일이 생기나 | 대비 |
| --- | --- | --- |
| RLE·delta는 앞 값에 의존 | SIMD로 병렬 디코딩이 어려움 | 정렬 키 열에만, 또는 FastLanes식 재배치 |
| dictionary가 너무 크면 | 고유값이 많은 열은 오히려 커짐(LAB 2-1 ids 127%) | Parquet은 dictionary 크기 한도를 넘으면 PLAIN으로 전환 |
| 인코딩 종류가 많을수록 | 읽을 때 분기·코드 경로가 늘어남(ORC의 교훈) | 소수의 잘 최적화된 인코딩 |
| 블록 압축 | 일부만 읽어도 블록 전체를 풀어야 함 | 빠른 저장소면 LZ4 정도로 가볍게, 아카이브는 zstd |
| shredding 재조립 | 원래 문서로 되돌리는 건 비쌈 | 필터·집계는 열 그대로, 재조립은 마지막에 필요한 행만 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| ClickHouse 테이블이 예상보다 큼 | `system.columns`의 열별 ratio, 타입 폭(Int64를 UInt8로 줄일 수 있나) |
| 문자열 열 GROUP BY가 느림 | 고유값 수, `LowCardinality` 적용 여부 |
| Parquet이 CSV보다 별로 안 작음 | 정렬 여부, 고유값이 많은 열의 `encodings`가 PLAIN인지 |

## 확인 문제

1. 이미 날짜 순으로 정렬된 열과 섞인 열에서 RLE 효과가 다른 이유는?
2. 자동 증가 ID 열에 dictionary 인코딩을 쓰면 왜 원본보다 커지나요?
3. FastLanes가 "데이터를 뒤섞어 저장"하면서 얻는 것과 잃는 것은?
4. LAB 2-3에서 Gorilla codec이 price를 더 크게 만든 이유를 추측해 보세요.

<details><summary>답</summary>

1. RLE는 "같은 값이 연속되는 길이"에 비례해 줄어듭니다. 정렬된 열은 같은 날짜가 수천 개씩 연속되지만, 섞이면 연속 길이가 1~2라 (값, 반복 수) 쌍이 원본보다 커집니다.
2. 고유값이 행 수만큼 있어서 dictionary 자체가 원본과 같은 크기이고, 여기에 코드 열이 추가로 붙기 때문입니다.
3. 얻는 것: delta·RLE처럼 앞 값에 의존하는 인코딩도 SIMD 레인 전체로 동시에 풀 수 있어 디코딩이 매우 빨라집니다. 잃는 것: 저장 순서가 논리 순서와 달라 구현이 복잡하고, 경우에 따라 저장 크기가 약간 커집니다.
4. Gorilla는 연속된 두 값의 XOR가 0에 가까울 때(천천히 변하는 센서 값) 작아지는 방식입니다. 무작위 가격은 이웃 값의 비트가 크게 달라 XOR 결과가 커서 오히려 메타데이터만 더해집니다.

</details>
