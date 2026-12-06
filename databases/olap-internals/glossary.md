# 15-721 OLAP 내부 구조 쉬운 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의 순서대로 묶었습니다. 15-445 기초 용어(페이지, 버퍼 풀, B+트리, 2PL 등)는 [DB 내부 구조 용어 사전](../db-internals/glossary.md)을 보세요.

## 00. 현대 OLAP 시스템

| 용어 | 쉬운 뜻 |
| --- | --- |
| OLTP / OLAP | 한 건씩 넣고 고치는 업무 처리 / 많이 훑어서 집계하는 분석 |
| 데이터 웨어하우스 | 분석용으로 정리해 모아 둔 DB. 적재 전에 정제(ETL) |
| 데이터 레이크 | 형식 상관없이 객체 저장소에 일단 쌓아 둔 파일 더미 |
| 레이크하우스 | 레이크의 파일(Parquet) 위에 테이블 형식(Iceberg·Delta)과 SQL 엔진을 얹은 구조 |
| Shared-nothing | 노드마다 자기 디스크. 데이터 위치가 곧 계산 위치 |
| Shared-disk | 모든 노드가 같은 저장소(S3 등)를 읽음. 컴퓨트와 저장을 따로 늘림 |
| 컴퓨트·저장 분리 | 계산 노드를 끄고 켜도 데이터는 객체 저장소에 남아 있는 구조 |
| 카탈로그 | 테이블 이름 → 파일 목록·스키마·통계를 기록한 메타데이터 저장소 |
| 객체 저장소 | S3·GCS·ADLS. 파일 전체 쓰기, 범위 읽기, 높은 지연·높은 처리량 |

## 01. 저장 레이아웃

| 용어 | 쉬운 뜻 |
| --- | --- |
| NSM(행 저장) | 한 행의 모든 열을 붙여 저장 |
| DSM(열 저장) | 한 열의 값을 모두 붙여 저장 |
| PAX | 행 묶음(row group)으로 자른 뒤 그 안에서 열 저장. Parquet·ORC의 구조 |
| Row group | 행 묶음. 병렬 처리·건너뛰기 단위 |
| Column chunk / Page | row group 안 한 열의 데이터 / 그 안의 압축·인코딩 단위 |
| Footer | 파일 끝 메타데이터: 스키마, row group 위치, 통계 |
| Zone map | 묶음별 최솟값·최댓값. 조건과 겹치지 않으면 통째로 건너뜀 |
| Projection pushdown | 필요한 열만 읽기 |
| Granule | ClickHouse의 건너뛰기 단위(기본 8,192행) |

## 02. 인코딩·압축

| 용어 | 쉬운 뜻 |
| --- | --- |
| 경량 인코딩 | 타입을 알고 하는 빠른 변환(사전, RLE, 비트 패킹, delta, FOR) |
| 사전(dictionary) 인코딩 | 값 목록을 따로 두고 열에는 번호만 저장 |
| RLE | 같은 값이 이어지면 (값, 반복 수)로 저장 |
| 비트 패킹 | 값의 최댓값에 맞는 비트 수만 사용 |
| FOR(frame of reference) | 기준값을 빼고 작은 차이만 저장 |
| Delta | 앞 값과의 차이를 저장. 정렬된 값에 유리 |
| FSST | 짧은 문자열용 심볼 테이블 압축. 압축된 채로 비교 가능 |
| ALP | 실수(double)용 경량 인코딩 |
| BtrBlocks / FastLanes | 인코딩을 자동 선택·연쇄 적용하는 연구 / SIMD 친화 레이아웃 |
| Shredding(Dremel) | 중첩 데이터를 repetition·definition level과 함께 열로 분해 |
| 중량 압축 | 범용 바이트 압축(zstd, LZ4, snappy) |

## 03. 실행 모델

| 용어 | 쉬운 뜻 |
| --- | --- |
| Iterator(Volcano) 모델 | 연산자가 `next()`로 한 행씩 주고받음 |
| Materialization 모델 | 연산자가 결과 전체를 한 번에 넘김 |
| Vectorized 모델 | 1,000~2,000행 벡터 단위로 주고받음 |
| Pull / Push | 위에서 아래로 달라고 함 / 아래에서 위로 밀어 올림 |
| 파이프라인 | 중간 결과를 쌓지 않고 이어지는 연산자 묶음. 블로킹 연산자에서 끊김 |
| Selection vector | 필터를 통과한 위치 목록. 데이터를 옮기지 않고 표시만 |
| 분기 예측 실패 | CPU가 `if` 결과를 잘못 짐작해 파이프라인을 비우는 비용 |
| Branchless | `if` 대신 계산으로 같은 일을 함 |
| Exchange 연산자 | 병렬 실행에서 데이터를 모으거나(gather) 나누는(repartition) 연산자 |

## 04. 벡터화·SIMD

| 용어 | 쉬운 뜻 |
| --- | --- |
| SIMD | 명령 하나로 값 여러 개를 처리 |
| 레인 | SIMD 레지스터 안 값 하나의 자리 |
| AVX2 / AVX-512 | 256비트 / 512비트 x86 SIMD 확장 |
| Mask 레지스터 | 레인별 on/off. AVX-512부터 |
| Compress / Expand | mask가 켜진 레인만 앞으로 모으기 / 펼치기 |
| Gather / Scatter | 여러 위치에서 한 번에 읽기 / 쓰기 |
| Downclocking | 무거운 AVX-512 명령 때문에 CPU 클럭이 내려감 |
| ROF | Relaxed Operator Fusion. 융합한 루프 사이에 작은 버퍼를 둬 SIMD 레인을 채움 |
| Bit slicing | 값을 비트 위치별로 저장해 비트 연산으로 비교·집계 |

## 05. 컴파일·코드 생성

| 용어 | 쉬운 뜻 |
| --- | --- |
| 해석(interpretation) | 표현식 트리를 행마다 따라가며 계산 |
| 코드 생성 | 쿼리 전용 코드를 만들어 기계어로 컴파일 |
| Transpilation | 쿼리 → C/C++ 소스 → 외부 컴파일러(HIQUE, Redshift) |
| JIT / LLVM IR | 실행 중 메모리 안에서 컴파일 / 그때 쓰는 중간 언어 |
| 연산자 융합 | 파이프라인의 연산자들을 루프 하나로 합침(HyPer) |
| 적응형 실행 | 인터프리터로 시작하고 컴파일이 끝나면 교체 |
| Expression fusion | 한 연산자 안의 표현식만 합침(Photon) |
| 컴파일 캐시 | 같은 모양 쿼리 조각의 컴파일 결과 재사용 |

## 06. 스케줄링

| 용어 | 쉬운 뜻 |
| --- | --- |
| 워커 | 태스크를 실행하는 스레드(코어당 하나) |
| 태스크 | 파이프라인 하나를 데이터 일부에 실행하는 일 |
| Morsel | 약 10만 행 데이터 조각. 워커가 하나씩 가져감 |
| Work stealing | 할 일이 없으면 다른 워커(다른 NUMA 노드)의 일을 가져옴 |
| Straggler | 혼자 늦게 끝나는 태스크 |
| NUMA | 소켓마다 가까운 메모리가 있는 구조 |
| Stride scheduling | Umbra의 우선순위 기반 스케줄링. 오래 걸린 쿼리 우선순위를 낮춤 |
| 협력적 스케줄링 | 작업이 안전한 지점에서 스스로 양보(SQL Server SQLOS) |

## 07. 병렬 해시 조인

| 용어 | 쉬운 뜻 |
| --- | --- |
| Build / Probe | 작은 쪽으로 해시 테이블 만들기 / 큰 쪽으로 찾기 |
| Radix partition | 해시값 하위 비트로 파티션을 나눔. 히스토그램·prefix sum으로 위치를 미리 계산 |
| No-partition 조인 | 공유 해시 테이블 하나에 모두 build |
| Linear probing | 충돌하면 다음 슬롯 |
| Robin Hood | 더 멀리 밀려난 키가 자리를 차지해 최악 거리를 줄임 |
| Hopscotch / Cuckoo | 이웃 범위 보장 / 해시 2개로 쫓아내기 |
| 채움 비율 | 키 수 / 슬롯 수 |
| Grace hash join | 파티션을 디스크로 내려 메모리보다 큰 build를 처리 |
| Dynamic filter | build 결과로 probe 쪽 스캔을 미리 거름 |

## 08. 다중 조인

| 용어 | 쉬운 뜻 |
| --- | --- |
| 순환 쿼리 | 조인 조건이 고리를 이루는 쿼리(삼각형 등) |
| AGM bound | 입력 크기로 계산한 출력 최대 크기 |
| WCOJ | 실행 시간이 AGM bound에 비례하는 조인 |
| Generic join | 속성을 하나씩 정하며 모든 관련 테이블을 교집합 |
| Leapfrog Triejoin | 정렬된 반복자들이 서로를 뛰어넘는 WCOJ |
| Hash Trie Join | 속성 순서대로 층을 이룬 해시 트라이. 필요할 때만 펼침(Umbra) |
| Factorization | 반복 조합을 곱 형태로 표현 |
| Amdahl의 법칙 | 일부만 빨라질 때 전체 속도 향상의 한계 |

## 09. UDF·네트워크

| 용어 | 쉬운 뜻 |
| --- | --- |
| UDF | 사용자 정의 함수 |
| RBAR | 행마다 따로 호출하는 느린 실행 |
| 인라인 | 함수 호출 자리에 본문을 펼쳐 넣기 |
| Froid | 절차형 UDF를 SQL로 바꿔 인라인(SQL Server 2019) |
| Apfel | 루프 있는 UDF를 재귀 CTE로 변환 |
| Wire protocol | 서버·클라이언트가 주고받는 메시지 형식 |
| Arrow / ADBC / Flight | 열 메모리 형식 / Arrow 기반 DB API / Arrow 전송 프로토콜 |
| Kernel bypass | DPDK·RDMA로 OS 네트워크 스택을 건너뜀 |
| io_uring | 시스템 호출을 링 버퍼로 묶는 리눅스 비동기 I/O |
| eBPF | 커널 안에서 작은 프로그램을 안전하게 실행 |

## 10. 옵티마이저

| 용어 | 쉬운 뜻 |
| --- | --- |
| 논리 / 물리 계획 | 무엇을 할지 / 어떤 알고리즘으로 할지 |
| 휴리스틱 재작성 | 항상 이득인 변환(pushdown, 상수 접기) |
| 비용 기반 탐색 | 후보 계획의 비용을 추정해 최소 선택 |
| System R | bottom-up 동적 계획법, left-deep, interesting order |
| Cascades | top-down, memo, 규칙, branch-and-bound |
| Stratified / Unified | 재작성 후 비용 단계 / 한 탐색 안에서 모두 |
| Memo / Group | 논리적으로 같은 식들의 묶음과 최저 비용 기록 |
| Unnesting | 상관 서브쿼리를 조인으로 바꿈 |
| Adaptive QO | 실행 중 실측으로 계획을 고치거나 다음 실행에 반영 |
| Plan Stitch | 과거 계획들의 서브플랜 실측을 조합 |

## 11. 비용 모델

| 용어 | 쉬운 뜻 |
| --- | --- |
| 카디널리티 | 연산자가 내보낼 행 수 |
| 선택도 | 조건을 통과하는 비율 |
| NDV | 서로 다른 값의 수 |
| 히스토그램 | 값 범위별 행 수 |
| 균일 / 독립 / 포함 가정 | 값이 고르다 / 열끼리 상관없다 / 작은 쪽 키는 큰 쪽에 있다 |
| 과소추정 | 실제보다 적게 예상. 나쁜 계획의 주원인 |
| JOB | IMDB 실제 데이터로 만든 조인 순서 벤치마크(Leis 2015) |
| HyperLogLog | 적은 메모리로 NDV를 근사 |

## 12. 클라우드 웨어하우스

| 용어 | 쉬운 뜻 |
| --- | --- |
| Dremel / BigQuery | Google 분석 엔진 / 그 외부 서비스 |
| Stage | 셔플 사이 실행 구간 |
| Shuffle / Broadcast join | 키로 다시 나눠 보내기 / 작은 쪽을 전원에게 복사 |
| 동적 재분할 | 쏠린 파티션을 실행 중 쪼갬 |
| Capacitor | BigQuery 열 파일 형식 |
| Photon | Spark executor 안의 C++ 벡터화 엔진 |
| Micro-adaptivity | 배치마다 데이터 특성(ASCII, NULL 없음)에 맞춘 빠른 경로 |
| Virtual warehouse | Snowflake 계산 노드 묶음 |
| Micro-partition | Snowflake 불변 저장 파일. min/max로 건너뜀 |
| Consistent hashing | 노드 변화 시 약 1/N만 옮기는 배정 |

## 13. DuckDB·Yellowbrick·Redshift

| 용어 | 쉬운 뜻 |
| --- | --- |
| 임베디드 DB | 앱 프로세스 안에서 라이브러리로 실행 |
| Unified vector format | flat·constant·dictionary·sequence 네 가지 벡터 표현 |
| Replacement scan | SQL에서 DataFrame 변수를 테이블처럼 읽기 |
| Huge page / THP | 2MB 페이지 / 커널이 자동으로 만드는 huge page(DB에는 비추천) |
| Rendezvous(HRW) hashing | hash(파일, 워커)가 가장 큰 워커에 배정 |
| SORTKEY / DISTKEY | Redshift 정렬 키(건너뛰기) / 분배 키(노드 배치) |
| AZ64 | Redshift의 숫자·날짜 전용 인코딩 |
| AQUA | Redshift 저장 계층 옆 하드웨어 가속 |
| ATO | Redshift 자동 테이블 최적화 |
