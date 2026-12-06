# DB 벤치마크 — 공식 자료 지도와 재현 LAB

[데이터베이스](../README.md) › 벤치마크

**한 줄 요약:** DB 벤치마크는 "어떤 일을(워크로드), 어떤 크기로(스케일), 어떤 규칙으로(측정 방법) 시켜서, 무엇을(지표) 셌는가"의 묶음입니다. 공식 벤치마크의 숫자를 읽을 때도, 내 PC에서 재현할 때도 이 네 가지를 먼저 확인합니다. 이 폴더는 공식 벤치마크를 소개하고, 각 DB 코스의 **재현 LAB**으로 연결합니다.

| 문서 | 내용 |
| --- | --- |
| 이 페이지 | 벤치마크 지도, DB별로 무엇을 돌리면 되는지, LAB 위치 |
| [공식 벤치마크 상세](standards.md) | TPC-C·E·H·DS, pgbench, sysbench, YCSB, ClickBench, db-benchmark, SSB, LDBC SNB, ANN-Benchmarks, VectorDBBench, OpenMessaging Benchmark, OpenSearch Benchmark: 목적·워크로드 모델·지표·공식 결과·데이터 얻는 법 |
| [결과 읽는 법과 함정](reading-results.md) | tpmC·QphH·분위수 지연·recall 같은 지표 정의, 공식 결과를 읽는 순서, 벤더 조건·캐시·스케일 팩터 같은 함정. 각 함정마다 LAB에서 실제로 잰 증거 |

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 워크로드 | 시험 문제지 | 어떤 쿼리·트랜잭션을 어떤 비율로 보내는가 (예: TPC-C의 주문 45%, 결제 43%…) |
| 스케일 팩터(SF) | 문제지 분량 | 데이터 크기 배수. TPC-H SF1 ≈ 1GB, SSB SF1 = lineorder 600만 행 |
| 처리량 | 시간당 푼 문제 수 | TPS, QPS, tpmC, QphH, docs/s, msg/s |
| 지연 분위수 | 가장 늦게 푼 학생들 | p50 = 절반이 이보다 빠름, p99 = 100번 중 가장 느린 1번 근처 |
| closed loop / open loop | 답안 내야 다음 문제 / 시간 맞춰 문제 배부 | 응답을 받아야 다음 요청(closed) vs 정해진 속도로 요청(open). 지연 해석이 달라짐 |
| cold / hot | 아침 첫 문제 / 몸 푼 뒤 | 캐시가 빈 상태의 첫 실행 vs 캐시가 찬 뒤 반복 실행 |
| 감사(audit) | 시험 감독관 | TPC·LDBC 공식 결과는 독립 감사인이 규칙 준수를 확인해야 게시됨 |

## 2. 벤치마크 지도

**그림 0-1. 논리 구조: 워크로드 유형별 벤치마크 도구 지도**

```mermaid
flowchart LR
    subgraph OLTP["트랜잭션 (짧은 읽기·쓰기)"]
        TPCC["TPC-C / TPC-E<br/>(공식·감사)"]
        PGB["pgbench<br/>(TPC-B 유사)"]
        SB["sysbench oltp_*<br/>sysbench-tpcc"]
        YCSB["YCSB<br/>(키-값 A~F)"]
    end
    subgraph OLAP["분석 (큰 스캔·집계·조인)"]
        TPCH["TPC-H / TPC-DS<br/>(공식·감사)"]
        SSB["SSB<br/>(별 스키마 13쿼리)"]
        CB["ClickBench<br/>(평탄 테이블 43쿼리)"]
        DBB["db-benchmark<br/>(groupby·join)"]
    end
    subgraph OTHER["그래프·벡터·검색·스트리밍"]
        LDBC["LDBC SNB<br/>(공식·감사)"]
        ANN["ANN-Benchmarks<br/>VectorDBBench"]
        OSB["OpenSearch Benchmark"]
        OMB["OpenMessaging<br/>Benchmark"]
    end
    PGB --> PG[("PostgreSQL")]
    SB --> MY[("MySQL")]
    SSB --> CH[("ClickHouse")]
    SSB --> DK[("DuckDB")]
    DBB --> DK
    LDBC --> NJ[("Neo4j")]
    ANN --> QD[("Qdrant")]
    OSB --> OS[("OpenSearch")]
    OMB --> KF[("Kafka")]
```

## 3. DB별로 무엇을 돌리나: 재현 LAB

모든 LAB은 **로컬 Docker + 작은 스케일**이라 비용이 들지 않습니다(전기료 제외, 클라우드 사용 없음). 순서는 공통으로 **설치 → 데이터 생성 → 실행 → 결과 해석 → 조건 하나 바꿔 다시 → 정리**입니다. 각 LAB의 숫자는 이 저장소 작성 환경(4 vCPU·16GB 클라우드 컨테이너, Docker 29.9)에서 2026-12-06에 실제로 잰 값입니다. 내 PC에서는 숫자가 달라도 됩니다. 비교할 것은 **조건을 바꿨을 때의 변화 방향과 크기**입니다.

| DB | 공식·표준 벤치마크 | LAB에서 실제로 돌리는 것 | 바꿔 보는 조건 | LAB |
| --- | --- | --- | --- | --- |
| PostgreSQL | TPC-C(HammerDB), pgbench | `pgbench` TPC-B 유사·select-only, 로그로 p50/p95/p99 계산 | 클라이언트 수, `synchronous_commit`, 스케일 < 클라이언트(행 잠금 경합) | [PostgreSQL 벤치마크 LAB](../postgresql/labs/benchmark.md) |
| MySQL | TPC-C, sysbench | `sysbench oltp_read_write`·`oltp_read_only` | 스레드 수, `innodb_flush_log_at_trx_commit`·`sync_binlog`, CPU 한도 | [MySQL 벤치마크 LAB](../mysql/labs/benchmark.md) |
| ClickHouse | ClickBench, SSB, TPC-H | SSB 13개 쿼리(SF1·SF10), ClickBench식 cold/hot 3회 | 스케일 팩터, `max_threads`, 캐시 비우기 | [ClickHouse 벤치마크 LAB](../clickhouse/labs/benchmark.md) |
| DuckDB | db-benchmark, TPC-H(`tpch` 확장), ClickBench | db-benchmark groupby 10문항, ClickHouse와 **같은 데이터**로 SSB | 스레드 수, 메모리 DB vs 파일 DB, Parquet 직접 조회, 결과 전송 포함 여부 | [DuckDB 벤치마크 LAB](../duckdb/labs/benchmark.md) |
| Neo4j | LDBC SNB Interactive·BI | SNB 모양 소셜 그래프로 IS1·IC2·IC9·IC13 지연 분위수 | 인덱스 유무, JVM 워밍업, 드라이버 왕복 바닥값 | [Neo4j 벤치마크 LAB](../neo4j/labs/benchmark.md) |
| Qdrant | ANN-Benchmarks, VectorDBBench | recall@10 ↔ QPS 곡선 (`hnsw_ef` 값별), ANN-Benchmarks HDF5 파일 로더 | `m`·`ef_construct`, int8 양자화, 작은 컬렉션의 인덱싱 생략 | [Qdrant 벤치마크 LAB](../../search/qdrant/labs/benchmark.md) |
| OpenSearch | OpenSearch Benchmark(`http_logs` 등 공식 워크로드) | `opensearch-benchmark`에 로컬 합성 로그 워크로드 | 목표 처리량(`target-throughput`), latency vs service time | [OpenSearch 벤치마크 LAB](../../search/opensearch/labs/benchmark.md) |
| Kafka | OpenMessaging Benchmark | `kafka-producer-perf-test`·`consumer-perf-test`로 처리량-지연 곡선 | 목표 처리량, `acks`, 워밍업 | [Kafka 벤치마크 LAB](../../streaming/kafka/labs/benchmark.md) |

### 이 환경에서 못 돌린 공식 경로

작성 환경의 네트워크·실행 제한 때문에 아래는 **명령만 적고 실행하지 않았습니다.** 각 LAB의 "공식 경로" 절에 표시해 두었습니다.

| 공식 경로 | 막힌 이유 | LAB의 대체 |
| --- | --- | --- |
| TPC-H/SSB `dbgen` 소스 빌드, DuckDB `tpch` 확장 설치 | 외부 코드 빌드·실행 제한, `extensions.duckdb.org` 접속 차단 | SSB 명세의 값 범위·이름 규칙을 따른 **SQL 생성기**(공식 13개 쿼리가 그대로 동작) |
| ClickBench `hits` 데이터(약 1억 행) | `datasets.clickhouse.com` 접속 차단 | SSB 평탄 테이블로 같은 cold/hot 측정 규칙 연습 |
| LDBC SNB Datagen 데이터셋 | 데이터 저장소 접속 차단 | SNB 스키마를 줄인 Cypher 생성기 |
| ANN-Benchmarks HDF5 데이터셋 | `ann-benchmarks.com` 접속 차단 | 군집 합성 벡터 + numpy 전수 계산 정답 (HDF5 로더는 같은 형식 파일로 검증) |
| `sysbench-tpcc`(TPC-C 유사) 실행 | 외부 Lua 스크립트 실행 제한 | `oltp_read_write` 실측, TPC-C 유사 명령은 문서로만 |

## 4. 다른 코스와의 연결

| 코스 | 연결 |
| --- | --- |
| [DB 내부 구조(CMU 15-445)](../db-internals/README.md) | pgbench·sysbench에서 보이는 잠금 대기·WAL fsync·버퍼 풀이 [2PL](../db-internals/lessons/12-concurrency-2pl.md)·[로깅·복구](../db-internals/lessons/14-logging-recovery.md)·[버퍼 풀](../db-internals/lessons/03-buffer-pool.md) 강의의 실제 모습 |
| [OLAP 내부 구조(CMU 15-721)](../olap-internals/README.md) | SSB·db-benchmark 결과 차이를 [인코딩·압축](../olap-internals/lessons/02-encoding-compression.md)·[벡터화](../olap-internals/lessons/04-vectorization-simd.md)·[해시 조인](../olap-internals/lessons/07-hash-joins.md)·[비용 모델(JOB 벤치마크)](../olap-internals/lessons/11-cost-models.md)로 설명 |
| [실험 방법](../../foundations/experiment-method.md) | 재현성·측정 오차·반복 횟수의 공통 규칙 |
| [실험 보고서 양식](../../foundations/templates/experiment-report.md) | LAB 결과를 남기는 양식 |

## 5. 공식 출처

- TPC 현행 사양과 도구: [tpc.org 현행 사양](https://www.tpc.org/tpc_documents_current_versions/current_specifications5.asp) · [TPC 벤치마크 개요](https://tpc.org/information/benchmarks5.asp)
- [pgbench 문서](https://www.postgresql.org/docs/current/pgbench.html) · [sysbench](https://github.com/akopytov/sysbench) · [YCSB](https://github.com/brianfrankcooper/YCSB)
- [ClickBench](https://github.com/ClickHouse/ClickBench) · [ClickHouse SSB 예제](https://clickhouse.com/docs/getting-started/example-datasets/star-schema) · [db-benchmark](https://duckdblabs.github.io/db-benchmark/)
- [LDBC SNB](https://ldbcouncil.org/benchmarks/snb/) · [ANN-Benchmarks](https://ann-benchmarks.com/) · [VectorDBBench](https://github.com/zilliztech/VectorDBBench)
- [OpenMessaging Benchmark](https://openmessaging.cloud/docs/benchmarks/) · [OpenSearch Benchmark](https://docs.opensearch.org/latest/benchmark/)
