# DuckDB 쉬운 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md)

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 임베디드 | In-process | 별도 서버 없이 내 프로그램 안에서 도는 DB | [00](lessons/00-overview-first-query.md) |
| OLAP / OLTP | Online Analytical / Transaction Processing | 많이 훑어서 집계하는 분석 / 한 건씩 넣고 고치는 업무 처리 | [00](lessons/00-overview-first-query.md) |
| 열 지향 | Columnar | 같은 열 값끼리 모아 저장 | [00](lessons/00-overview-first-query.md) |
| Extension | — | 필요할 때 불러오는 추가 기능 (parquet, json, httpfs, quack 등) | [00](lessons/00-overview-first-query.md) |
| Block | — | 파일을 나누는 256KB 단위 | [01](lessons/01-storage.md) |
| Row group | — | 테이블을 122,880행씩 자른 묶음, 병렬·건너뛰기 단위 | [01](lessons/01-storage.md) |
| Column segment | — | row group 안 한 열의 압축 조각 | [01](lessons/01-storage.md) |
| Zonemap | — | 세그먼트별 최솟값·최댓값. 조건과 안 겹치면 건너뜀 | [01](lessons/01-storage.md) |
| ART | Adaptive Radix Tree | 키를 따라 소수의 행 위치를 찾을 수 있는 트리 인덱스 | [01](lessons/01-storage.md) |
| 선택 벡터 | Selection vector | 다음 연산에 쓸 값의 위치 목록 | [01](lessons/01-storage.md) |
| Checkpoint | — | WAL의 변경을 본 파일에 반영하고 WAL을 비움 | [01](lessons/01-storage.md) |
| Vector | — | 실행 엔진이 한 번에 처리하는 최대 2,048행 묶음 | [02](lessons/02-execution.md) |
| Pipeline / Sink | — | 끊김 없이 이어지는 연산자 묶음 / 다 모아야 끝나는 지점 | [02](lessons/02-execution.md) |
| 카디널리티 | Cardinality | 실행 계획에서 한 연산자가 내보내는 행 수. 추정과 실측을 비교함 | [02](lessons/02-execution.md) |
| 완전 해시 집계 | Perfect hash group by | 작은 정수 범위 등을 이용해 그룹 위치를 직접 계산하는 집계 방식 | [02](lessons/02-execution.md) |
| Build / Probe | — | 해시 조인에서 해시 테이블 만들기 / 대조하기 | [02](lessons/02-execution.md) |
| Filter pushdown | — | 조건을 스캔 단계로 내려 처음부터 덜 읽기 | [02](lessons/02-execution.md) |
| MVCC / 스냅샷 | multi-version concurrency control / snapshot | 트랜잭션이 시작 시점의 데이터를 계속 봄 | [03](lessons/03-transactions.md) |
| WAL | Write-Ahead Log | 커밋된 변경을 먼저 적어 두는 `.wal` 파일 | [03](lessons/03-transactions.md) |
| 낙관적 동시성 | optimistic concurrency control | 잠그고 기다리지 않고, 충돌하면 바로 실패시키기 | [03](lessons/03-transactions.md) |
| Quack | — | DuckDB 2.0의 클라이언트-서버 프로토콜 (`duckdb -serve`) | [03](lessons/03-transactions.md) |
| Sniffer | — | CSV 형식을 앞부분 보고 추측하는 기능 | [04](lessons/04-external-data.md) |
| Hive 파티션 | Hive partitioning | `열=값` 폴더 이름을 열로 쓰는 파일 배치 | [04](lessons/04-external-data.md) |
| Parquet | — | 열 지향·압축·row group 통계를 담은 분석용 파일 형식 | [04](lessons/04-external-data.md) |
| memory_limit | — | 버퍼 관리자의 메모리 상한 (기본 RAM의 80%) | [05](lessons/05-memory.md) |
| Spill | — | 메모리가 모자라 중간 결과를 임시 파일로 넘김 | [05](lessons/05-memory.md) |
| Replacement scan | — | SQL에서 Python 변수(DataFrame)를 테이블처럼 읽기 | [06](lessons/06-python-operations.md) |
| Relation | — | `con.sql()`이 돌려주는, 읽을 때마다 실행되는 쿼리 객체 | [06](lessons/06-python-operations.md) |
| Storage version | — | 파일 양식 버전. 2.0 기본 파일은 1.5 이하에서 못 읽음 | [06](lessons/06-python-operations.md) |
| WASM | WebAssembly | 여기서는 브라우저 안에서 DuckDB 엔진을 실행하는 데 쓰는 형식 | [08](lessons/08-connectors.md) |
| 커넥터 | Connector | 응용 프로그램과 엔진, 또는 엔진과 외부 데이터 원본을 이어 주는 구성 요소 | [08](lessons/08-connectors.md) |
| CTAS | Create Table As Select | 조회한 결과를 새 테이블에 저장하는 명령 | [08](lessons/08-connectors.md) |
| ATTACH / DETACH | — | 다른 DB를 별칭으로 연결하거나 그 연결을 해제하는 명령 | [08](lessons/08-connectors.md) |
