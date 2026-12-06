# 15-721 OLAP 내부 구조 쉬운 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의 순서대로 묶었습니다. 15-445 기초 용어(페이지, 버퍼 풀, B+트리, 2PL 등)는 [DB 내부 구조 용어 사전](../db-internals/glossary.md)을 보세요.

## 00. 현대 OLAP 시스템

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| OLTP / OLAP | Online Transaction / Analytical Processing | 한 건씩 넣고 고치는 업무 처리 / 많이 훑어서 집계하는 분석 | [00](lessons/00-overview.md) |
| 데이터 웨어하우스 | data warehouse | 분석용으로 정리해 모아 둔 DB. 적재 전에 정제(ETL) | [00](lessons/00-overview.md) |
| 데이터 레이크 | data lake | 형식 상관없이 객체 저장소에 일단 쌓아 둔 파일 더미 | [00](lessons/00-overview.md) |
| 레이크하우스 | lakehouse | 레이크의 파일(Parquet) 위에 테이블 형식(Iceberg·Delta)과 SQL 엔진을 얹은 구조 | [00](lessons/00-overview.md) |
| Shared-nothing | — | 노드마다 자기 디스크. 데이터 위치가 곧 계산 위치 | [00](lessons/00-overview.md) |
| Shared-disk | — | 모든 노드가 같은 저장소(S3 등)를 읽음. 컴퓨트와 저장을 따로 늘림 | [00](lessons/00-overview.md) |
| 컴퓨트·저장 분리 | disaggregated compute and storage | 계산 노드를 끄고 켜도 데이터는 객체 저장소에 남아 있는 구조 | [00](lessons/00-overview.md) |
| 카탈로그 | catalog | 테이블 이름 → 파일 목록·스키마·통계를 기록한 메타데이터 저장소 | [00](lessons/00-overview.md) |
| 객체 저장소 | object storage | S3·GCS·ADLS. 파일 전체 쓰기, 범위 읽기, 높은 지연·높은 처리량 | [00](lessons/00-overview.md) |

## 01. 저장 레이아웃

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 행 저장 | NSM | 한 행의 모든 열을 붙여 저장 | [01](lessons/01-storage-layout.md) |
| 열 저장 | DSM | 한 열의 값을 모두 붙여 저장 | [01](lessons/01-storage-layout.md) |
| PAX | Partition Attributes Across | 행 묶음(row group)으로 자른 뒤 그 안에서 열 저장. Parquet·ORC의 구조 | [01](lessons/01-storage-layout.md) |
| Row group | — | 행 묶음. 병렬 처리·건너뛰기 단위 | [01](lessons/01-storage-layout.md) |
| Column chunk / Page | — | row group 안 한 열의 데이터 / 그 안의 압축·인코딩 단위 | [01](lessons/01-storage-layout.md) |
| Footer | — | 파일 끝 메타데이터: 스키마, row group 위치, 통계 | [01](lessons/01-storage-layout.md) |
| Zone map | — | 묶음별 최솟값·최댓값. 조건과 겹치지 않으면 통째로 건너뜀 | [01](lessons/01-storage-layout.md) |
| Projection pushdown | — | 필요한 열만 읽기 | [01](lessons/01-storage-layout.md) |
| Granule | — | ClickHouse의 건너뛰기 단위(기본 8,192행) | [01](lessons/01-storage-layout.md) |

## 02. 인코딩·압축

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 경량 인코딩 | lightweight encoding | 타입을 알고 하는 빠른 변환(사전, RLE, 비트 패킹, delta, FOR) | [02](lessons/02-encoding-compression.md) |
| 사전 인코딩 | dictionary encoding | 값 목록을 따로 두고 열에는 번호만 저장 | [02](lessons/02-encoding-compression.md) |
| RLE | Run-Length Encoding | 같은 값이 이어지면 (값, 반복 수)로 저장 | [02](lessons/02-encoding-compression.md) |
| 비트 패킹 | bit packing | 값의 최댓값에 맞는 비트 수만 사용 | [02](lessons/02-encoding-compression.md) |
| FOR(frame of reference) | — | 기준값을 빼고 작은 차이만 저장 | [02](lessons/02-encoding-compression.md) |
| Delta | — | 앞 값과의 차이를 저장. 정렬된 값에 유리 | [02](lessons/02-encoding-compression.md) |
| FSST | Fast Static Symbol Table | 짧은 문자열용 심볼 테이블 압축. 압축된 채로 비교 가능 | [02](lessons/02-encoding-compression.md) |
| ALP | Adaptive Lossless floating-Point compression | 실수(double)용 경량 인코딩 | [02](lessons/02-encoding-compression.md) |
| BtrBlocks / FastLanes | — | 인코딩을 자동 선택·연쇄 적용하는 연구 / SIMD 친화 레이아웃 | [02](lessons/02-encoding-compression.md) |
| Shredding(Dremel) | — | 중첩 데이터를 repetition·definition level과 함께 열로 분해 | [02](lessons/02-encoding-compression.md) |
| 중량 압축 | heavyweight compression | 범용 바이트 압축(zstd, LZ4, snappy) | [02](lessons/02-encoding-compression.md) |

## 03. 실행 모델

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Iterator(Volcano) 모델 | iterator (Volcano) model | 연산자가 `next()`로 한 행씩 주고받음 | [03](lessons/03-execution-models.md) |
| Materialization 모델 | materialization model | 연산자가 결과 전체를 한 번에 넘김 | [03](lessons/03-execution-models.md) |
| Vectorized 모델 | vectorized model | 1,000~2,000행 벡터 단위로 주고받음 | [03](lessons/03-execution-models.md) |
| Pull / Push | — | 위에서 아래로 달라고 함 / 아래에서 위로 밀어 올림 | [03](lessons/03-execution-models.md) |
| 파이프라인 | pipeline | 중간 결과를 쌓지 않고 이어지는 연산자 묶음. 블로킹 연산자에서 끊김 | [03](lessons/03-execution-models.md) |
| Selection vector | — | 필터를 통과한 위치 목록. 데이터를 옮기지 않고 표시만 | [03](lessons/03-execution-models.md) |
| 분기 예측 실패 | branch misprediction | CPU가 `if` 결과를 잘못 짐작해 파이프라인을 비우는 비용 | [03](lessons/03-execution-models.md) |
| Branchless | — | `if` 대신 계산으로 같은 일을 함 | [03](lessons/03-execution-models.md) |
| Exchange 연산자 | exchange operator | 병렬 실행에서 데이터를 모으거나(gather) 나누는(repartition) 연산자 | [03](lessons/03-execution-models.md) |

## 04. 벡터화·SIMD

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| SIMD | Single Instruction, Multiple Data | 명령 하나로 값 여러 개를 처리 | [04](lessons/04-vectorization-simd.md) |
| 레인 | SIMD lane | SIMD 레지스터 안 값 하나의 자리 | [04](lessons/04-vectorization-simd.md) |
| AVX2 / AVX-512 | Advanced Vector Extensions | 256비트 / 512비트 x86 SIMD 확장 | [04](lessons/04-vectorization-simd.md) |
| Mask 레지스터 | mask register | 레인별 on/off. AVX-512부터 | [04](lessons/04-vectorization-simd.md) |
| Compress / Expand | — | mask가 켜진 레인만 앞으로 모으기 / 펼치기 | [04](lessons/04-vectorization-simd.md) |
| Gather / Scatter | — | 여러 위치에서 한 번에 읽기 / 쓰기 | [04](lessons/04-vectorization-simd.md) |
| Downclocking | — | 무거운 AVX-512 명령 때문에 CPU 클럭이 내려감 | [04](lessons/04-vectorization-simd.md) |
| ROF | Relaxed Operator Fusion | Relaxed Operator Fusion. 융합한 루프 사이에 작은 버퍼를 둬 SIMD 레인을 채움 | [04](lessons/04-vectorization-simd.md) |
| Bit slicing | — | 값을 비트 위치별로 저장해 비트 연산으로 비교·집계 | [04](lessons/04-vectorization-simd.md) |

## 05. 컴파일·코드 생성

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 해석 | interpretation | 표현식 트리를 행마다 따라가며 계산 | [05](lessons/05-compilation.md) |
| 코드 생성 | code generation | 쿼리 전용 코드를 만들어 기계어로 컴파일 | [05](lessons/05-compilation.md) |
| Transpilation | — | 쿼리 → C/C++ 소스 → 외부 컴파일러(HIQUE, Redshift) | [05](lessons/05-compilation.md) |
| JIT / LLVM IR | just-in-time compilation / LLVM intermediate representation | 실행 중 메모리 안에서 컴파일 / 그때 쓰는 중간 언어 | [05](lessons/05-compilation.md) |
| 연산자 융합 | operator fusion | 파이프라인의 연산자들을 루프 하나로 합침(HyPer) | [05](lessons/05-compilation.md) |
| 적응형 실행 | adaptive execution | 인터프리터로 시작하고 컴파일이 끝나면 교체 | [05](lessons/05-compilation.md) |
| Expression fusion | — | 한 연산자 안의 표현식만 합침(Photon) | [05](lessons/05-compilation.md) |
| 컴파일 캐시 | compilation cache | 같은 모양 쿼리 조각의 컴파일 결과 재사용 | [05](lessons/05-compilation.md) |

## 06. 스케줄링

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 워커 | worker | 태스크를 실행하는 스레드(코어당 하나) | [06](lessons/06-scheduling.md) |
| 작업 | task | 파이프라인 하나를 데이터 일부에 실행하는 일 | [06](lessons/06-scheduling.md) |
| Morsel | — | 약 10만 행 데이터 조각. 워커가 하나씩 가져감 | [06](lessons/06-scheduling.md) |
| Work stealing | — | 할 일이 없으면 다른 워커(다른 NUMA 노드)의 일을 가져옴 | [06](lessons/06-scheduling.md) |
| Straggler | — | 혼자 늦게 끝나는 태스크 | [06](lessons/06-scheduling.md) |
| NUMA | Non-Uniform Memory Access | 소켓마다 가까운 메모리가 있는 구조 | [06](lessons/06-scheduling.md) |
| Stride scheduling | — | Umbra의 우선순위 기반 스케줄링. 오래 걸린 쿼리 우선순위를 낮춤 | [06](lessons/06-scheduling.md) |
| 협력적 스케줄링 | cooperative scheduling | 작업이 안전한 지점에서 스스로 양보(SQL Server SQLOS) | [06](lessons/06-scheduling.md) |

## 07. 병렬 해시 조인

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Build / Probe | — | 작은 쪽으로 해시 테이블 만들기 / 큰 쪽으로 찾기 | [07](lessons/07-hash-joins.md) |
| Radix partition | — | 해시값 하위 비트로 파티션을 나눔. 히스토그램·prefix sum으로 위치를 미리 계산 | [07](lessons/07-hash-joins.md) |
| No-partition 조인 | no-partitioning hash join | 공유 해시 테이블 하나에 모두 build | [07](lessons/07-hash-joins.md) |
| Linear probing | — | 충돌하면 다음 슬롯 | [07](lessons/07-hash-joins.md) |
| Robin Hood | — | 더 멀리 밀려난 키가 자리를 차지해 최악 거리를 줄임 | [07](lessons/07-hash-joins.md) |
| Hopscotch / Cuckoo | — | 이웃 범위 보장 / 해시 2개로 쫓아내기 | [07](lessons/07-hash-joins.md) |
| 채움 비율 | fill factor | 키 수 / 슬롯 수 | [07](lessons/07-hash-joins.md) |
| Grace hash join | — | 파티션을 디스크로 내려 메모리보다 큰 build를 처리 | [07](lessons/07-hash-joins.md) |
| Dynamic filter | — | build 결과로 probe 쪽 스캔을 미리 거름 | [07](lessons/07-hash-joins.md) |

## 08. 다중 조인

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 순환 쿼리 | cyclic query | 조인 조건이 고리를 이루는 쿼리(삼각형 등) | [08](lessons/08-multiway-joins.md) |
| AGM bound | — | 입력 크기로 계산한 출력 최대 크기 | [08](lessons/08-multiway-joins.md) |
| WCOJ | Worst-Case Optimal Join | 실행 시간이 AGM bound에 비례하는 조인 | [08](lessons/08-multiway-joins.md) |
| Generic join | — | 속성을 하나씩 정하며 모든 관련 테이블을 교집합 | [08](lessons/08-multiway-joins.md) |
| Leapfrog Triejoin | — | 정렬된 반복자들이 서로를 뛰어넘는 WCOJ | [08](lessons/08-multiway-joins.md) |
| Hash Trie Join | — | 속성 순서대로 층을 이룬 해시 트라이. 필요할 때만 펼침(Umbra) | [08](lessons/08-multiway-joins.md) |
| Factorization | — | 반복 조합을 곱 형태로 표현 | [08](lessons/08-multiway-joins.md) |
| Amdahl의 법칙 | Amdahl's law | 일부만 빨라질 때 전체 속도 향상의 한계 | [08](lessons/08-multiway-joins.md) |

## 09. UDF·네트워크

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| UDF | User-Defined Function | 사용자 정의 함수 | [09](lessons/09-udf-networking.md) |
| RBAR | Row By Agonizing Row | 행마다 따로 호출하는 느린 실행 | [09](lessons/09-udf-networking.md) |
| 인라인 | inlining | 함수 호출 자리에 본문을 펼쳐 넣기 | [09](lessons/09-udf-networking.md) |
| Froid | — | 절차형 UDF를 SQL로 바꿔 인라인(SQL Server 2019) | [09](lessons/09-udf-networking.md) |
| Apfel | — | 루프 있는 UDF를 재귀 CTE로 변환 | [09](lessons/09-udf-networking.md) |
| Wire protocol | — | 서버·클라이언트가 주고받는 메시지 형식 | [09](lessons/09-udf-networking.md) |
| Arrow / ADBC / Flight | — | 열 메모리 형식 / Arrow 기반 DB API / Arrow 전송 프로토콜 | [09](lessons/09-udf-networking.md) |
| Kernel bypass | — | DPDK·RDMA로 OS 네트워크 스택을 건너뜀 | [09](lessons/09-udf-networking.md) |
| io_uring | — | 시스템 호출을 링 버퍼로 묶는 리눅스 비동기 I/O | [09](lessons/09-udf-networking.md) |
| eBPF | — | 커널 안에서 작은 프로그램을 안전하게 실행 | [09](lessons/09-udf-networking.md) |

## 10. 옵티마이저

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 논리 / 물리 계획 | logical / physical plan | 무엇을 할지 / 어떤 알고리즘으로 할지 | [10](lessons/10-optimizer.md) |
| 휴리스틱 재작성 | heuristic rewrite | 항상 이득인 변환(pushdown, 상수 접기) | [10](lessons/10-optimizer.md) |
| 비용 기반 탐색 | cost-based search | 후보 계획의 비용을 추정해 최소 선택 | [10](lessons/10-optimizer.md) |
| System R | — | bottom-up 동적 계획법, left-deep, interesting order | [10](lessons/10-optimizer.md) |
| Cascades | — | top-down, memo, 규칙, branch-and-bound | [10](lessons/10-optimizer.md) |
| Stratified / Unified | — | 재작성 후 비용 단계 / 한 탐색 안에서 모두 | [10](lessons/10-optimizer.md) |
| Memo / Group | — | 논리적으로 같은 식들의 묶음과 최저 비용 기록 | [10](lessons/10-optimizer.md) |
| Unnesting | — | 상관 서브쿼리를 조인으로 바꿈 | [10](lessons/10-optimizer.md) |
| Adaptive QO | — | 실행 중 실측으로 계획을 고치거나 다음 실행에 반영 | [10](lessons/10-optimizer.md) |
| Plan Stitch | — | 과거 계획들의 서브플랜 실측을 조합 | [10](lessons/10-optimizer.md) |

## 11. 비용 모델

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 카디널리티 | cardinality | 연산자가 내보낼 행 수 | [11](lessons/11-cost-models.md) |
| 선택도 | selectivity | 조건을 통과하는 비율 | [11](lessons/11-cost-models.md) |
| NDV | Number of Distinct Values | 서로 다른 값의 수 | [11](lessons/11-cost-models.md) |
| 히스토그램 | histogram | 값 범위별 행 수 | [11](lessons/11-cost-models.md) |
| 균일 / 독립 / 포함 가정 | uniformity / independence / inclusion assumptions | 값이 고르다 / 열끼리 상관없다 / 작은 쪽 키는 큰 쪽에 있다 | [11](lessons/11-cost-models.md) |
| 과소추정 | underestimation | 실제보다 적게 예상. 나쁜 계획의 주원인 | [11](lessons/11-cost-models.md) |
| JOB | Join Order Benchmark | IMDB 실제 데이터로 만든 조인 순서 벤치마크(Leis 2015) | [11](lessons/11-cost-models.md) |
| HyperLogLog | — | 적은 메모리로 NDV를 근사 | [11](lessons/11-cost-models.md) |

## 12. 클라우드 웨어하우스

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Dremel / BigQuery | — | Google 분석 엔진 / 그 외부 서비스 | [12](lessons/12-cloud-warehouses.md) |
| Stage | — | 셔플 사이 실행 구간 | [12](lessons/12-cloud-warehouses.md) |
| Shuffle / Broadcast join | — | 키로 다시 나눠 보내기 / 작은 쪽을 전원에게 복사 | [12](lessons/12-cloud-warehouses.md) |
| 동적 재분할 | dynamic repartitioning | 쏠린 파티션을 실행 중 쪼갬 | [12](lessons/12-cloud-warehouses.md) |
| Capacitor | — | BigQuery 열 파일 형식 | [12](lessons/12-cloud-warehouses.md) |
| Photon | — | Spark executor 안의 C++ 벡터화 엔진 | [12](lessons/12-cloud-warehouses.md) |
| Micro-adaptivity | — | 배치마다 데이터 특성(ASCII, NULL 없음)에 맞춘 빠른 경로 | [12](lessons/12-cloud-warehouses.md) |
| Virtual warehouse | — | Snowflake 계산 노드 묶음 | [12](lessons/12-cloud-warehouses.md) |
| Micro-partition | — | Snowflake 불변 저장 파일. min/max로 건너뜀 | [12](lessons/12-cloud-warehouses.md) |
| Consistent hashing | — | 노드 변화 시 약 1/N만 옮기는 배정 | [12](lessons/12-cloud-warehouses.md) |

## 13. DuckDB·Yellowbrick·Redshift

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 임베디드 DB | embedded database | 앱 프로세스 안에서 라이브러리로 실행 | [13](lessons/13-duckdb-yellowbrick-redshift.md) |
| Unified vector format | — | flat·constant·dictionary·sequence 네 가지 벡터 표현 | [13](lessons/13-duckdb-yellowbrick-redshift.md) |
| Replacement scan | — | SQL에서 DataFrame 변수를 테이블처럼 읽기 | [13](lessons/13-duckdb-yellowbrick-redshift.md) |
| Huge page / THP | — | 2MB 페이지 / 커널이 자동으로 만드는 huge page(DB에는 비추천) | [13](lessons/13-duckdb-yellowbrick-redshift.md) |
| Rendezvous(HRW) hashing | — | hash(파일, 워커)가 가장 큰 워커에 배정 | [13](lessons/13-duckdb-yellowbrick-redshift.md) |
| SORTKEY / DISTKEY | sort key / distribution key | Redshift 정렬 키(건너뛰기) / 분배 키(노드 배치) | [13](lessons/13-duckdb-yellowbrick-redshift.md) |
| AZ64 | Amazon Redshift numeric encoding | Redshift의 숫자·날짜 전용 인코딩 | [13](lessons/13-duckdb-yellowbrick-redshift.md) |
| AQUA | Advanced Query Accelerator | Redshift 저장 계층 옆 하드웨어 가속 | [13](lessons/13-duckdb-yellowbrick-redshift.md) |
| ATO | Automatic Table Optimization | Redshift 자동 테이블 최적화 | [13](lessons/13-duckdb-yellowbrick-redshift.md) |
