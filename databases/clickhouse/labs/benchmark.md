# ClickHouse 벤치마크 재현 LAB — SSB 13쿼리와 ClickBench식 측정

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 데이터 규모와 쿼리 유형 → 쿼리별 읽은 양과 실행 시간

1. **Skydive에 요청** “이 문서에서 ‘데이터 규모와 쿼리 유형’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 작은 데이터로 정답을 먼저 확인하세요. 같은 환경에서 조건 하나만 바꿔 여러 번 측정하고 단위와 반복 범위를 적으세요.
3. **결과 확인** **쿼리별 읽은 양과 실행 시간**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[ClickHouse 코스](../README.md) · [벤치마크 지도](../../benchmarks/README.md) · [결과 읽는 법과 함정](../../benchmarks/reading-results.md) · [공식 SSB 예제](https://clickhouse.com/docs/getting-started/example-datasets/star-schema) · [ClickBench](https://github.com/ClickHouse/ClickBench)

**한 줄 요약:** 분석 DB의 대표 공개 벤치마크는 ClickBench(평탄 테이블 43쿼리)와 SSB(별 스키마 13쿼리)입니다. 이 LAB은 ClickHouse 공식 문서의 **SSB `lineorder_flat` 테이블과 13개 쿼리**를 그대로 쓰고, ClickBench 규칙(쿼리마다 3회, 1회차 cold, 2·3회차 hot)으로 잽니다. 그다음 스케일 팩터와 스레드 수를 바꿔 **읽은 행 수**와 시간의 관계를 봅니다.

이 LAB을 마치면:

- SSB 쿼리 13개가 어떤 조건으로 데이터를 좁히는지 설명합니다.
- `system.query_log`에서 서버 측 시간과 읽은 행 수를 꺼내 cold/hot을 비교합니다.
- SF1 → SF10에서 시간이 읽은 행 수에 비례해 느는 것, 정렬 키가 읽을 범위를 줄이는 것을 확인합니다.
- 내 결과의 "cold"가 진짜 cold인지 판단합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| SSB | TPC-H를 별 모양으로 다시 그린 시험 | 사실 테이블 `lineorder` + 차원(고객·공급자·부품·날짜). 쿼리 13개를 4묶음(flight)으로 |
| `lineorder_flat` | 표 5장을 미리 붙여 한 장으로 | 조인을 미리 펼친 비정규화 테이블. ClickHouse 공식 SSB 예제의 방식 |
| SF1 | 문제지 1권 | `lineorder` 600만 행 |
| cold / hot | 첫 실행 / 반복 실행 | ClickBench는 3회 실행 중 1회차를 cold, 2·3회차를 hot으로 봄 |
| `read_rows` | 실제로 펼쳐 본 줄 수 | 정렬 키·인덱스로 건너뛰고 남은, 실제로 읽은 행 수 |

## 2. 데이터와 쿼리

**데이터:** 공식 SSB는 C로 된 `ssb-dbgen`이 만듭니다. 이 LAB은 같은 테이블 구조에 **SQL 생성기**([generate.sql](ssb/generate.sql))로 데이터를 넣습니다. 값의 범위와 이름 규칙(지역 5개·국가 25개·도시 250개, `MFGR#12` 같은 카테고리, `MFGR#2221` 같은 브랜드, `UNITED KI1` 같은 도시)은 SSB 명세를 따르므로 공식 쿼리 13개가 그대로 동작합니다. 값의 분포(균등 난수)는 dbgen과 다르므로 **결과 숫자와 선택도는 공식 SSB와 같지 않습니다.**

| 묶음 | 쿼리 | 조건의 성격 |
| --- | --- | --- |
| Q1.x | 1.1~1.3 | 날짜(1년 → 1달 → 1주) + 할인·수량 범위. 정렬 키(날짜)로 읽을 범위가 줄어듦 |
| Q2.x | 2.1~2.3 | 부품 카테고리·브랜드 + 공급자 지역. 날짜 조건이 없어 전체를 읽음 |
| Q3.x | 3.1~3.4 | 고객·공급자의 지역 → 국가 → 도시. 3.4만 한 달 조건 |
| Q4.x | 4.1~4.3 | 이익(수익 − 원가) 집계, 지역·제조사·연도 조합 |

[queries.tsv](ssb/queries.tsv)는 ClickHouse 문서의 `lineorder_flat`용 쿼리를 한 줄에 하나씩 담았고, [run.sh](ssb/run.sh)가 쿼리마다 ClickHouse 캐시를 비우고 3회 실행한 뒤 `system.query_log`에서 시간과 읽은 행 수를 꺼냅니다.

**그림 0-1. 논리 구조: SSB 데이터 생성·쿼리 실행·측정 경로**

```mermaid
flowchart LR
    G["generate.sql<br/>numbers(6e6 × SF)"] --> T[("lineorder_flat<br/>ORDER BY (LO_ORDERDATE, LO_ORDERKEY)")]
    Q["queries.tsv<br/>13개"] --> R["run.sh<br/>캐시 비움 → 3회 실행"]
    R --> T
    R --> L["system.query_log<br/>query_duration_ms · read_rows"]
```

## 3. LAB

### LAB 1. 준비와 SF1 데이터 생성

```bash
docker compose -f databases/clickhouse/compose.yaml up -d --wait
source databases/clickhouse/labs/env.sh
chq "SELECT version()"
chq "DROP TABLE IF EXISTS lineorder_flat"
chq "$(cat databases/clickhouse/labs/ssb/schema.sql)"
time chq "$(grep -v '^--' databases/clickhouse/labs/ssb/generate.sql)" param_sf=1
chq "SELECT count(), formatReadableSize(sum(data_compressed_bytes)), formatReadableSize(sum(data_uncompressed_bytes))
     FROM system.parts WHERE table = 'lineorder_flat' AND active"
```

예상 출력(26.8.56.12):

```text
26.8.56.12
real	0m1.553s
6	151.44 MiB	171.85 MiB
```

600만 행이 1.5초에 들어갔고 part 6개로 저장됐습니다. 난수 데이터라 압축이 거의 안 됩니다(실제 SSB·로그 데이터는 훨씬 잘 줄어듦). 압축과 인코딩은 [OLAP 02 인코딩·압축](../../olap-internals/lessons/02-encoding-compression.md)에서 다룹니다.

### LAB 2. SSB 13쿼리 실행 (SF1)

```bash
bash databases/clickhouse/labs/ssb/run.sh
```

예상 출력(4 vCPU, 단위 ms):

```text
query   cold_ms   hot1_ms   hot2_ms    read_rows
Q1.1          9         7         7       868352
Q1.2         34         6         5        81920
Q1.3          7         5         3        32768
Q2.1         24        19        21      6000000
Q2.2         36        20        20      6000000
Q2.3         17        17        14      6000000
Q3.1         20        23        24      5144576
Q3.2         17        16        15      5144576
Q3.3         17        14        17      5144576
Q3.4          6         4         5        81920
Q4.1         27        29        25      6000000
Q4.2         40        19        17      1715584
Q4.3         12        12        11      1715584
```

읽는 법:

- **Q1.x·Q3.4는 전체의 1~15%만 읽었습니다.** 테이블이 날짜 순으로 정렬돼 있어서 날짜 조건이 있으면 sparse index가 granule(8,192행 단위)을 건너뜁니다. 81,920 = 10 granule. 원리는 [02 MergeTree·part·인덱스](../lessons/02-mergetree-parts-index.md).
- **Q2.x·Q4.1은 600만 행 전체를 읽었습니다.** 날짜 조건이 없으니 건너뛸 수 없습니다. 이 쿼리들의 시간이 데이터 크기에 비례합니다.
- **Q3.1~3.3은 514만 행**: `year <= 1997` 조건으로 1998년만 건너뜁니다.
- **cold와 hot의 차이가 작습니다.** 다음 LAB에서 이유를 봅니다.

### LAB 3. "cold"는 정말 cold인가

`run.sh`는 1회차 전에 `SYSTEM DROP MARK CACHE`, `DROP UNCOMPRESSED CACHE`, `DROP QUERY CONDITION CACHE`로 **ClickHouse의 캐시만** 비웁니다. 데이터 파일은 여전히 **OS 페이지 캐시**에 있으므로 디스크를 읽지 않습니다. ClickBench 규칙에서 진짜 cold는 DB 재시작 + OS 페이지 캐시 비우기입니다.

리눅스 호스트(WSL2 포함)에서 root 권한이 있다면 진짜 cold를 만들 수 있습니다.

```bash
docker compose -f databases/clickhouse/compose.yaml restart clickhouse
sync && echo 3 | sudo tee /proc/sys/vm/drop_caches >/dev/null
until curl -s --noproxy '*' http://127.0.0.1:8123/ping | grep -q Ok; do sleep 1; done
bash databases/clickhouse/labs/ssb/run.sh | head -6
```

이 저장소 작성 환경(컨테이너)에서는 `drop_caches` 권한이 없어 이 단계를 실행하지 못했습니다. 내 결과를 기록할 때 "cold = CH 캐시만 비움"인지 "OS 캐시까지 비움"인지 적습니다.

### LAB 4. 스레드 수 바꾸기

```bash
bash databases/clickhouse/labs/ssb/run.sh max_threads=1 | head -5
```

```text
query   cold_ms   hot1_ms   hot2_ms    read_rows
Q1.1         12        10        13       868352
Q1.2          4         5         4        81920
Q1.3          6         5         4        32768
Q2.1         45        41        42      6000000
```

전체를 읽는 Q2.1은 1스레드에서 약 2배 느려졌고, 조금만 읽는 Q1.x는 거의 같습니다. 병렬화의 이득은 **읽을 양이 많을 때** 나타납니다. 파이프라인 병렬 실행은 [03 쿼리 실행](../lessons/03-query-execution.md)과 [OLAP 06 스케줄링](../../olap-internals/lessons/06-scheduling.md).

### LAB 5. 스케일 팩터 10배

```bash
chq "TRUNCATE TABLE lineorder_flat"
time chq "$(grep -v '^--' databases/clickhouse/labs/ssb/generate.sql)" param_sf=10
chq "SELECT count(), formatReadableSize(sum(data_compressed_bytes)) FROM system.parts WHERE table='lineorder_flat' AND active"
bash databases/clickhouse/labs/ssb/run.sh
```

예상 출력:

```text
real	0m15.958s
20	1.48 GiB
query   cold_ms   hot1_ms   hot2_ms    read_rows
Q1.1         56        57        72      8691712
Q1.2         20        13        14       917504
Q1.3         16        13        10       491520
Q2.1        199       243       244     60000000
Q2.2        168       135       158     60000000
Q2.3        117       125       123     60000000
Q3.1        184       179       153     51486720
Q3.2        112       128       125     51486720
Q3.3        151        73        75     51486720
Q3.4          9         7         6       802816
Q4.1        177       179       162     60000000
Q4.2         72        85        66     17155840
Q4.3         55        56        53     17155840
```

| 쿼리 | SF1 hot | SF10 hot | 읽은 행 비율 |
| --- | --- | --- | --- |
| Q2.1 | 19ms | 243ms | 10배 |
| Q4.1 | 25ms | 162ms | 10배 |
| Q1.2 | 5ms | 13ms | 11배 |

전체를 읽는 쿼리는 시간이 대략 10배 늘었고, 작은 범위만 읽는 쿼리는 고정 비용이 커서 덜 늘었습니다. 1.48GiB는 여전히 메모리 안이므로 디스크 대역폭은 측정되지 않았습니다. [함정 2: 스케일 팩터](../../benchmarks/reading-results.md#함정-2-데이터가-메모리에-다-들어간다-스케일-팩터)

### LAB 6. DuckDB와 같은 데이터로 비교하기 (선택)

같은 데이터를 Parquet으로 내보내면 [DuckDB 벤치마크 LAB](../../duckdb/labs/benchmark.md)에서 같은 13쿼리를 돌릴 수 있습니다.

```bash
chq "TRUNCATE TABLE lineorder_flat"
chq "$(grep -v '^--' databases/clickhouse/labs/ssb/generate.sql)" param_sf=1
mkdir -p ~/bench && chq "SELECT * FROM lineorder_flat FORMAT Parquet" > ~/bench/lineorder_flat.parquet
ls -la ~/bench/lineorder_flat.parquet
chq "$(sed -n 1p databases/clickhouse/labs/ssb/queries.tsv | cut -f2)"
```

```text
-rw-r--r-- 1 user user 119479610 ... lineorder_flat.parquet
4038949647
```

마지막 줄(Q1.1 결과)을 DuckDB 결과와 비교해 **두 엔진이 같은 답을 냈는지** 먼저 확인합니다. 속도 비교는 그다음입니다.

### LAB 7. 정리

```bash
chq "DROP TABLE lineorder_flat"
```

## 4. 공식 경로

이 저장소 작성 환경에서는 외부 코드 빌드와 데이터 호스트 접속이 막혀 **실행하지 않았습니다.**

**공식 SSB 데이터(ssb-dbgen):** [ClickHouse SSB 문서](https://clickhouse.com/docs/getting-started/example-datasets/star-schema)의 순서대로 `ssb-dbgen`을 빌드하고 `customer`·`lineorder`·`part`·`supplier` 테이블을 만든 뒤 `lineorder_flat`을 조인으로 채웁니다. 그 뒤 이 LAB의 `run.sh`를 그대로 쓸 수 있습니다.

```bash
git clone https://github.com/vadimtk/ssb-dbgen.git && cd ssb-dbgen && make
./dbgen -s 1 -T c && ./dbgen -s 1 -T l && ./dbgen -s 1 -T p && ./dbgen -s 1 -T s
# 이후 CREATE TABLE·INSERT ... FORMAT CSV·lineorder_flat 생성은 공식 문서 참조
```

**ClickBench:** 저장소의 `clickhouse/benchmark.sh`가 설치 → `hits` 데이터(약 1억 행, 압축 파일 수십 GB) 다운로드 → 적재 → 43쿼리 3회 실행을 한 번에 합니다. 디스크 100GB 이상, 다운로드 시간이 필요합니다. 결과 JSON을 [결과 사이트](https://benchmark.clickhouse.com/)의 같은 하드웨어 행과 비교합니다.

```bash
git clone https://github.com/ClickHouse/ClickBench.git && cd ClickBench/clickhouse
cat benchmark.sh      # 무엇을 설치·다운로드하는지 먼저 읽기
```

## 5. 제약사항

| 제약 | 영향 |
| --- | --- |
| 합성 데이터(균등 난수) | 압축률·선택도가 실제 SSB와 다름. 공식 결과와 숫자 비교 불가 |
| `lineorder_flat`만 사용 | 조인 성능은 측정 안 됨. 조인 버전은 공식 문서의 정규화 테이블 쿼리 사용 |
| 단일 쿼리 순차 실행 | ClickBench와 같이 동시성은 측정 안 됨. 동시 부하는 `clickhouse-benchmark --concurrency` |
| cold = CH 캐시만 비움 | OS 페이지 캐시가 남아 있으면 디스크 측정이 아님 |

## 6. 문제 해결

| 증상 | 원인·조치 |
| --- | --- |
| `Code: 62. Syntax error` (스키마) | `schema.sql`을 `chq`로 보낼 때 여러 문장을 한 번에 보내지 않음. DROP은 따로 |
| `Substitution {sf:UInt32} is not set` | `param_sf=1` 인자를 빠뜨림 |
| `run.sh` 출력이 비어 있음 | `system.query_log`가 꺼져 있거나 `SYSTEM FLUSH LOGS` 권한 문제. `chq "SELECT count() FROM system.query_log"` 확인 |
| SF10 생성 중 메모리 오류 | Docker 메모리 4GB 이상 권장. `max_insert_threads`를 줄이거나 SF를 나눠 여러 번 INSERT |

## 7. 확인 문제

1. Q1.1은 SF1에서 868,352행을 읽었습니다. 이 값이 8,192의 배수인 이유는?
2. Q2.1과 Q2.3은 둘 다 600만 행을 읽었는데 Q2.3이 조금 빠릅니다. 무엇이 다른가요?
3. 내 노트북에서 cold와 hot이 10배 차이 났는데 이 LAB에서는 거의 같았습니다. 가능한 설명 두 가지는?

<details>
<summary>답</summary>

1. ClickHouse는 granule(기본 8,192행) 단위로 읽을지 말지를 정하기 때문입니다. 868,352 = 106 granule.
2. Q2.3은 브랜드 하나(`MFGR#2239`)만 남아 집계·정렬할 그룹이 적습니다. 읽는 양은 같아도 필터 뒤 처리량이 다릅니다.
3. ① 노트북에서는 OS 페이지 캐시까지 비워 실제로 디스크를 읽었다. ② 이 LAB의 데이터가 메모리에 다 들어가 있고 CH 캐시만 비웠다. 그 밖에 노트북 디스크가 느리거나 CPU 주파수가 처음에 낮았을 수도 있습니다.

</details>
