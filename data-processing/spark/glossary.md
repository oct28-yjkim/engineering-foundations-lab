# Spark 용어 사전

[코스 개요](README.md) · [학습 순서](learning-path.md)

강의 `## 1. 쉬운 말로 먼저` 표에서 모은 용어입니다. 표기는 [용어 표준](../../foundations/terminology.md)을 따르고, 표준에 없는 Spark 용어는 [AWS Glue 한국어 문서](https://docs.aws.amazon.com/ko_kr/glue/latest/dg/monitor-observability.html)의 표기(드라이버, 실행기, 태스크, 스테이지, 파티션)를 씁니다. Spark의 job은 "작업"으로 씁니다. 코드·설정 키·연산자 이름(`Exchange`, `AQEShuffleRead`)은 원문 그대로 둡니다.

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Spark | — | 여러 컴퓨터의 CPU·메모리로 큰 데이터를 나눠 계산하는 엔진. SQL·DataFrame·스트리밍을 같은 엔진으로 실행 | [00 개요](lessons/00-overview-first-job.md) |
| 드라이버 | driver | 사용자 프로그램을 실행하고 계획을 세워 태스크를 나눠 주는 프로세스. 결과를 모으는 곳 | [00 개요](lessons/00-overview-first-job.md) |
| 실행기 | executor | 드라이버가 준 태스크를 실행하고 캐시·셔플 파일을 보관하는 JVM 프로세스 | [00 개요](lessons/00-overview-first-job.md) |
| 클러스터 관리자 | cluster manager | 실행기 자리를 빌려주는 시스템. Standalone·YARN·Kubernetes. `local[N]`은 관리자 없이 한 JVM에서 실행 | [00 개요](lessons/00-overview-first-job.md) |
| SparkSession | — | 프로그램이 Spark를 쓰는 입구 객체. `spark.read`, `spark.sql`이 여기서 시작 | [00 개요](lessons/00-overview-first-job.md) |
| DataFrame | — | 행과 열(스키마)을 가진 분산 데이터. 변환을 이어 붙여도 바로 계산하지 않음 | [00 개요](lessons/00-overview-first-job.md) |
| 파티션 | partition | 데이터를 나눈 한 조각. 태스크 하나가 파티션 하나를 처리 | [00 개요](lessons/00-overview-first-job.md) |
| 작업·스테이지·태스크 | job·stage·task | action 하나가 작업을 만들고, 셔플 경계로 스테이지가 나뉘고, 스테이지는 파티션마다 태스크 하나를 만듦 ([01 강의](lessons/01-execution-model.md)) | [00 개요](lessons/00-overview-first-job.md) |
| `local[2]` | — | 드라이버 JVM 안에서 태스크 슬롯 2개(스레드)로 실행하는 모드 | [00 개요](lessons/00-overview-first-job.md) |
| Py4J | — | Python 코드가 JVM 안의 Spark 객체를 부르는 다리. PySpark 클래식 모드가 사용 | [00 개요](lessons/00-overview-first-job.md) |
| Spark UI | — | 드라이버가 4040 포트로 여는 웹 화면과 REST API(`/api/v1`). 작업·스테이지·태스크 지표 | [00 개요](lessons/00-overview-first-job.md) |
| 변환 | transformation | `filter`, `select`, `groupBy`, `join`. 새 DataFrame을 돌려주고 계산은 하지 않음 | [01 실행 모델](lessons/01-execution-model.md) |
| action | — | `collect`, `count`, `take`, `write`. 결과가 필요해서 작업을 만듦 | [01 실행 모델](lessons/01-execution-model.md) |
| 지연 실행 | lazy evaluation | action 전까지 계획만 쌓아 두고 한꺼번에 최적화. 단 스키마 추론·파일 목록 조회는 계획 중에도 I/O를 일으킬 수 있음 | [01 실행 모델](lessons/01-execution-model.md) |
| 작업 | job | action이 드라이버에 제출하는 실행 단위. action 하나가 작업 여러 개를 만들 수도 있음 | [01 실행 모델](lessons/01-execution-model.md) |
| 스테이지 | stage | 셔플 없이 이어지는 연산 묶음. 셔플마다 경계가 생김 | [01 실행 모델](lessons/01-execution-model.md) |
| 태스크 | task | 스테이지 하나가 파티션 하나에 대해 실행하는 일. 태스크 수 = 그 스테이지의 파티션 수 | [01 실행 모델](lessons/01-execution-model.md) |
| 태스크 시도 | attempt | 실패한 태스크를 다시 실행할 때 붙는 번호. `spark.task.maxFailures`(클러스터 기본 4). local 모드는 기본 재시도 없음 | [01 실행 모델](lessons/01-execution-model.md) |
| 좁은 의존성 | narrow dependency | 자식 파티션이 부모 파티션 하나(또는 정해진 몇 개)만 필요. `filter`, `map` | [01 실행 모델](lessons/01-execution-model.md) |
| 넓은 의존성 · 셔플 | shuffle | 자식 파티션이 부모 파티션 전부에서 데이터를 받아야 함. `groupBy`, `join`, `repartition` | [01 실행 모델](lessons/01-execution-model.md) |
| 계보 | lineage | 파티션을 처음부터 다시 만드는 방법(부모와 변환)의 기록. 장애 시 이걸로 재계산 | [01 실행 모델](lessons/01-execution-model.md) |
| 캐시 | cache · persist | 계산한 파티션을 실행기 메모리·디스크에 두고 다음 action에서 재사용. 지연 실행이라 첫 action 때 채워짐 | [01 실행 모델](lessons/01-execution-model.md) |
| 누산기 | accumulator | 태스크가 더하고 드라이버만 읽는 공유 변수. 재계산·재시도 때 다시 더해질 수 있음 | [01 실행 모델](lessons/01-execution-model.md) |
| Catalyst | — | Spark SQL의 쿼리 최적화기. 트리 형태의 계획에 규칙을 반복 적용 | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| 파싱된 논리 계획 | parsed | 이름만 있고 테이블·열이 무엇인지 아직 모름(`'UnresolvedRelation`) | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| 분석된 논리 계획 | analyzed | 카탈로그로 테이블·열·타입을 확인한 계획 | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| 최적화된 논리 계획 | optimized | 규칙으로 바꾼 계획. 결과 의미는 같아야 함 | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| 물리 계획 | physical plan | 실제 연산자(`HashAggregate`, `SortMergeJoin`, `Exchange`)와 데이터 분배 방식이 정해진 계획 | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| 조건 내리기 | predicate pushdown | 필터를 데이터를 읽는 쪽으로 최대한 내려 보내기 | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| 열 가지치기 | column pruning | 쓰지 않는 열은 읽지 않기 | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| 상수 접기 | constant folding | 실행 전에 계산할 수 있는 식을 값으로 바꾸기 | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| NULL 안전 비교 | `<=>`, `eqNullSafe` | 일반 `=`는 NULL과 비교하면 NULL(거짓 취급), `<=>`는 NULL끼리 참 | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| ANSI 모드 | ANSI mode | `spark.sql.ansi.enabled`(4.x 기본 true). 잘못된 CAST·넘침을 오류로 냄. 끄면 NULL·순환값 | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| whole-stage codegen | — | 셔플 사이의 연산자들을 Java 메서드 하나로 생성·컴파일해 행마다 함수 호출 비용을 없앰. 계획의 `*` 표시 | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| Python UDF | — | Python 함수를 행마다 적용. 실행기가 Python worker 프로세스로 행을 보내고 받음 | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| Arrow | — | 열 단위 메모리 형식. JVM ↔ Python 사이 데이터를 묶음(배치)으로 직렬화 없이 전달 | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| pandas UDF | — | Arrow 배치를 `pandas.Series`로 받아 한 번에 처리하는 UDF | [02 SQL·Catalyst](lessons/02-sql-catalyst.md) |
| 셔플 | shuffle | 키 해시로 행을 다시 나눠 다른 파티션으로 보내는 일. 맵 쪽 쓰기 + 리듀스 쪽 읽기 | [03 셔플·조인](lessons/03-shuffle-joins.md) |
| Exchange | — | 물리 계획에서 셔플을 뜻하는 연산자(`hashpartitioning(key, N)`) | [03 셔플·조인](lessons/03-shuffle-joins.md) |
| 카디널리티 | cardinality | 조인 결과 행 수. 키 k의 왼쪽 Lk행, 오른쪽 Rk행이면 Σ Lk×Rk | [03 셔플·조인](lessons/03-shuffle-joins.md) |
| Broadcast Hash Join | — | 작은 쪽을 드라이버가 모아 모든 실행기에 보내고, 큰 쪽은 셔플 없이 조인. 임계값 `spark.sql.autoBroadcastJoinThreshold`(기본 10MB) | [03 셔플·조인](lessons/03-shuffle-joins.md) |
| Sort Merge Join | — | 양쪽을 키로 셔플·정렬한 뒤 병합. 큰 테이블끼리의 기본 전략 | [03 셔플·조인](lessons/03-shuffle-joins.md) |
| Shuffled Hash Join | — | 셔플은 하되 정렬 대신 파티션별 해시표. 힌트나 AQE가 선택 | [03 셔플·조인](lessons/03-shuffle-joins.md) |
| AQE(Adaptive Query Execution) | — | 셔플 스테이지가 끝날 때마다 실제 통계로 나머지 계획을 다시 최적화(4.x 기본 켜짐) | [03 셔플·조인](lessons/03-shuffle-joins.md) |
| 파티션 합치기 | coalesce | 작은 셔플 파티션을 목표 크기(`advisoryPartitionSizeInBytes`, 기본 64MB)까지 묶어 태스크 수를 줄임 | [03 셔플·조인](lessons/03-shuffle-joins.md) |
| 스큐 | skew | 특정 키에 행이 몰려 한 태스크만 오래 걸리는 상태(긴 꼬리) | [03 셔플·조인](lessons/03-shuffle-joins.md) |
| 스큐 조인 분할 | skew join split | AQE가 큰 파티션을 여러 조각으로 쪼개고 상대편 파티션을 복제해 조인 | [03 셔플·조인](lessons/03-shuffle-joins.md) |
| 솔팅 | salting | 뜨거운 키에 보조 키(salt)를 붙여 여러 파티션으로 흩고, 나중에 원래 키로 다시 합치기 | [03 셔플·조인](lessons/03-shuffle-joins.md) |
| 예약 메모리 | reserved | 힙에서 먼저 빼 두는 300MB. Spark 내부 객체용 | [04 메모리·I/O](lessons/04-memory-io.md) |
| 통합 메모리 | unified memory | (힙 − 300MB) × `spark.memory.fraction`(0.6). 실행과 저장이 경계를 움직이며 나눠 씀 | [04 메모리·I/O](lessons/04-memory-io.md) |
| 실행 메모리 | execution | 정렬·해시 집계·조인 해시표·셔플 버퍼가 쓰는 공간 | [04 메모리·I/O](lessons/04-memory-io.md) |
| 저장 메모리 | storage | 캐시 블록·broadcast 변수. `spark.memory.storageFraction`(0.5)까지는 실행 쪽이 빼앗지 못함 | [04 메모리·I/O](lessons/04-memory-io.md) |
| 사용자 메모리 | user | 나머지 40%. 사용자 자료구조·UDF 객체 | [04 메모리·I/O](lessons/04-memory-io.md) |
| 스필 | spill | 실행 메모리가 모자랄 때 정렬된 조각을 디스크에 쓰고 나중에 병합. 실패가 아니라 느려지는 것 | [04 메모리·I/O](lessons/04-memory-io.md) |
| 메모리 스필 · 디스크 스필 | memory spill · disk spill | UI의 Spill(Memory)는 메모리에서의 크기, Spill(Disk)는 직렬화·압축 후 파일 크기 | [04 메모리·I/O](lessons/04-memory-io.md) |
| 메모리 오버헤드 | overhead | 힙 밖에서 쓰는 메모리(스레드 스택, 직접 버퍼, Python worker). 컨테이너 한도 계산에 포함 | [04 메모리·I/O](lessons/04-memory-io.md) |
| 디렉터리 파티션 | partitionBy | `dt=2026-12-02/` 같은 폴더로 파일을 나눠 저장. 실행 파티션과 다른 개념 | [04 메모리·I/O](lessons/04-memory-io.md) |
| 파티션 가지치기 | partition pruning | 폴더 이름 값으로 필터해 아예 그 폴더 파일을 열지 않음(`PartitionFilters`) | [04 메모리·I/O](lessons/04-memory-io.md) |
| 행 그룹 | row group | Parquet 파일 안의 행 묶음(기본 128MB). 열별 최솟값·최댓값 통계를 가짐 | [04 메모리·I/O](lessons/04-memory-io.md) |
| 조건 내리기·행 그룹 건너뛰기 | predicate pushdown · row group skipping | 필터를 Parquet 리더에 넘겨(`PushedFilters`) 통계상 해당 없는 행 그룹을 건너뜀 | [04 메모리·I/O](lessons/04-memory-io.md) |
| 작은 파일 문제 | small files problem | 파일이 많으면 열기·목록 조회·태스크 수가 늘어 같은 양을 읽어도 느려짐 | [04 메모리·I/O](lessons/04-memory-io.md) |
| 마이크로 배치 | micro-batch | 새로 도착한 데이터만 작은 배치 작업으로 실행하는 방식(기본 실행 모드) | [05 스트리밍](lessons/05-structured-streaming.md) |
| 트리거 | trigger | 배치를 언제 시작할지. 기본(앞 배치 끝나면 바로), `processingTime="10 seconds"`, `availableNow=True`(지금 있는 것만 처리하고 종료) | [05 스트리밍](lessons/05-structured-streaming.md) |
| 소스 · 싱크 | source · sink | 읽는 곳(파일·Kafka)과 쓰는 곳(파일·Kafka·`foreachBatch`) | [05 스트리밍](lessons/05-structured-streaming.md) |
| 오프셋 | offset | 소스에서 어디까지 읽었는지. 파일 소스는 파일 목록 번호, Kafka는 파티션별 오프셋 | [05 스트리밍](lessons/05-structured-streaming.md) |
| 체크포인트 | checkpoint | 오프셋·커밋·상태·메타데이터를 저장하는 폴더. 재시작하면 여기서 이어 감 | [05 스트리밍](lessons/05-structured-streaming.md) |
| 오프셋 로그 · 커밋 로그 | offset log · commit log | 배치 N을 **시작하기 전** `offsets/N`, **끝낸 뒤** `commits/N`을 씀. 커밋이 없으면 재시작 때 N을 다시 실행 | [05 스트리밍](lessons/05-structured-streaming.md) |
| 이벤트 시간 | event time | 데이터 안의 시각 열. 도착 시각(처리 시간)과 다름 | [05 스트리밍](lessons/05-structured-streaming.md) |
| 워터마크 | watermark | 관측한 최대 이벤트 시간 − 지연 허용. 배치가 끝난 뒤 다음 배치에 적용 | [05 스트리밍](lessons/05-structured-streaming.md) |
| 상태 · 상태 저장소 | state · state store | 윈도별 합계처럼 배치를 넘어 유지할 값. 기본 HDFS 기반 저장소(메모리 + 체크포인트 파일), 대안 RocksDB | [05 스트리밍](lessons/05-structured-streaming.md) |
| 출력 모드 | output mode | append: 확정된 행만 한 번 / update: 바뀐 행만 / complete: 전체 결과 매번 | [05 스트리밍](lessons/05-structured-streaming.md) |
| 데이터 없는 배치 | no-data batch | 새 데이터가 없어도 워터마크가 움직이면 상태 정리·윈도 확정을 위해 도는 배치 | [05 스트리밍](lessons/05-structured-streaming.md) |
| `foreachBatch` | — | 배치 결과 DataFrame과 배치 ID를 받아 사용자 코드로 아무 곳에나 씀. 재실행될 수 있음 | [05 스트리밍](lessons/05-structured-streaming.md) |
| 멱등 | idempotent | 같은 배치를 두 번 써도 결과가 한 번 쓴 것과 같은 성질 | [05 스트리밍](lessons/05-structured-streaming.md) |
| master · worker | — | Standalone의 프로세스. master는 자원 장부, worker는 자기 노드에 실행기 JVM을 띄움 | [06 운영·배포](lessons/06-operations.md) |
| 배포 모드 | deploy mode | `client`: 제출한 머신에서 드라이버 실행 / `cluster`: 클러스터 안 노드에서 드라이버 실행 | [06 운영·배포](lessons/06-operations.md) |
| `spark-submit` | — | 애플리케이션을 클러스터에 제출하는 명령. `--master`, `--deploy-mode`, `--conf` | [06 운영·배포](lessons/06-operations.md) |
| Spark Connect | — | 클라이언트가 gRPC(기본 포트 15002)로 **해석 전 논리 계획**을 보내고 서버의 드라이버가 실행. 클라이언트에 JVM 불필요 | [06 운영·배포](lessons/06-operations.md) |
| 클래식 PySpark | classic PySpark | Python이 Py4J로 같은 머신의 드라이버 JVM을 직접 호출. `sparkContext`·RDD 사용 가능 | [06 운영·배포](lessons/06-operations.md) |
| Spark UI · REST API | — | 드라이버가 4040 포트로 제공. `/api/v1/applications/<id>/jobs`, `/stages`, `/executors` | [06 운영·배포](lessons/06-operations.md) |
| 이벤트 로그 | event log | 리스너 이벤트(작업 시작·태스크 끝 등)를 JSON 줄로 파일에 저장. `spark.eventLog.enabled` | [06 운영·배포](lessons/06-operations.md) |
| History Server | — | 이벤트 로그 폴더를 읽어 끝난 애플리케이션의 UI·REST API를 다시 보여 줌(기본 18080) | [06 운영·배포](lessons/06-operations.md) |
| 실행기 손실 | executor lost | 실행기 JVM이 죽음. 그 실행기의 태스크·캐시·셔플 출력이 사라져 다시 계산 | [06 운영·배포](lessons/06-operations.md) |
| 동적 할당 | dynamic allocation | 대기 태스크 수에 따라 실행기 수를 늘리고 줄임. `spark.dynamicAllocation.enabled` | [06 운영·배포](lessons/06-operations.md) |
| RPO · RTO | Recovery Point Objective · Recovery Time Objective | 장애 시 허용 데이터 손실 범위와 정상화까지 걸리는 시간 | [06 운영·배포](lessons/06-operations.md) |
| 고정 태그 소스 | pinned tag source | 실행하는 JAR와 같은 릴리스 태그(`v4.3.0`)의 소스. 다른 버전 소스로 동작을 설명하면 틀릴 수 있음 | [07 연구·캡스톤](lessons/07-research-capstone.md) |
| 희소 체크아웃 | sparse checkout | 리포지토리 전체 대신 지정한 파일만 내려받는 git 기능 | [07 연구·캡스톤](lessons/07-research-capstone.md) |
| 오라클 | oracle | 최적화 코드와 독립적으로(손 계산·별도 구현) 만든 기대 결과 | [07 연구·캡스톤](lessons/07-research-capstone.md) |
| 반증 가능한 가설 | falsifiable hypothesis | "X 조건이면 Y가 관측되고, 아니면 관측되지 않는다" 형태. 관측되지 않아야 할 것을 미리 적음 | [07 연구·캡스톤](lessons/07-research-capstone.md) |
| 대조군 | control | 바꾼 변수 하나 외에는 같은 실험. 효과가 그 변수 때문임을 보여 줌 | [07 연구·캡스톤](lessons/07-research-capstone.md) |
| 회귀 테스트 | regression test | 수정 전에 실패하고 수정 후 통과해야 의미가 있는 테스트 | [07 연구·캡스톤](lessons/07-research-capstone.md) |
| 지문 | fingerprint | 입력·출력 내용의 해시. 같은 실험인지 확인하는 근거 | [07 연구·캡스톤](lessons/07-research-capstone.md) |
| 분할 누수 | split leakage | 같은 내용의 문서가 학습 세트와 평가 세트에 동시에 들어가는 것 | [07 연구·캡스톤](lessons/07-research-capstone.md) |
| 격리 | quarantine | 규칙 위반 입력을 버리지 않고 따로 모아 개수·이유를 남기는 것 | [07 연구·캡스톤](lessons/07-research-capstone.md) |
| 매니페스트 | manifest | 코드·Spark·Java·Python 버전, 설정, 입력 지문을 적은 파일 | [07 연구·캡스톤](lessons/07-research-capstone.md) |
| 저장 모드 | save mode | 출력 위치에 데이터가 있을 때 규칙. `errorifexists`(기본)·`append`·`overwrite`·`ignore` | [08 테이블·쓰기](lessons/08-tables-writes.md) |
| 파티션 쓰기 | partitioned write | `partitionBy("dt")`. 열 값마다 `dt=값/` 폴더를 만들고 그 열은 파일 안에 저장하지 않음 | [08 테이블·쓰기](lessons/08-tables-writes.md) |
| 출력 커미터 | output committer | 태스크가 임시 폴더에 쓴 파일 중 성공한 시도의 것만 최종 위치로 옮기는 부품. Hadoop `FileOutputCommitter` | [08 테이블·쓰기](lessons/08-tables-writes.md) |
| `_SUCCESS` | — | 작업 커밋이 끝나면 출력 폴더에 만드는 빈 파일. 하류 작업의 완료 확인 표식 | [08 테이블·쓰기](lessons/08-tables-writes.md) |
| static·dynamic 덮어쓰기 | static/dynamic partition overwrite | `overwrite` 때 폴더 전체를 바꾸는지(static, 기본), 이번에 쓴 파티션만 바꾸는지(dynamic) | [08 테이블·쓰기](lessons/08-tables-writes.md) |
| 카탈로그 | catalog | 테이블 이름 → 위치·스키마·형식 목록. 기본 `spark_catalog` | [08 테이블·쓰기](lessons/08-tables-writes.md) |
| 관리형 테이블 | managed table | 웨어하우스 폴더에 저장되고 `DROP TABLE`하면 파일도 지워지는 테이블 | [08 테이블·쓰기](lessons/08-tables-writes.md) |
| 외부 테이블 | external table | `path`를 지정한 테이블. `DROP TABLE`해도 파일은 남음 | [08 테이블·쓰기](lessons/08-tables-writes.md) |
| 버킷 | bucket | `bucketBy(N, 열)`. 열 해시로 N개 파일에 나눠 쓴 테이블. 같은 버킷 수끼리 조인하면 셔플 없음 | [08 테이블·쓰기](lessons/08-tables-writes.md) |
