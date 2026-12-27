# DuckDB — 서버 없이 도는 분석 DB 딥다이브

[전체 지도](../../STUDY_GUIDE.md) › [데이터베이스](../README.md) › DuckDB

DuckDB는 내 프로그램(CLI, Python) 안에서 라이브러리로 도는 **열 지향 분석(OLAP) DB**입니다. 서버 설치 없이 `.duckdb` 파일 하나나 CSV·Parquet·JSON 파일을 바로 SQL로 읽고, 노트북 한 대에서 수천만~수억 행을 집계합니다. 이 코스는 **DuckDB 2.0 LTS(2026-10 출시, 2027-10 이후까지 지원)** 기준입니다.

## 주문 여섯 건으로 먼저 실험하기

[**브라우저에서 DuckDB 실습 열기**](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#read) · [같은 데이터로 로컬 검증하기](lessons/08-connectors.md) · [실측 기록](labs/validation.md)

**1번 주문을 120에서 170으로 바꾸면 어디까지 바뀔까요?** 여섯 주문의 합계는 680입니다. 먼저 결과를 예상하고 **SQL 실행**을 누르세요. 한 조건을 바꿔 다시 실행한 뒤 결과 행과 실제 실행 계획을 비교합니다. 실행할 때마다 처음 주문 여섯 건으로 돌아갑니다.

| 단계 | 바꿔 볼 조건 | 확인할 근거와 이어서 읽을 강의 |
| --- | --- | --- |
| [읽기](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#read) | 금액 100 이상 → 150 이상 | 통과한 주문과 스캔의 열·필터를 구분합니다. [01 저장 구조](lessons/01-storage.md) |
| [집계](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#group) | 도시 이름 → 고객 번호 | 세 그룹이 유지돼도 집계 연산자가 바뀌는 이유를 찾습니다. [02 실행 엔진](lessons/02-execution.md) |
| [조인](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#join) | gold → basic | 고객 수와 주문 수를 구분하고 해시 조인의 두 입력을 찾습니다. [02 실행 엔진](lessons/02-execution.md) |
| [정렬](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#sort) | 전체 → 상위 두 건 | `Order By`와 `Top N`을 계획에서 찾습니다. [02 실행 엔진](lessons/02-execution.md) |
| [쓰기](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#write) | COMMIT → ROLLBACK | A가 바꾼 값을 B가 언제 읽는지 비교합니다. [03 트랜잭션](lessons/03-transactions.md) |
| [커넥터](https://oct28-yjkim.github.io/engineering-foundations-lab/databases/duckdb/labs/engine.html#files) | 변경 전 → 변경 후 내보내기 | CSV·테이블·Parquet 중 합계가 달라지는 곳을 찾습니다. [08 커넥터](lessons/08-connectors.md) |

**ChatGPT Skydive에 요청하기** “현재 단계에서 읽는 대상과 쓰는 대상을 먼저 물어봐 줘. 내가 결과를 예상한 후 SQL을 한 번씩 실행하도록 안내하고, 실제 행 수·합계·연산자 중 무엇이 예측의 근거인지 짚어 줘.”

브라우저는 [DuckDB-Wasm](https://duckdb.org/docs/2.0/clients/wasm/overview)을 처음에 인터넷으로 받아 메모리와 가상 파일에서 실행합니다. 설치와 클라우드 계정은 필요 없습니다. 행 그룹 생략, 임시 파일, WAL 복구, SQLite 연결은 아래 로컬 실습에서 확인합니다.

## 이 코스에서 얻는 것

- 파일 하나 안에서 데이터가 **블록 → row group → 열 세그먼트**로 저장되고, min/max 통계로 건너뛰는 원리
- 쿼리가 **2,048행 vector 단위 파이프라인**으로 여러 코어에 나뉘어 실행되는 과정과 실행 계획 읽기
- **MVCC·WAL·파일 잠금**: 누가 언제 쓸 수 있고, 강제 종료 뒤 무엇이 남는지
- CSV·Parquet·JSON을 가져오지 않고 바로 쿼리하는 법과 형식이 깨졌을 때 대처
- 메모리보다 큰 데이터를 **spill**로 처리하는 법과 `Out of Memory` 대응
- Python(pandas·Arrow) 연동과 운영 장애 6종 훈련

## 강의 구성

모든 강의는 [OpenStack 코스](../../provisioning/openstack/learning-path.md)와 같은 틀입니다: **쉬운 말 표 → 구조 그림 → 동작 흐름 → 기능 한눈에 → LAB(복사해 실행) → 제약사항 → 문제 해결 → 확인 문제**.

| 강의 | 주제 | 대표 LAB |
| --- | --- | --- |
| [00](lessons/00-overview-first-query.md) | 전체 구조와 첫 쿼리 | 100만 행 집계, CSV·Parquet 직접 조회 |
| [01](lessons/01-storage.md) | 저장 구조 | row group·압축 조회, 정렬로 읽는 양 줄이기 |
| [02](lessons/02-execution.md) | 실행 엔진 | 실행 계획 읽기, 스레드 수 비교, 프로파일 |
| [03](lessons/03-transactions.md) | 트랜잭션·WAL·동시성 | 쓰기 충돌, 강제 종료 후 복구, 파일 잠금 |
| [04](lessons/04-external-data.md) | CSV·Parquet·JSON | 깨진 CSV 격리, Parquet 내부, hive 파티션 |
| [05](lessons/05-memory.md) | 메모리·대용량 | 100MB로 1,000만 그룹 집계(spill), OOM 재현 |
| [06](lessons/06-python-operations.md) | Python 연동·운영 장애 훈련 | pandas 조인, 잠금·CSV·OOM·버전·백업 사건 |
| [07](lessons/07-objects-and-files.md) | 누적 파일과 복원 | 같은 주문이 중복 집계된 이유와 완료 세대 확인 |
| [08](lessons/08-connectors.md) | 클라이언트·파일·외부 DB 커넥터 | CSV·Parquet 비교, SQLite 연결 해제 뒤 저장한 매출 검산 |

## 로컬에서 시작하기

1. [LAB 환경 준비](labs/README.md): Ubuntu 또는 Amazon Linux에서 CLI 설치, 실습 데이터 생성 (10분)
2. [학습 순서](learning-path.md)대로 00강부터 진행
3. 막히는 용어는 [쉬운 용어 사전](glossary.md)

## 다른 코스와의 연결

| 코스 | 연결되는 주제 |
| --- | --- |
| [ClickHouse](../clickhouse/README.md) | 같은 열 지향 분석 DB의 서버·분산 버전: part·granule vs row group |
| [PostgreSQL](../postgresql/README.md) | 행 지향 OLTP와의 비교, DuckDB에서 PostgreSQL 테이블을 직접 조회(`postgres` 확장) |
| [Apache Spark](../../data-processing/spark/README.md) | 한 대에서 끝나는 작업은 DuckDB, 여러 대가 필요하면 Spark |
| [Databricks](../../data-processing/databricks/README.md) | Parquet·Delta 파일을 DuckDB로 로컬 분석 |

## 공식 자료

- [DuckDB 2.0 문서](https://duckdb.org/docs/2.0/) · [2.0.0 LTS 발표](https://duckdb.org/2026/10/21/announcing-duckdb-200) · [소스 코드](https://github.com/duckdb/duckdb)

## 벤치마크 재현 LAB

[벤치마크 재현 LAB](labs/benchmark.md): db-benchmark groupby 10문항과 ClickHouse와 같은 SSB 데이터로 스레드 수·메모리 DB vs 파일 DB·결과 전송 비용을 잽니다. TPC-H(`tpch` 확장) 경로 포함. 공식 벤치마크 소개와 결과 읽는 법은 [DB 벤치마크 지도](../benchmarks/README.md)에 있습니다.

## 기본 과정 뒤의 비교 과제

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
