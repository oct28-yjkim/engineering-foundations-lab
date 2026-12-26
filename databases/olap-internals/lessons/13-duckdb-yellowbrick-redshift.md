# 13. DuckDB, Yellowbrick, Redshift — 임베디드, OS 우회, 컴파일 캐시

[학습 순서](../learning-path.md) · [← 12 클라우드 웨어하우스](12-cloud-warehouses.md) · [코스 처음으로](../README.md)

[용어 사전](../glossary.md#13-duckdbyellowbrickredshift) · 원 강의 [#20 DuckDB](https://www.youtube.com/watch?v=4iD4h4sGLz4), [#21 Yellowbrick](https://www.youtube.com/watch?v=hkTK6Auh5vE), [#22 Amazon Redshift](https://www.youtube.com/watch?v=T9-MM8oHzsM) · 필수 논문 [DuckDB (SIGMOD 2019 데모)](https://15721.courses.cs.cmu.edu/spring2024/papers/20-duckdb/2019-duckdbdemo.pdf), [Yellowbrick (CIDR 2024)](https://15721.courses.cs.cmu.edu/spring2024/papers/21-yellowbrick/p2-cusack.pdf), [Amazon Redshift Re-invented (SIGMOD 2022)](https://15721.courses.cs.cmu.edu/spring2024/papers/22-redshift/redshift-sigmod2022.pdf)

같은 분석 쿼리라도 시스템마다 줄이려는 비용이 다릅니다. DuckDB는 앱 안에서 데이터를 바로 읽고, Yellowbrick은 메모리와 작업 일정을 직접 관리합니다. Redshift는 한 번 컴파일한 코드를 보관해 다음 쿼리에서 다시 씁니다.

이 강의를 마치면:

- DuckDB의 push 기반 전환 이유, unified vector format(flat·constant·dictionary·sequence), DataFrame 직접 쿼리를 설명하고 측정합니다.
- Yellowbrick의 "OS 피하기" 설계(huge page, THP 끄기, rendezvous hashing)를 말하고 내 시스템 설정을 확인합니다.
- Redshift의 컴파일 캐시, 정렬·분배 키, 타입별 인코딩(AZ64)을 ClickHouse의 비슷한 기능으로 실습합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 임베디드 DB | 앱 안에 들어간 계산기 | 별도 서버 없이 라이브러리로 링크되어 같은 프로세스에서 실행 |
| Unified vector format | 벡터를 담는 네 가지 상자 | flat(그냥 배열), constant(값 하나 반복), dictionary(사전 + 번호), sequence(시작값 + 증가량) |
| Zero-copy 스캔 | 남의 책상 자료를 그 자리에서 읽기 | pandas·Arrow 메모리를 복사하지 않고 포인터로 읽음 |
| Extension | 앱스토어 | httpfs, iceberg, spatial처럼 필요할 때만 불러오는 기능 묶음 |
| Huge page | 큰 쪽지 묶음 | 4KB 대신 2MB 페이지. TLB 미스 감소 |
| THP | OS가 알아서 묶어 주는 huge page | Transparent Huge Pages. 백그라운드 병합 때문에 DB에는 예측 불가한 지연 |
| Rendezvous hashing | 파일마다 워커 순위표 | hash(파일, 워커)가 가장 큰 워커에 배정. 워커 변화 시 그 워커 몫만 이동 |
| 컴파일 캐시 | 만들어 둔 부품 창고 | 같은 구조의 쿼리가 다시 들어올 때 이미 기계어로 바꾼 코드를 꺼내 쓰는 저장 공간 |
| 정렬 키 / 분배 키 | 서랍 정리 순서 / 어느 서랍장에 넣을지 | Redshift `SORTKEY`(zone map 건너뛰기), `DISTKEY`(노드 배치) |
| AZ64 | 숫자·날짜 전용 압축 | Redshift 독자 인코딩. 타입을 알고 압축하는 경량 코덱 |

## 2. 구조: 세 시스템의 위치

**그림 13-1. 물리 구조: DuckDB·Yellowbrick·Redshift의 배치**

```mermaid
flowchart LR
    subgraph DK["DuckDB (프로세스 안)"]
        app["Python·R·앱"] -- "같은 메모리" --> dk["DuckDB 라이브러리<br/>push 벡터화 + morsel"]
        dk --> f1["단일 파일 DB / Parquet / S3"]
        app -. "DataFrame 포인터" .-> dk
    end
    subgraph YB["Yellowbrick (클러스터)"]
        pg["PostgreSQL 포크<br/>파싱·계획"] --> sch["중앙 스케줄러<br/>(100ms 동기화)"]
        pg --> cs["컴파일 서비스<br/>C++ → LLVM"]
        sch --> wk["워커: 코루틴,<br/>자체 메모리·네트워크"]
        wk --> obj["객체 저장소 + 로컬 캐시"]
    end
    subgraph RS["Redshift (클러스터)"]
        ld["리더 노드<br/>계획·C++ 생성"] --> gc["전역 컴파일 캐시<br/>(플릿 공유)"]
        ld --> cn["컴퓨트 노드(슬라이스)"]
        cn --> rms["RMS: 로컬 SSD + S3"]
        cn --> aq["AQUA: 저장 옆 필터 가속"]
    end
```

**그림 13-2. 논리 구조: 세 시스템의 실행 방식 비교**

```mermaid
flowchart LR
    Q["같은 물리 계획"] --> D["DuckDB<br/>push 기반 벡터화 + morsel"]
    Q --> Y["Yellowbrick<br/>C++ 생성 → LLVM 컴파일<br/>+ 코루틴 워커"]
    Q --> R["Redshift<br/>C++ 생성 컴파일<br/>+ 전역 컴파일 캐시"]
    D --> X1["컴파일 없음<br/>해석 비용을 벡터로 나눔"]
    Y --> X2["컴파일 비용 vs 실행 속도"]
    R --> X3["캐시로 컴파일 비용 숨김"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class D,Y,R proc
```

| 항목 | DuckDB | Yellowbrick | Redshift |
| --- | --- | --- | --- |
| 배포 | 라이브러리(서버 없음), WASM으로 브라우저도 | Kubernetes, 클라우드·온프레미스 | AWS 관리형, 서버리스 |
| 실행 | push 벡터화 + morsel | 코드 생성(LLVM) + 코루틴 | 코드 생성(C++) + 벡터화 primitive 혼합 |
| 옵티마이저 | unnesting(Neumann), DP 조인 순서 | PostgreSQL식 단계형 + DP | PostgreSQL 기원 |
| 특이점 | DataFrame 직접 쿼리, extension | OS 우회(HFT식) | 전역 컴파일 캐시, 자동 튜닝 |

## 3. 동작 흐름: DuckDB가 pull에서 push로 바꾼 이유

**그림 13-3. 동작 흐름: DuckDB가 pull에서 push로 바꾼 이유**

```mermaid
sequenceDiagram
    autonumber
    participant S as 중앙 스케줄러
    participant P1 as 파이프라인 1 태스크
    participant IO as S3 HTTP 읽기
    participant P2 as 파이프라인 2 태스크
    S->>P1: morsel 하나 처리
    P1->>IO: 다음 row group 요청 (수십 ms 대기)
    P1-->>S: 대기 상태로 반환 (스택에 상태 없음)
    S->>P2: 그동안 다른 파이프라인 실행
    IO-->>S: 데이터 도착
    S->>P1: 이어서 처리
    Note over P1,S: pull(Volcano)은 호출 스택 자체가 실행 상태라<br/>중간에 멈추고 다른 일을 하기 어려움
```

강의에서 강조한 DuckDB의 성공 요인은 기술보다 **시기와 사용 편의성**입니다. `pip install` 한 줄, 서버 설정 없음, 데이터 과학자가 이미 쓰는 DataFrame을 그대로 쿼리. 시간대·날짜 처리처럼 직접 만들기 싫은 기능은 ICU 같은 extension으로 빼서 코어를 작게 유지했습니다.

## 4. 기능 한눈에

| 시스템 | 기법 | 강의 포인트 |
| --- | --- | --- |
| DuckDB | Unified vector format | Velox와 함께 설계해 호환. 문자열은 16바이트 German-style([02강](02-encoding-compression.md)) |
| DuckDB | MotherDuck 하이브리드 실행 | 쿼리 일부는 로컬, 일부는 클라우드 |
| Yellowbrick | 시작 시 메모리 전부 확보, NUMA 인지 락 프리 할당자 | malloc 경합 제거 |
| Yellowbrick | 2MB huge page, 파일 페이지도 2MB | L3 캐시 크기에 맞춤. **THP는 끄라**(Pavlo 강조) |
| Yellowbrick | 사용자 공간 스레드 스케줄러 | 리눅스 스케줄러보다 500배 빠르다고 주장(쿼리가 500배 빨라진다는 뜻은 아님) |
| Yellowbrick | rendezvous(HRW) hashing | 전역 라우팅 표 없이 파일 → 워커 배정 |
| Redshift | 전역 컴파일 캐시 | 논문 기준 적중률 99.95%, 로컬 미스 중 87%가 전역에서 적중 |
| Redshift | AQUA | 저장 계층 옆 전용 칩으로 필터·집계 pushdown |
| Redshift | 자동 튜닝(ATO) | 정렬·분배 키를 사용 패턴으로 자동 추천·적용 |
| Redshift | 열별 인코딩 | AZ64, delta, runlength, bytedict, zstd 등 열마다 지정 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 분석 문제의 시스템별 구조 → 데이터 이동 위치와 실행 방식

1. **Skydive에 요청** “이 실습에서 ‘같은 분석 문제의 시스템별 구조’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 13-1. DataFrame을 적재 없이 쿼리하기’입니다.
3. **결과 확인** **데이터 이동 위치와 실행 방식**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** DuckDB가 pull에서 push 기반으로 바꾼 엔지니어링상의 이유는?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source databases/olap-internals/labs/env.sh
```

### LAB 13-1. DataFrame을 적재 없이 쿼리하기

`pip install duckdb pandas numpy`가 필요합니다.

```bash
python3 -I "$OLAP_LABS/pandas_scan.py"
```

예상 출력(실행마다 수십 ms 정도 오차):

<!-- lab: expect -->
```text
pandas groupby                      0.074초  12784457.09
DuckDB가 df를 바로 쿼리(복사 없음)            0.040초  12784457.09
DuckDB 테이블로 복사(적재)                  0.037초  (5000000,)
복사한 테이블에서 쿼리                        0.012초  12784457.09
결과를 다시 DataFrame으로                  0.012초  (200, 2)
```

- 파이썬 변수 `df`를 SQL에서 테이블 이름처럼 썼습니다. DuckDB가 같은 프로세스의 메모리를 포인터로 읽기 때문에 적재 단계가 없습니다. 서버형 DB라면 이 500만 행을 네트워크로 보내야 합니다([09강](09-udf-networking.md)).
- 자기 형식으로 적재한 뒤에는 5배 빠릅니다. 자주 쓰는 데이터는 적재하고, 한 번 보는 데이터는 바로 쿼리하는 식으로 고르면 됩니다.

### LAB 13-2. dictionary vector: 사전 값에만 함수 적용

```bash
dq "CREATE OR REPLACE TABLE strs2 AS
    SELECT 'product_name_' || i AS uniq_s, 'product_name_' || (i % 1000) AS dict_s
    FROM range(5000000) t(i)"
for c in uniq_s dict_s; do
  echo -n "$c: "; dqt "SET threads = 1; SELECT sum(length(upper($c))) FROM strs2" | tail -1
done
```

예상 출력:

<!-- lab: expect -->
```text
uniq_s: Run Time (s): real 0.273 user 0.228540 sys 0.042309
dict_s: Run Time (s): real 0.023 user 0.022222 sys 0.000448
```

행 수도 함수도 같은데 7~15배 차이입니다. `dict_s`는 서로 다른 값이 1,000개뿐이라 DuckDB가 사전 압축으로 저장하고, 스캔 결과를 **dictionary vector**(사전 + 번호)로 넘깁니다. `upper`는 사전 값 1,000개에만 적용되고 번호는 그대로 둡니다. unified vector format이 "압축된 상태로 계산하기"를 가능하게 하는 예입니다.

### LAB 13-3. 내 시스템의 Transparent Huge Pages 설정

```bash
cat /sys/kernel/mm/transparent_hugepage/enabled
cat /sys/kernel/mm/transparent_hugepage/defrag
grep -i hugepages /proc/meminfo | head -3
```

출력 예시(검증 머신):

```text
always [madvise] never
always defer defer+madvise [madvise] never
AnonHugePages:         0 kB
ShmemHugePages:        0 kB
FileHugePages:     10240 kB
```

대괄호가 현재 값입니다. `madvise`는 프로그램이 요청한 메모리에만 THP를 쓰는 설정이라 비교적 안전합니다. `[always]`면 커널이 모든 메모리를 백그라운드에서 2MB로 합치느라 DB에 예측 불가한 지연을 줄 수 있습니다. 그래서 Yellowbrick·Redis·MongoDB 등 여러 DB 문서가 THP를 끄거나 `madvise`로 두라고 권합니다. 바꾸려면 `echo madvise | sudo tee /sys/kernel/mm/transparent_hugepage/enabled`(재부팅 시 원래대로)입니다. 운영 서버에서는 영향 범위를 확인한 뒤에 바꾸세요.

### LAB 13-4. 정렬 키로 건너뛰기 (Redshift SORTKEY와 같은 원리)

ClickHouse의 `sales`는 `ORDER BY (sale_date, store_id)`로 만들었습니다(`olap_ch_load`).

```bash
chq "EXPLAIN indexes = 1 SELECT count() FROM sales
     WHERE sale_date BETWEEN '2025-03-01' AND '2025-03-07'" | grep -E 'Parts|Granules'
```

예상 출력:

<!-- lab: expect -->
```text
│        Parts: 1 | Granules: 7
│            Parts: 1/1
│            Granules: 7/611
```

첫 단계(part의 min/max)에서 612개 granule 중 약 130개(part 하나, 백그라운드 병합 상태에 따라 다름)로, 두 번째 단계(정렬 키 인덱스)에서 7개로 줄었습니다. 전체의 1%만 읽습니다. Redshift의 정렬 키 + zone map, Snowflake의 micro-partition pruning([12강](12-cloud-warehouses.md) LAB 12-4)과 같은 생각입니다.

### LAB 13-5. 타입을 아는 압축 (AZ64와 같은 계열)

같은 열을 범용 압축(LZ4)과 타입 전용 코덱으로 저장해 크기를 비교합니다.

```bash
chq "DROP TABLE IF EXISTS codec_test"
chq "CREATE TABLE codec_test (
  id_lz4 Int64 CODEC(LZ4), id_delta Int64 CODEC(Delta, ZSTD), id_t64 Int64 CODEC(T64, LZ4),
  qty_lz4 Int32 CODEC(LZ4), qty_t64 Int32 CODEC(T64, LZ4),
  d_lz4 Date32 CODEC(LZ4), d_dd Date32 CODEC(DoubleDelta, LZ4)
) ENGINE = MergeTree ORDER BY tuple()"
chq "INSERT INTO codec_test
     SELECT sale_id, sale_id, sale_id, qty, qty, sale_date, sale_date FROM sales ORDER BY sale_id"
chq "OPTIMIZE TABLE codec_test FINAL"
chq "SELECT name, formatReadableSize(data_uncompressed_bytes) AS raw,
            formatReadableSize(data_compressed_bytes) AS comp,
            round(data_uncompressed_bytes / data_compressed_bytes, 1) AS ratio
     FROM system.columns WHERE database = 'lab' AND table = 'codec_test'
     FORMAT PrettyCompactNoEscapes"
```

예상 출력:

<!-- lab: expect -->
```text
   ┌─name─────┬─raw───────┬─comp──────┬─ratio─┐
1. │ id_lz4   │ 38.15 MiB │ 19.10 MiB │     2 │
2. │ id_delta │ 38.15 MiB │ 1.85 MiB  │  20.6 │
3. │ id_t64   │ 38.15 MiB │ 1.25 MiB  │  30.6 │
4. │ qty_lz4  │ 19.07 MiB │ 11.46 MiB │   1.7 │
5. │ qty_t64  │ 19.07 MiB │ 1.81 MiB  │  10.5 │
6. │ d_lz4    │ 19.07 MiB │ 91.37 KiB │ 213.8 │
7. │ d_dd     │ 19.07 MiB │ 26.56 KiB │ 735.5 │
   └──────────┴───────────┴───────────┴───────┘
```

- 1~10 값인 `qty`는 32비트 중 4비트만 쓰므로, 비트 폭을 줄이는 T64가 LZ4보다 6배 작습니다([02강](02-encoding-compression.md)의 bit packing).
- 거의 1씩 증가하는 `sale_id`는 Delta(차이 저장)나 T64가 LZ4보다 10~15배 작습니다.
- 정렬된 날짜는 원래도 잘 압축되지만, DoubleDelta(차이의 차이)는 3배 더 줄입니다.

Redshift의 AZ64도 이런 "숫자·날짜 타입을 아는 경량 인코딩"입니다. 열마다 인코딩을 고르는 것은 Redshift·ClickHouse 모두 사용자에게 열려 있고, Redshift는 자동 추천(ATO)까지 합니다.

### LAB 13-6. 컴파일 캐시 다시 보기

```bash
olap compilecache
```

[05강](05-compilation.md) LAB 5-3의 시뮬레이션입니다. 쿼리 조각이 Zipf 분포(소수 조각이 대부분 반복)로 나온다고 가정하면, 로컬 미스 중 전역 캐시에서 찾는 비율이 85.2%로 Redshift 논문 수치(87%)와 비슷하게 나옵니다. 클러스터가 많을수록 전역 캐시는 더 빨리 채워집니다(`olap compilecache --clusters 500`으로 확인). 컴파일 결과가 "이 타입의 열에 이 필터" 수준의 코드라 고객 데이터가 들어 있지 않으므로, 다른 고객과 공유해도 보안 문제가 없다는 점이 이 설계의 전제입니다.

## 6. 제약사항

| 제약 | 왜 | 대응 |
| --- | --- | --- |
| DuckDB 단일 노드 | 수평 확장(여러 서버) 없음 | 한 머신 메모리·디스크 안의 데이터에 적합. 더 크면 MotherDuck·분산 엔진 |
| DuckDB 동시 쓰기 | 한 파일을 여러 프로세스가 쓰기 모드로 못 엶 | 쓰는 프로세스 하나, 나머지는 읽기 전용 |
| OS 우회 비용 | 자체 할당자·스케줄러·드라이버는 개발·디버깅이 어려움 | 대부분 시스템은 huge page·THP 설정 정도만 |
| 컴파일 캐시 콜드 스타트 | 새 버전 배포 시 캐시가 비어 있음 | Redshift는 업그레이드 전 백그라운드 재컴파일 |
| 벤더 수치 | Yellowbrick 논문만 실수치를 공개 | 벤치마크 조건(데이터 적재 포함 여부 등)을 비판적으로 읽기 |

## 7. 문제 해결

| 증상 | 확인 | 해결 |
| --- | --- | --- |
| `pandas_scan.py`에서 `ModuleNotFoundError` | `python3 -c "import duckdb, pandas, numpy"` | `pip install duckdb pandas numpy` |
| `fetchone` 관련 AttributeError | DuckDB 2.0부터 relation에 `fetchone()` 없음 | `fetchall()[0][0]` 사용(스크립트는 이미 반영) |
| LAB 13-4에서 Granules가 612/612 | `chq "SHOW CREATE TABLE sales"`의 ORDER BY | `olap_ch_load`로 다시 적재 |
| THP 파일이 없음 | 컨테이너·macOS | 리눅스 호스트에서만 확인 가능 |

## 확인 문제

1. DuckDB가 pull에서 push 기반으로 바꾼 엔지니어링상의 이유는?
2. LAB 13-2에서 `dict_s`가 훨씬 빠른 이유를 unified vector format으로 설명하세요.
3. Yellowbrick이 THP를 끄고 직접 huge page를 관리하는 이유는?
4. rendezvous hashing이 consistent hashing과 비교해 갖는 장점은? ([12강](12-cloud-warehouses.md) LAB 12-2 숫자 참고)
5. Redshift가 컴파일 결과를 다른 고객과 공유해도 되는 이유는?

<details><summary>답</summary>

1. pull 방식은 호출 스택이 곧 실행 상태라, S3 같은 원격 I/O를 기다리는 동안 멈추고 다른 파이프라인을 실행하기 어렵습니다. push 방식은 중앙 스케줄러가 파이프라인 태스크를 관리하므로 대기 중인 태스크를 내려놓고 다른 일을 할 수 있습니다.
2. 서로 다른 값이 1,000개뿐인 열은 사전 압축되고, 스캔이 dictionary vector(사전 + 번호)를 그대로 넘깁니다. `upper`는 사전의 1,000개 값에만 적용되고 500만 개의 번호는 바뀌지 않습니다.
3. THP는 커널이 백그라운드에서 페이지를 합치고(compaction) 쪼개면서 예측할 수 없는 지연을 만듭니다. DB가 시작할 때 huge page를 직접 확보해 관리하면 TLB 이점은 얻고 지연은 피할 수 있습니다.
4. 가상 노드 없이도 부하가 고르게 나뉩니다(LAB 12-2에서 최대/최소 2029/1932 vs consistent hashing 2468/1693). 파일마다 워커 순위를 계산만 하면 되므로 전역 라우팅 상태도 필요 없습니다.
5. 공유되는 것은 "이런 타입의 열에 이런 연산을 하는" 생성 코드 조각일 뿐이고 데이터나 상수 값은 들어 있지 않기 때문입니다.

</details>

다음 강의는 [워커를 늘려도 마지막 조각이 늦는 이유](14-operators-and-skew.md)입니다.
