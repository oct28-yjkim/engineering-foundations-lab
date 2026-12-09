# 분산 데이터 처리·Lakehouse 실험실

[전체 지도](../STUDY_GUIDE.md) › 데이터 처리·Lakehouse

처음 시작하면 [전체 학습 지도](../STUDY_GUIDE.md)에서 원하는 코스의 **순서·설명·실습·지원 범위**를 선택합니다.

데이터를 읽고 변환하는 코드와, 그것을 partition·task·stage·shuffle·state·commit으로 실행하는 시스템을 함께 공부합니다. [Apache Hadoop](hadoop/README.md)은 HDFS(블록·복제·랙)·YARN(컨테이너·큐)·MapReduce를 노드 7개 Docker 클러스터로 다루는 바탕 과정이고, [Apache Spark](spark/README.md)는 실행 엔진과 SQL·배치·스트리밍을 다룹니다. 두 코스는 Hadoop 06 강의(Spark on YARN)와 Spark 08 강의(테이블·쓰기)에서 만납니다. 관리형 플랫폼의 권한·배포·비용·복구는 [Databricks](databricks/README.md)에서 이어집니다.

두 기술은 같은 제품이 아닙니다. Apache Spark 로컬 실행은 Databricks Runtime·Photon·Unity Catalog·Lakeflow의 관리형 동작을 증명하지 않습니다. Delta Lake의 테이블 transaction도 임의의 외부 서비스·여러 테이블을 아우르는 업무 transaction과 같지 않습니다.

## 경로

| 경로 | 제공·학습 범위 |
| --- | --- |
| [Hadoop 강의 00~07](hadoop/README.md) | HDFS 블록·복제·장애, NameNode 메타데이터, YARN 자원·큐, MapReduce, Spark on YARN, 운영·장애 훈련(실측 LAB) |
| [Spark 강의 00~08](spark/README.md) | 실행 모델·Catalyst·셔플·메모리·스트리밍·운영·소스·테이블 쓰기(실측 LAB) |
| [실제 Spark 관측·진단](spark/operations.md) | SQL/DAG·stage/task·skew·spill·GC·streaming backlog, 원리 모형은 선택 부록 |
| [Spark 심화](spark/curriculum.md) | 28주·14모듈·7강, 실행 계획·셔플·메모리·스트리밍·운영·소스 |
| [Databricks 심화](databricks/curriculum.md) | 28주·14모듈·7강, Delta·Unity Catalog·Lakeflow·Photon·배포·복구 |
| [Lakehouse 통합 연구](../capstones/governed-lakehouse.md) | 선택 8주, 정합성·권한·재처리·비용·별도 대상 복원 |

처음에는 공통 SQL·Python·OS를 보충하고 Spark부터 진행합니다. 분산 파일 시스템·클러스터 자원 관리가 처음이거나 EMR·온프레미스 Hadoop을 운영한다면 Hadoop 00~04를 먼저 봐도 됩니다. Databricks 사용자라면 플랫폼의 첫 모듈과 함께 Spark plan·partition 기초를 병행할 수 있습니다. 이미 익힌 부분은 독립 oracle와 반례로 진단한 뒤 넘어갑니다.

기존 [Kafka](../streaming/kafka/README.md)는 source offset·재처리, [PostgreSQL](../databases/postgresql/README.md)은 원본 transaction과 CDC, [ClickHouse](../databases/clickhouse/README.md)는 분석 저장·집계 비교에 연결합니다. [LLM 논문 실험](../ai-models/llm-paper-lab/README.md)의 corpus·평가 데이터 준비에도 적용할 수 있지만 모델 품질과 데이터 파이프라인 성공을 별개로 평가합니다.

## Databricks 시작점

- [28주 커리큘럼](databricks/curriculum.md): 14모듈과 심화 강의 7개
- [실습 준비와 Delta SQL](databricks/labs/README.md), [관측·진단](databricks/operations.md): 실제 query/job·권한·비용, 로컬/관리형 환경의 경계
- [소스·논문](databricks/source-reading.md): 공개 Delta와 비공개/관리형 구성요소의 구분
- [평가](databricks/assessment.md): 정합성·권한·비용·복구의 필수 게이트
- [Lakehouse 캡스톤](../capstones/governed-lakehouse.md): 선택 8주 통합 연구

[Apache Spark 트랙](spark/README.md)과 병행하면 plan·shuffle·state·메모리의 원리를 플랫폼 관측과 연결할 수 있습니다. DBR/Spark/Delta의 버전을 자동으로 동일시하거나 로컬 API 성공을 Photon·Unity Catalog 검증으로 확대하지 않습니다.

## 다른 카테고리와의 연결

| 카테고리 | 연결되는 주제 |
| --- | --- |
| [이벤트 스트리밍](../streaming/README.md) | Kafka source offset·재처리 |
| [데이터베이스](../databases/README.md) | 원본 transaction·CDC와 분석 저장 |
| [MLOps](../ai-mlops/README.md) | 학습 데이터 파이프라인 |
| [관측](../observability/README.md) | Hadoop JMX 지표(복제 부족·손상·유실 블록) 수집 |
| [통합 연구](../capstones/README.md) | Lakehouse 연구 |

[전체 카테고리 지도](../STUDY_GUIDE.md#카테고리-지도)
