# DuckDB 벤치마크 재현 LAB — db-benchmark groupby와 SSB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 그룹 수와 입력 크기 → 집계 결과와 쿼리별 시간

1. **Skydive에 요청** “이 문서에서 ‘그룹 수와 입력 크기’에 해당하는 부분을 짚어 줘. 결과는 내가 예상한 뒤 한 단계씩 확인해 줘.”
2. **직접 실습** 작은 데이터로 정답을 먼저 확인하세요. 같은 환경에서 조건 하나만 바꿔 여러 번 측정하고 단위와 반복 범위를 적으세요.
3. **결과 확인** **집계 결과와 쿼리별 시간**에 주목하세요. “내 기록에서 판단의 근거를 짚어 줘.” 예상과 다르면 처음 어긋난 단계로 돌아가세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[DuckDB 코스](../README.md) · [벤치마크 지도](../../benchmarks/README.md) · [결과 읽는 법과 함정](../../benchmarks/reading-results.md) · [db-benchmark](https://duckdblabs.github.io/db-benchmark/) · [공식 문서: tpch 확장](https://duckdb.org/docs/2.0/core_extensions/tpch.html)

**한 줄 요약:** DuckDB가 자주 인용되는 공개 벤치마크는 DuckDB Labs가 운영하는 **db-benchmark**(데이터프레임 도구들과 groupby·join 비교)와 TPC-H(`tpch` 확장에 데이터 생성기와 22개 쿼리가 들어 있음)입니다. 이 LAB은 db-benchmark groupby 10문항을 같은 데이터 규칙으로 재현하고, [ClickHouse LAB](../../clickhouse/labs/benchmark.md)과 **같은 SSB 데이터**로 13쿼리를 돌려 저장 방식(Parquet·메모리 DB·파일 DB)에 따른 차이를 잽니다.

이 LAB을 마치면:

- db-benchmark의 groupby 문항이 무엇을 시험하는지(그룹 수, 결과 크기) 설명합니다.
- "결과를 어디까지 가져오는가"가 시간을 10배 바꾸는 것을 확인합니다.
- 메모리 DB가 파일 DB보다 느릴 수 있는 이유를 공식 문서로 설명합니다.
- 다른 엔진과 비교하기 전에 **같은 답인지** 먼저 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| db-benchmark | 데이터프레임 도구 달리기 대회 | H2O.ai가 시작, 2023년부터 DuckDB Labs 운영. groupby 10문항·join 5문항, 0.5/5/50GB |
| K | 반 개수 | `id1`·`id2`·`id4`·`id5`의 서로 다른 값 수(기본 100). `id3`·`id6`은 행 수/K개 |
| 결과 테이블(`ans`) | 답안지를 교실 안에 두기 | db-benchmark는 결과를 DB 안 테이블로 만들기까지를 잼 |
| 메모리 DB / 파일 DB | 칠판 / 공책 | `duckdb.connect()` vs `duckdb.connect('x.duckdb')` |
| `PRAGMA threads` | 일하는 손 수 | 쿼리 병렬 스레드 수. 기본 = CPU 코어 수 |

## 2. db-benchmark groupby 문항

데이터 규칙은 원본 R 생성기(`_data/groupby-datagen.R`)를 SQL로 옮겼습니다([bench.py](bench/bench.py)의 `H2O_GEN`). 1천만 행 = 원본의 0.5GB 크기입니다.

| 문항 | 그룹 키 | 결과 행 수(1천만 행, K=100) | 시험하는 것 |
| --- | --- | --- | --- |
| q1 | id1 | 100 | 작은 그룹 수, 문자열 키 |
| q2 | id1, id2 | 10,000 | 키 2개 |
| q3 | id3 | 100,000 | 큰 그룹 수 |
| q4 | id4 | 100 | 정수 키, 평균 3개 |
| q5 | id6 | 100,000 | 큰 그룹 수, 합계 3개 |
| q6 | id4, id5 | 10,000 | 중앙값·표준편차(정렬이 필요한 집계) |
| q7 | id3 | 100,000 | max − min |
| q8 | id6 | 200,000 | 그룹별 상위 2개(윈도 함수) |
| q9 | id2, id4 | 10,000 | 상관계수 제곱 |
| q10 | id1~id6 전부 | 약 1,000만 | 거의 행마다 그룹 하나 → 해시 테이블이 데이터만큼 커짐 |

## 3. LAB

### LAB 1. 준비

[DuckDB 실습 준비](README.md)의 Python 가상환경을 씁니다.

```bash
source ~/duckdb-venv/bin/activate
python3 -c "import duckdb; print(duckdb.__version__)"     # 2.0.1
mkdir -p ~/bench && cd ~/bench
B=~/engineering-foundations-lab/databases/duckdb/labs/bench/bench.py
python3 $B --help | head -5
```

### LAB 2. groupby 10문항 (4스레드)

```bash
python3 $B h2o --rows 10000000 --k 100
```

예상 출력(DuckDB 2.0.1, 4 vCPU, 단위 ms):

```text
DuckDB 2.0.1 threads = 4
데이터 생성 10,000,000행, K=100: 3.9s
query   cold_ms  hot1_ms  hot2_ms      rows
q1         45.6     40.4     42.1       100
q2         81.3     85.4     88.2     10000
q3        140.7    126.4    126.1    100000
q4         21.0     21.7     26.7       100
q5        147.9     99.9     97.7    100000
q6        166.9    168.5    159.1     10000
q7        124.0    117.7    116.9    100000
q8        171.8    172.6    174.7    200000
q9         79.6     87.5     86.1     10000
q10       617.7    667.4    617.9  10000000
hot 합계 1524 ms
```

같은 크기라도 **그룹 수가 시간을 정합니다.** 그룹 100개(q1·q4)는 20~45ms, 10만 개(q3·q5·q7)는 100~130ms, 1천만 개(q10)는 600ms 이상입니다. 그룹이 많으면 해시 테이블이 CPU 캐시를 넘고 결과도 커집니다. 원리는 [02 실행 엔진](../lessons/02-execution.md)과 [15-445 정렬·집계](../../db-internals/lessons/08-sorting-aggregation.md).

q1·q4를 비교하면 그룹 수는 같은데 문자열 키(q1)가 정수 키(q4)보다 2배 느립니다.

### LAB 3. 스레드 1개

```bash
python3 $B h2o --rows 10000000 --k 100 --threads 1 | tail -12
```

```text
query   cold_ms  hot1_ms  hot2_ms      rows
q1        138.8    137.2    145.0       100
q2        294.1    284.0    285.1     10000
q3        342.6    329.5    333.8    100000
q4         72.2     77.3     74.5       100
q5        246.9    245.2    246.6    100000
q6        501.8    462.0    469.7     10000
q7        306.5    307.3    309.5    100000
q8        324.8    317.6    350.3    200000
q9        263.1    320.2    269.6     10000
q10      2282.8   2452.5   2916.8  10000000
hot 합계 4879 ms
```

4스레드 대비 3.2배 느립니다(4배가 아님). 병렬 집계는 스레드별 부분 해시 테이블을 만든 뒤 합치는 단계가 있어 완전히 선형으로 늘지 않습니다. [OLAP 06 스케줄링(morsel)](../../olap-internals/lessons/06-scheduling.md)

### LAB 4. 결과를 Python으로 가져오면

```bash
python3 $B h2o --rows 10000000 --k 100 --fetch | tail -3
```

`--fetch`는 결과 테이블을 만드는 대신 `fetchall()`로 Python 리스트까지 가져옵니다. 이 저장소 작성 환경에서 q10은 **667ms → 6,251~7,029ms**(두 번 측정)가 됐습니다. 1천만 행을 Python 객체로 바꾸는 시간이 쿼리 시간의 약 10배입니다. db-benchmark가 결과 테이블까지만 재는 이유이고, 공개 결과를 내 앱의 체감 속도로 읽으면 안 되는 이유입니다. 큰 결과는 `.arrow()`·`.df()`처럼 열 단위로 가져오면 훨씬 빠릅니다([06 Python 연동](../lessons/06-python-operations.md)).

### LAB 5. SSB 13쿼리: Parquet vs 메모리 DB vs 파일 DB

[ClickHouse LAB 6](../../clickhouse/labs/benchmark.md#lab-6-duckdb와-같은-데이터로-비교하기-선택)에서 만든 `~/bench/lineorder_flat.parquet`(SF1, 600만 행)을 씁니다.

```bash
python3 $B ssb --parquet lineorder_flat.parquet | tail -1                 # Parquet 직접 조회
python3 $B ssb --parquet lineorder_flat.parquet --load | tail -1          # 메모리 DB에 적재
rm -f ssb.duckdb*
python3 $B ssb --parquet lineorder_flat.parquet --load --db ssb.duckdb    # 파일 DB에 적재
```

예상 출력:

```text
hot 합계 303 ms
hot 합계 428 ms
DuckDB 2.0.1 threads = 4
행 수 6000000
query   cold_ms  hot1_ms  hot2_ms      rows
Q1.1        8.4      5.2      5.5         1
Q1.2        4.3      4.2      4.0         1
Q1.3        5.8      5.6      5.9         1
Q2.1       12.2     10.8     29.9       280
Q2.2       17.1     16.4     16.2        56
Q2.3       12.7     20.8     12.9         7
Q3.1       14.8     14.0     14.0       150
Q3.2       10.9     11.1     10.9       600
Q3.3       11.0     10.0     10.3        24
Q3.4       10.4     10.9     10.5         3
Q4.1       16.7     16.7     17.9        35
Q4.2       17.8     18.5     18.5       100
Q4.3       13.3     13.8     12.4       778
hot 합계 148 ms
```

| 저장 방식 | 13쿼리 hot 합계 |
| --- | --- |
| Parquet 직접 | 303ms |
| 메모리 DB | 428ms |
| 파일 DB | 148ms |

**메모리 DB가 가장 느립니다.** 공식 문서에 따르면 DuckDB는 "압축을 영구(파일) DB에만 적용하고 메모리 인스턴스에는 적용하지 않습니다"([DuckDB 저장 구조](https://duckdb.org/docs/2.0/internals/storage.html)). 파일 DB는 `C_REGION` 같은 문자열 열을 사전(dictionary) 압축해 작은 정수로 비교하지만, 메모리 DB는 문자열 원본을 비교합니다. 메모리 DB에 압축을 켜려면 `ATTACH ':memory:' AS m (COMPRESS)`를 씁니다. 압축 방식은 [01 저장 구조](../lessons/01-storage.md)와 [OLAP 02 인코딩·압축](../../olap-internals/lessons/02-encoding-compression.md).

과제: `bench.py`의 `--db`에 `:memory:` 대신 `ATTACH ... (COMPRESS)`를 쓰도록 바꿔 메모리 DB + 압축의 합계를 재 보세요.

### LAB 6. ClickHouse와 같은 답인지 확인

```bash
duckdb ssb.duckdb -csv -c "SELECT sum(LO_EXTENDEDPRICE * LO_DISCOUNT) FROM lineorder_flat
  WHERE year(LO_ORDERDATE) = 1993 AND LO_DISCOUNT BETWEEN 1 AND 3 AND LO_QUANTITY < 25"
```

```text
sum((LO_EXTENDEDPRICE * LO_DISCOUNT))
4038949647
```

ClickHouse LAB 6의 Q1.1 결과(4038949647)와 같습니다. 이 확인 뒤에야 속도 비교가 의미 있습니다. 그래도 **측정 위치가 다릅니다**: ClickHouse 숫자는 서버의 `query_duration_ms`, DuckDB 숫자는 같은 프로세스 안의 벽시계입니다(HTTP 왕복 없음). [함정 5](../../benchmarks/reading-results.md#함정-5-측정-위치가-다르다-서버-시간-vs-클라이언트-시간)

### LAB 7. 정리

```bash
rm -f ~/bench/ssb.duckdb* ~/bench/lineorder_flat.parquet
```

## 4. 공식 경로: TPC-H (`tpch` 확장)

DuckDB는 공식 `tpch` 확장에 TPC-H 데이터 생성기(`CALL dbgen(sf = 1)`)와 22개 쿼리(`PRAGMA tpch(n)`, `tpch_queries()`)를 담고 있습니다. `bench.py tpch`가 이 경로입니다. 이 저장소 작성 환경에서는 확장 다운로드 서버(`extensions.duckdb.org`) 접속이 막혀 **실행하지 않았습니다.**

```bash
python3 $B tpch --sf 1          # 확장 설치 → SF1 생성(lineitem 약 600만 행) → 22쿼리 3회씩
duckdb -c "INSTALL tpch; LOAD tpch; CALL dbgen(sf = 0.1); PRAGMA tpch(1);"   # CLI로 1번 쿼리만
```

TPC-H 쿼리는 조인이 2~8개 들어 있어 SSB(`lineorder_flat`, 조인 없음)와 달리 **옵티마이저의 조인 순서 선택**이 결과를 크게 좌우합니다. [OLAP 10 옵티마이저](../../olap-internals/lessons/10-optimizer.md) · [OLAP 11 비용 모델](../../olap-internals/lessons/11-cost-models.md)

**db-benchmark 원본:** [github.com/duckdblabs/db-benchmark](https://github.com/duckdblabs/db-benchmark)의 `run.sh`는 R로 데이터를 만들고 여러 도구를 설치해 전 문항을 돌립니다(50GB까지 하려면 메모리 128GB급 서버).

## 5. 제약사항

| 제약 | 영향 |
| --- | --- |
| 데이터 생성 규칙만 재현 | 원본과 난수 값이 달라 결과 숫자(합계)는 원본과 다름. 결과 행 수는 같음 |
| 측정은 Python `time.perf_counter` | 쿼리 + `CREATE TEMP TABLE` 시간. 원본 db-benchmark도 결과 테이블 생성까지 측정 |
| 1천만 행(0.5GB)만 | 메모리 안. 5GB·50GB에서는 spill이 생겨 순위가 바뀜 ([05 메모리](../lessons/05-memory.md)) |
| join 5문항은 미포함 | 조인은 TPC-H 경로로 |

## 6. 문제 해결

| 증상 | 원인·조치 |
| --- | --- |
| `ModuleNotFoundError: duckdb` | `source ~/duckdb-venv/bin/activate` 먼저 |
| `IO Error: Failed to download extension "tpch"` | 확장 서버 접속 불가. 프록시 환경이면 `SET http_proxy`, 또는 다른 네트워크에서 `INSTALL` 후 `~/.duckdb/extensions` 복사 |
| `No files found that match the pattern "lineorder_flat.parquet"` | ClickHouse LAB 6을 먼저 하거나 `--parquet`에 절대 경로 |
| q10에서 메모리 부족 | `--rows 1000000`으로 줄이거나 `--db`로 파일 DB 사용(spill 가능) |

## 7. 확인 문제

1. q1과 q3는 같은 1천만 행을 읽는데 q3가 3배 느립니다. 무엇이 다른가요?
2. 메모리 DB가 파일 DB보다 SSB에서 3배 느렸습니다. 공식 문서 근거는 무엇이고, 어떻게 확인할 수 있나요?
3. 어떤 블로그가 "DuckDB가 pandas보다 10배 빠르다"며 `fetchall()` 시간이 포함된 숫자를 냈습니다. 무엇을 의심해야 하나요?

<details>
<summary>답</summary>

1. 그룹 수(100 vs 10만)와 결과 크기. 해시 테이블이 커져 CPU 캐시를 넘고, 결과 10만 행을 만드는 비용이 추가됩니다.
2. "압축은 영구 DB에만 적용되고 메모리 인스턴스에는 적용되지 않는다"([저장 구조 문서](https://duckdb.org/docs/2.0/internals/storage.html)). `ATTACH ':memory:' AS m (COMPRESS)`로 같은 데이터를 넣어 다시 재거나 `PRAGMA storage_info('lineorder_flat')`로 열별 압축 방식을 비교합니다.
3. 결과 크기가 크면 측정 시간의 대부분이 Python 객체 변환일 수 있습니다(LAB 4에서 90%). 쿼리 시간과 전송 시간을 나눠서 재야 합니다.

</details>
