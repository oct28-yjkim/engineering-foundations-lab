# 공식 벤치마크 상세 — 목적·워크로드 모델·지표·데이터 얻는 법

[벤치마크 지도](README.md) · [결과 읽는 법과 함정](reading-results.md)

**한 줄 요약:** 공식 벤치마크는 크게 세 부류입니다. ① **표준 단체가 규칙과 감사를 운영**하는 것(TPC, LDBC), ② **DB에 딸려 오는 도구**(pgbench, sysbench, YCSB, OpenSearch Benchmark), ③ **회사나 커뮤니티가 공개 비교표를 운영**하는 것(ClickBench, db-benchmark, ANN-Benchmarks, VectorDBBench, OpenMessaging Benchmark). ①은 결과의 신뢰도가 높지만 재현 비용이 크고, ②는 내 환경에서 바로 돌리기 좋으며, ③은 넓은 비교표를 주지만 **운영 주체의 제품이 유리한 조건인지** 확인해야 합니다.

| 부류 | 결과 게시 조건 | 장점 | 주의 |
| --- | --- | --- | --- |
| 표준·감사 (TPC, LDBC) | 독립 감사 통과, 전체 공개 보고서(FDR) | 규칙 위반이 걸러짐, 가격 대비 성능까지 공개 | 대부분 하드웨어·DB 벤더가 낸 최고 구성. 내 규모와 거리가 멂 |
| DB 동봉 도구 | 없음 (누구나 실행) | 설치 쉬움, 조건을 마음대로 바꿈 | "TPC-B 유사"처럼 표준과 **같지 않음**. 공식 결과로 부르면 안 됨 |
| 공개 비교표 | 운영자가 PR을 받아 게시 | 수십 개 시스템을 한 표로 | 운영 주체의 제품, 튜닝 정도, 하드웨어가 제각각 |

## 1. TPC (Transaction Processing Performance Council)

TPC는 DB·하드웨어 벤더들이 만든 비영리 표준 단체입니다. 사양서(spec)가 규칙을 정하고, 공식 결과는 감사인이 확인한 **전체 공개 보고서**와 함께 게시됩니다. 현행 버전은 [현행 사양 페이지](https://www.tpc.org/tpc_documents_current_versions/current_specifications5.asp)에서 확인합니다(2026-12 기준 TPC-C 5.11.0, TPC-E 1.14.0, TPC-H 3.0.1, TPC-DS 4.0.0). TPC-H·TPC-DS·TPC-E는 같은 페이지에서 데이터 생성 도구(dbgen, dsdgen 등)를 신청해 받습니다. TPC-C는 공식 도구 코드가 없고 사양서만 있어서, 실무에서는 [HammerDB](https://www.hammerdb.com/)(TPROC-C) 같은 파생 구현을 씁니다.

| 벤치마크 | 업무 모델 | 워크로드 | 주 지표 | 이 저장소 LAB |
| --- | --- | --- | --- | --- |
| TPC-C | 도매 회사 주문 처리 (창고 → 지역 → 고객) | 트랜잭션 5종: New-Order, Payment, Order-Status, Delivery, Stock-Level. 대부분이 New-Order와 Payment. 사람의 입력·생각 시간(keying/think time)을 포함한 **open loop에 가까운 모델**이라 창고 수를 늘려야 처리량을 늘릴 수 있음 | **tpmC**(분당 New-Order 완료 수), $/tpmC | MySQL LAB의 TPC-C 유사(sysbench-tpcc) 명령, 미실행 |
| TPC-E | 증권사 (고객·계좌·거래·시장) | 읽기 비중이 높은 10여 종 트랜잭션, TPC-C보다 현실적인 스키마 | tpsE, $/tpsE | 없음 (Windows·상용 DB 위주로 제출) |
| TPC-H | 부품 공급 의사결정 (8개 테이블) | 즉석 분석 쿼리 22개 + 갱신 함수 2개. 한 스트림으로 순서대로 도는 **Power test**와 여러 스트림 동시 실행 **Throughput test** | **QphH@Size**(두 시험의 기하평균), $/QphH | DuckDB LAB의 `tpch` 확장 경로 (설치 차단으로 미실행) |
| TPC-DS | 소매 (점포·카탈로그·웹 판매, 별·눈송이 스키마) | 쿼리 99개, 데이터 유지보수 포함 | QphDS@SF | 없음 (TPC-H 다음 단계로 소개만) |

**TPC-H의 SF:** SF1은 원시 데이터 약 1GB, `lineitem` 약 600만 행입니다. 공식 결과는 SF100(100GB)부터 SF100000까지 정해진 크기에서만 게시합니다. SF1 결과는 학습용입니다.

**"TPC 유사"라는 말:** TPC 이름이나 지표명(tpmC, QphH)은 감사를 거친 결과에만 쓸 수 있습니다. pgbench(TPC-B 유사), sysbench-tpcc(TPC-C 유사), HammerDB TPROC-C/H처럼 이름을 바꾼 이유가 이것입니다. [sysbench-tpcc README](https://github.com/Percona-Lab/sysbench-tpcc)도 "TPC-C 구현이 아니며 생각 시간을 지키지 않는 closed loop 경합 벤치마크"라고 밝힙니다.

## 2. DB에 딸린 도구

### pgbench (PostgreSQL)

[pgbench](https://www.postgresql.org/docs/current/pgbench.html)는 PostgreSQL 배포판에 들어 있습니다. 기본 내장 스크립트 `tpcb-like`는 TPC-B를 흉내 낸 트랜잭션 하나(계좌 잔액 UPDATE → SELECT → 창구 UPDATE → 지점 UPDATE → 이력 INSERT)를 반복합니다. 스케일 팩터 1 = `pgbench_accounts` 10만 행, **지점(branches)은 스케일당 1행**이라 클라이언트 수가 스케일보다 크면 지점 행 잠금에서 경합합니다. `select-only`(점 조회만), `simple-update`도 내장이며 `-f`로 직접 쓴 스크립트를 돌릴 수 있습니다. 지표는 TPS와 평균 지연이고, `-l`로 트랜잭션별 로그를 남기면 분위수를 직접 계산합니다.

### sysbench (MySQL·PostgreSQL)

[sysbench](https://github.com/akopytov/sysbench)는 Lua 스크립트로 워크로드를 정의하는 범용 도구입니다. `oltp_read_write`는 한 트랜잭션에 점 조회 10개, 범위 조회 4종, UPDATE 2개, DELETE 1개, INSERT 1개(+BEGIN/COMMIT = 쿼리 20개)를 보냅니다. `oltp_read_only`, `oltp_point_select`, `oltp_update_index` 등이 같이 들어 있습니다. MySQL과 PostgreSQL 드라이버를 지원하고 지연은 백분위(`--percentile`)로 출력합니다. TPC-C 유사 워크로드는 Percona의 [sysbench-tpcc](https://github.com/Percona-Lab/sysbench-tpcc) 스크립트를 씁니다.

### YCSB (키-값·NoSQL)

[YCSB](https://github.com/brianfrankcooper/YCSB)(Yahoo! Cloud Serving Benchmark)는 레코드 하나를 키로 읽고 쓰는 단순 연산의 비율로 워크로드를 정의합니다. 표준 워크로드는 A(읽기 50·갱신 50), B(읽기 95·갱신 5), C(읽기 100), D(최근 삽입 위주 읽기), E(짧은 범위 스캔), F(읽고-수정-쓰기)입니다. 키 분포를 uniform·zipfian·latest로 바꿀 수 있어 **핫 키**의 영향을 보기 좋습니다. MongoDB·Cassandra·Redis·JDBC(PostgreSQL·MySQL) 바인딩이 있습니다. 이 저장소에는 해당 DB 코스가 없어 LAB을 두지 않았습니다.

### OpenSearch Benchmark

[OpenSearch Benchmark](https://docs.opensearch.org/latest/benchmark/)(OSB)는 OpenSearch 프로젝트의 공식 측정 도구입니다(Elasticsearch Rally에서 갈라짐). **워크로드**(인덱스 매핑 + 문서 코퍼스 + 작업 일정)를 [공식 워크로드 저장소](https://github.com/opensearch-project/opensearch-benchmark-workloads)에서 받아 실행합니다(`http_logs`, `nyc_taxis`, `geonames`, `big5`, 벡터 검색 등). 지표로 처리량과 함께 **latency**(대기 포함)와 **service time**(서버 처리만)을 따로 보고합니다. 차이는 [결과 읽는 법](reading-results.md#4-closed-loop와-coordinated-omission)에서 다룹니다.

## 3. 공개 비교표

### ClickBench (분석 DB)

[ClickBench](https://github.com/ClickHouse/ClickBench)는 ClickHouse사가 운영합니다. 실제 웹 분석 로그를 익명화한 **평탄 테이블 하나**(`hits`, 99,997,497행)에 쿼리 43개를 돌립니다. 각 쿼리를 3번 실행해 1회차를 cold, 2·3회차를 hot으로 봅니다. 진짜 cold는 OS 페이지 캐시와 DB 캐시를 모두 비우고 DB를 재시작해야 하며, 페이지 캐시만 비운 결과는 `no-cold` 태그를 붙입니다. README의 한계 절이 스스로 밝히듯 **조인 없는 단일 테이블, 단일 노드 위주, 동시 쿼리 없음**입니다. [결과 사이트](https://benchmark.clickhouse.com/)

### Star Schema Benchmark (SSB)

SSB는 O'Neil 등이 TPC-H를 별 스키마(사실 테이블 `lineorder` + 차원 4개)로 바꾼 학술 벤치마크입니다. 쿼리 13개가 4개 묶음(flight)으로 나뉘며, 묶음 안에서 뒤로 갈수록 조건이 좁아집니다. SF1 = `lineorder` 600만 행. ClickHouse 문서는 조인을 미리 펼친 `lineorder_flat` 테이블과 그 버전의 쿼리를 제공합니다. [ClickHouse SSB 예제](https://clickhouse.com/docs/getting-started/example-datasets/star-schema) · [원본 생성기 ssb-dbgen](https://github.com/vadimtk/ssb-dbgen)

### db-benchmark (데이터프레임·임베디드 분석)

H2O.ai가 시작하고 2023년부터 DuckDB Labs가 이어서 운영하는 [db-benchmark](https://duckdblabs.github.io/db-benchmark/)는 pandas·Polars·data.table·Spark·DuckDB·ClickHouse 등을 **groupby 10문항**과 **join 5문항**으로 비교합니다. 데이터는 0.5GB(1천만 행)·5GB(1억 행)·50GB(10억 행) 세 크기이고, 그룹 수(K)와 결측 비율을 바꾼 변형이 있습니다. 결과를 클라이언트로 가져오지 않고 **결과 테이블을 만들기까지**를 잽니다. [운영 이관 공지(DuckDB 블로그)](https://duckdb.org/2023/04/14/h2oai.html) · [원본 저장소](https://github.com/duckdblabs/db-benchmark)

### LDBC Social Network Benchmark (그래프)

[LDBC](https://ldbcouncil.org/)는 그래프 DB 업계의 표준 단체로, TPC처럼 **감사된 공식 결과**를 게시합니다. [SNB](https://ldbcouncil.org/benchmarks/snb/)는 Spark 기반 Datagen이 만든 소셜 네트워크(Person, KNOWS, Post, Comment, Forum, Tag…) 위에서 두 워크로드를 정의합니다.

| 워크로드 | 성격 | 쿼리 |
| --- | --- | --- |
| Interactive | 짧은 읽기 + 갱신이 섞인 트랜잭션형. 정해진 속도로 요청(시간 압축 비율)하고 지연 한도를 지켜야 함 | 복합 읽기 IC1~IC14, 짧은 읽기 IS1~IS7, 삽입·삭제 |
| BI (Business Intelligence) | 그래프 전체를 훑는 분석형 | BI 쿼리 20개 + 일괄 갱신 |

스케일 팩터는 SF0.1·1·3·10·30·100… 처럼 커집니다. 구현과 드라이버는 [ldbc 깃허브](https://github.com/ldbc)에 있습니다(Neo4j Cypher 구현 포함). 설계 배경은 [Interactive v2 논문](https://arxiv.org/abs/2307.04820)에 정리되어 있습니다.

### ANN-Benchmarks와 VectorDBBench (벡터 검색)

[ANN-Benchmarks](https://ann-benchmarks.com/)는 근사 최근접 이웃(ANN) 알고리즘을 같은 데이터로 비교하는 학술 프로젝트입니다. 데이터는 HDF5 파일 하나에 `train`(인덱싱할 벡터), `test`(쿼리), `neighbors`(정답 이웃 번호)가 들어 있습니다(예: `glove-100-angular`, `sift-128-euclidean`, `fashion-mnist-784-euclidean`). 결과는 **recall(정답 이웃을 얼마나 찾았나) ↔ QPS** 곡선이며, 쿼리는 1개 스레드로 하나씩 보냅니다. 코드는 [github.com/erikbern/ann-benchmarks](https://github.com/erikbern/ann-benchmarks)입니다.

[VectorDBBench](https://github.com/zilliztech/VectorDBBench)는 Milvus를 만드는 Zilliz가 운영하며, 라이브러리가 아닌 **DB 서버**(Milvus, Qdrant, Weaviate, pgvector, OpenSearch, Elasticsearch 등)를 비교합니다. 필터 검색, 동시 쿼리, 적재 시간, 스트리밍 삽입 중 검색 같은 운영 시나리오가 들어 있습니다. 운영 주체가 경쟁 제품 회사라는 점을 기억하고, 각 DB의 인덱스 파라미터가 결과표에 어떻게 적혀 있는지 확인합니다.

### OpenMessaging Benchmark (메시징·스트리밍)

[OpenMessaging Benchmark](https://openmessaging.cloud/docs/benchmarks/)(OMB)는 Linux Foundation 산하 OpenMessaging 프로젝트의 프레임워크로, Kafka·Pulsar·RabbitMQ·NATS 등을 같은 워크로드 YAML(토픽 수, 파티션 수, 메시지 크기, 생산 속도, 소비자 수)로 비교합니다. 생산자·소비자를 **별도 워커 서버**에 띄우고, 정해진 속도로 보내면서 발행 지연과 **종단 간(end-to-end) 지연** 분위수를 기록합니다. 공식 배포 방식은 Terraform + Ansible로 클라우드에 클러스터를 만드는 것이라, 로컬 LAB에서는 Kafka 동봉 도구로 같은 개념을 연습합니다. 코드는 [github.com/openmessaging/benchmark](https://github.com/openmessaging/benchmark)입니다.

## 4. 어떤 벤치마크를 고를까

| 알고 싶은 것 | 고를 것 |
| --- | --- |
| 내 OLTP 설정 변경(fsync, 커넥션 수, 인덱스)의 효과 | pgbench / sysbench (짧게, 여러 번) |
| 벤더 간 OLTP 하드웨어·가격 비교 | TPC-C·TPC-E 공식 결과 (FDR까지 읽기) |
| 분석 엔진의 스캔·집계 속도 | ClickBench(단일 테이블), SSB(별 스키마) |
| 조인·옵티마이저 품질 | TPC-H·TPC-DS, JOB([OLAP 11강](../olap-internals/lessons/11-cost-models.md)) |
| 데이터프레임 대체 후보 | db-benchmark |
| 그래프 순회 지연 | LDBC SNB Interactive |
| 벡터 검색 정확도와 속도의 교환 | ANN-Benchmarks(알고리즘), VectorDBBench(서버) |
| 검색 클러스터 용량 | OpenSearch Benchmark 공식 워크로드 + 내 데이터로 만든 워크로드 |
| 메시징 처리량·종단 지연 | OpenMessaging Benchmark |

**무엇을 고르든 마지막에는 내 워크로드로 다시 잽니다.** 공식 벤치마크는 "엔진이 이런 일에 어떤 성향인가"를 알려 주고, 내 서비스의 용량은 내 쿼리·데이터 분포·동시성으로만 확인됩니다.
