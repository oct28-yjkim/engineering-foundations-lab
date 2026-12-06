# 결과 읽는 법과 함정 — 지표 정의와 실측 증거

[벤치마크 지도](README.md) · [공식 벤치마크 상세](standards.md)

**한 줄 요약:** 벤치마크 숫자 하나는 **워크로드 × 데이터 크기 × 하드웨어 × 설정 × 측정 규칙**의 결과입니다. 다섯 가지 중 하나만 달라도 숫자는 몇 배씩 바뀝니다. 아래 함정마다 이 저장소 LAB에서 **조건 하나만 바꿔 실제로 잰 차이**를 붙였습니다.

## 1. 지표 사전

| 지표 | 뜻 | 계산·출처 | 읽을 때 |
| --- | --- | --- | --- |
| TPS / QPS | 초당 트랜잭션 / 쿼리 수 | 완료 수 ÷ 측정 시간 | 무엇을 한 건으로 세는지 확인 (sysbench는 트랜잭션 1개 = 쿼리 20개) |
| tpmC | 분당 New-Order 완료 수 | TPC-C 사양 | 다른 4종 트랜잭션도 비율을 지켜 같이 돌아야 유효 |
| QphH@Size | 시간당 TPC-H 쿼리 수 | Power test와 Throughput test 값의 기하평균 | 크기(Size)가 다르면 비교 금지 |
| $/tpmC, $/QphH | 성능 1단위의 가격 | 3년 총소유비용 ÷ 성능 | 하드웨어·라이선스·지원 비용을 포함한 값 |
| 평균 지연 | 응답 시간의 평균 | 합 ÷ 건수 | 꼬리(p99)를 숨김. 단독으로 쓰지 않음 |
| p50 / p95 / p99 / p99.9 | 지연 분위수 | 정렬 후 50%·95%·99% 위치의 값 | 사용자 경험은 p99 근처가 결정. 표본 수가 적으면 p99는 흔들림 |
| 처리량-지연 곡선 | 요청 속도를 올리며 잰 지연 | 목표 속도별 반복 측정 | 곡선이 꺾이는 지점(포화점)이 용량 |
| recall@k | 정답 이웃 k개 중 찾은 비율 | (찾은 정답 수) ÷ (쿼리 수 × k) | 벡터 검색은 **recall을 정해 놓고** QPS를 비교 |
| cold / hot | 캐시가 빈 첫 실행 / 반복 실행 | ClickBench: 3회 중 1회차 vs 2·3회차 | cold의 정의(무슨 캐시를 비웠나)가 결과마다 다름 |
| latency vs service time | 대기 포함 응답 시간 vs 서버 처리 시간 | OSB가 둘 다 보고 | 둘의 차이 = 요청이 줄 서서 기다린 시간 |

## 2. 공식 결과를 읽는 순서

1. **워크로드가 내 일과 닮았나?** ClickBench는 조인이 없고, TPC-C는 생각 시간이 있는 주문 처리이며, ANN-Benchmarks는 필터가 없습니다.
2. **크기는?** SF·행 수·벡터 수가 메모리에 다 들어가는 크기인지 봅니다. 메모리에 들어가면 디스크는 측정되지 않습니다.
3. **하드웨어와 비용은?** 코어 수·메모리·디스크 종류, 클라우드면 인스턴스 유형과 시간당 요금. TPC 결과는 FDR(전체 공개 보고서)에 다 적혀 있습니다.
4. **설정은?** 내구성 설정(fsync), 인덱스 파라미터, 캐시 크기, 병렬도. 기본값인지 튜닝값인지.
5. **측정 규칙은?** 워밍업, 반복 횟수, cold의 정의, 결과를 클라이언트로 가져오는 시간 포함 여부, closed/open loop.
6. **누가 냈나?** 운영 주체 제품의 결과는 그 회사 엔지니어가 튜닝했고, 경쟁 제품은 기본값일 수 있습니다.

## 3. 함정과 실측 증거

### 함정 1. 내구성 설정이 다르다

fsync를 줄이면 쓰기 TPS가 오르지만 장애 때 최근 커밋을 잃을 수 있습니다. 벤더 결과의 설정 파일에서 `synchronous_commit`, `innodb_flush_log_at_trx_commit`, `sync_binlog`, Kafka `acks`를 먼저 찾습니다.

| 실측 | 기본(안전) | 완화 | 해석 |
| --- | --- | --- | --- |
| PostgreSQL pgbench 16클라이언트 | 7,431 TPS | `synchronous_commit=off` 10,444 TPS (+41%) | WAL flush 대기가 병목 일부 → [PG LAB](../postgresql/labs/benchmark.md) |
| MySQL sysbench 16스레드 | 1,332 TPS | `flush_log_at_trx_commit=2`, `sync_binlog=0` 1,199 TPS (차이 없음) | 컨테이너 CPU 한도 2코어가 먼저 포화(CPU 202%) → [MySQL LAB](../mysql/labs/benchmark.md) |
| Kafka 최대 속도 1KB 메시지 | `acks=all` 51,715 msg/s | `acks=1` 84,293 msg/s | 팔로워 복제를 기다리지 않음 → [Kafka LAB](../../streaming/kafka/labs/benchmark.md) |

두 번째 줄이 중요합니다. **설정을 바꿨는데 안 빨라지면 병목이 다른 곳**입니다. 숫자만 보지 말고 그때의 CPU·대기 이벤트를 같이 기록합니다.

### 함정 2. 데이터가 메모리에 다 들어간다 (스케일 팩터)

| 실측 | 작게 | 크게 | 해석 |
| --- | --- | --- | --- |
| ClickHouse SSB Q2.1 (hot) | SF1 19ms | SF10 243ms | 읽는 행 수 10배 → 시간도 약 10배. 둘 다 메모리 안이라 디스크는 측정 안 됨 → [CH LAB](../clickhouse/labs/benchmark.md) |
| ClickHouse SSB Q1.1 | SF1 868,352행 읽음 | SF10 8,691,712행 | 정렬 키(날짜) 덕분에 전체의 약 15%만 읽음 |

공식 TPC-H 결과가 SF100 이상만 게시되는 이유도 이것입니다. 내 서비스 데이터가 메모리보다 크면, 메모리 안 결과는 참고만 합니다.

### 함정 3. cold의 정의가 다르다

| 실측 | 1회차 | 2·3회차 | 해석 |
| --- | --- | --- | --- |
| ClickHouse SSB SF10, CH 캐시만 비움 | Q2.1 199ms | 243·244ms | OS 페이지 캐시는 그대로라 "cold"가 사실상 hot |
| ClickHouse SSB SF1 Q1.2 | 34ms | 6·5ms | 작은 쿼리는 첫 실행의 계획·마크 로딩 비용이 큼 |

ClickBench 규칙은 진짜 cold에 **DB 재시작 + OS 페이지 캐시 비우기**를 요구합니다. 컨테이너 안에서는 OS 캐시를 비울 권한이 없는 경우가 많습니다(`echo 3 > /proc/sys/vm/drop_caches`는 호스트 root 필요). 그래서 LAB 결과에는 "CH 캐시만 비움"이라고 적습니다.

### 함정 4. 워밍업을 안 했다

| 실측 | 첫 측정 | 같은 측정 반복 | 해석 |
| --- | --- | --- | --- |
| Neo4j IS1 p50 (컨테이너 시작 직후) | 3.33ms | 1.15ms | JVM JIT·페이지 캐시 워밍업 → [Neo4j LAB](../neo4j/labs/benchmark.md) |
| Kafka 1만 msg/s 목표, p95 | 191ms (토픽 생성 직후) | 16ms | 리더 선출·배치 크기 적응 직후 측정 |

LAB 실행기는 앞 10%를 버리거나(Neo4j), 워밍업 반복(OSB `warmup-iterations`)을 둡니다.

### 함정 5. 측정 위치가 다르다 (서버 시간 vs 클라이언트 시간)

| 실측 | 결과 테이블로 저장 | 결과를 Python으로 가져옴 | 해석 |
| --- | --- | --- | --- |
| DuckDB db-benchmark q10 (1천만 행 결과) | 667ms | 6,251~7,029ms | 시간의 90%가 결과 전송·객체 변환 → [DuckDB LAB](../duckdb/labs/benchmark.md) |
| Neo4j `RETURN 1` p50 | — | 1.07ms | 드라이버 왕복의 바닥값. IS1(1.15ms)의 대부분이 이것 |

ClickHouse LAB은 `system.query_log`의 **서버 측** 시간, DuckDB LAB은 **프로세스 안 벽시계** 시간입니다. 같은 데이터·같은 쿼리여도 두 엔진의 숫자를 바로 비교하지 않고 측정 위치를 같이 적습니다.

### 함정 6. 같은 엔진, 다른 저장 방식

| 실측 (DuckDB, SSB SF1 13쿼리 hot 합계) | 값 |
| --- | --- |
| Parquet 파일 직접 조회 | 303ms |
| 메모리 DB에 적재 | 428ms |
| 파일 DB에 적재 | 148ms |

메모리 DB가 가장 느린 이유는 DuckDB가 **메모리 DB에는 기본으로 압축을 적용하지 않기** 때문입니다(공식 문서: "compression is only applied to persistent databases", [DuckDB 저장 구조](https://duckdb.org/docs/2.0/internals/storage.html)). "메모리면 빠르겠지"는 가설이고, 재 봐야 압니다.

### 함정 7. 경합을 만드는 데이터 크기

| 실측 (pgbench 16클라이언트) | 스케일 10 | 스케일 1 |
| --- | --- | --- |
| TPS | 7,431 | 2,315 |
| 대기 이벤트 표본 | — | `Lock:transactionid` 7~11, `Lock:tuple` 2~6 |

스케일 1은 지점 행이 1개라 모든 트랜잭션이 같은 행을 갱신하려고 줄을 섭니다. 벤치마크 크기가 **경합의 정도**까지 바꿉니다.

### 함정 8. 정확도를 같이 안 본다 (벡터 검색)

| 실측 (Qdrant, 10만 벡터, 128차원) | recall@10 | QPS |
| --- | --- | --- |
| 전수 검색(exact) | 1.000 | 214 |
| `hnsw_ef=16` | 0.951 | 1,058 |
| `hnsw_ef=64` | 1.000 | 909 |
| `m=4, ef_construct=32`, `hnsw_ef=128` | 0.623 | 856 |

QPS만 보면 `m=4`가 나쁘지 않아 보이지만 정답의 38%를 놓칩니다. 벡터 DB 비교는 **같은 recall에서의 QPS**로 합니다 → [Qdrant LAB](../../search/qdrant/labs/benchmark.md)

## 4. closed loop와 coordinated omission

closed loop 도구(pgbench 기본, sysbench, YCSB 기본)는 응답을 받아야 다음 요청을 보냅니다. 서버가 잠깐 멈추면 **도구도 같이 요청을 멈추므로** 그동안 도착했어야 할 요청들의 긴 대기가 기록되지 않습니다. 이것을 coordinated omission이라고 부릅니다. open loop(정해진 속도로 요청)에서는 대기가 그대로 지연에 들어갑니다.

| 실측 (OpenSearch Benchmark, `match-all`) | 목표 50 ops/s | 목표 2,000 ops/s |
| --- | --- | --- |
| 실제 처리량 | 50 | 526 |
| service time p50 (서버 처리) | 4.0ms | 1.5ms |
| latency p50 (대기 포함) | 4.8ms | 368ms |

목표가 처리 능력(약 526 ops/s)을 넘자 서버 처리 시간은 그대로인데 **줄 서는 시간**이 latency에 쌓였습니다. 공식 문서도 같은 구분을 설명합니다([OSB target throughput](https://docs.opensearch.org/latest/benchmark/user-guide/optimizing-benchmarks/target-throughput/)). pgbench는 `--rate`, sysbench는 `--rate`, Kafka perf-test는 `--throughput`으로 open loop에 가깝게 돌릴 수 있습니다.

## 5. 내 결과를 남길 때 체크리스트

- [ ] 도구·버전, DB 버전, 이미지 태그
- [ ] CPU·메모리 한도(컨테이너 `--cpus`·`mem_limit` 포함), 디스크 종류
- [ ] 데이터 크기(SF, 행 수), 메모리 대비 비율
- [ ] 바꾼 설정과 기본값(특히 내구성)
- [ ] 워밍업, 반복 횟수, 측정 시간, cold의 정의
- [ ] closed/open loop, 동시성(클라이언트·스레드 수)
- [ ] 처리량과 함께 지연 분위수(p50/p95/p99), 오류 수
- [ ] 측정 중 CPU·대기 이벤트·I/O 같은 **원인 지표**
- [ ] 정답 검증(결과 행 수·합계, recall)

양식은 [실험 보고서 양식](../../foundations/templates/experiment-report.md)을 씁니다.
