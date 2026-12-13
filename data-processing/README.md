# 데이터 처리 — 여러 컴퓨터로 일을 나누는 법

[전체 지도](../STUDY_GUIDE.md) › 데이터 처리·Lakehouse

주문 여섯 줄을 고객별로 묶어 보니, 고객 이름이 없는 주문이 두 건 있습니다. 이 두 건은 합계에서 빠질까요? [Spark 첫 작업](spark/lessons/00-overview-first-job.md)에서는 종이 위에서 예상한 답과 프로그램이 만든 세 줄을 비교합니다. 한 대에서 해 볼 수 있습니다.

이제 주문 파일이 여러 컴퓨터에 흩어져 있다고 생각해 보세요. 파일의 조각을 어디에 두고 계산을 누가 맡을지 정하는 방법은 [Hadoop](hadoop/learning-path.md)에서 배웁니다. [Hadoop 06강](hadoop/lessons/06-spark-on-yarn.md)에서는 그 위에서 Spark를 실행합니다. 계산이 끝났는데 파일이 예상보다 많이 생겼다면 [Spark 08강](spark/lessons/08-tables-writes.md)에서 그 이유를 알아봅니다.

여러 사람이 파일을 하나의 표처럼 관리하고 변경 이력을 남기는 주제로 넘어가려면 [Databricks](databricks/learning-path.md)를 읽어 보세요. 기본 실습은 내 컴퓨터에서 공개 도구로 진행합니다. 실제 관리형 서비스의 권한과 청구 내역은 해당 환경에서 따로 확인합니다.

## 경로

| 경로 | 제공·학습 범위 |
| --- | --- |
| [Spark 강의 00~08](spark/README.md) | 작은 주문 표를 집계하고, 나눠 계산한 결과를 합친 뒤 파일로 저장합니다. |
| [Apache Flink 00강](flink/README.md) | [주문 시각과 처리 시각](flink/lessons/00-windows.md)을 각각 1분 단위로 묶고 Flink SQL로 검산합니다. |
| [Hadoop 강의 00~07](hadoop/README.md) | 여러 곳에 파일을 나눠 저장하고 한 곳이 멈춰도 다시 읽을 수 있는지 확인합니다. |
| [Databricks 강의 00~07](databricks/README.md) | 로컬 환경에서 표의 변경 기록과 접근 권한을 확인합니다. |
| [실제 Spark 관측·진단](spark/operations.md) | SQL/DAG·stage/task·skew·spill·GC·streaming backlog, 원리 모형은 선택 부록 |
| [Spark 심화](spark/curriculum.md) | 28주·14모듈, 실행 계획·셔플·메모리·스트리밍·운영·소스 |
| [Databricks 심화](databricks/curriculum.md) | 28주·14모듈·7강, Delta·Unity Catalog·Lakeflow·Photon·배포·복구 |
| [Lakehouse 프로젝트](../capstones/governed-lakehouse.md) | 선택 8주, 정합성·권한·재처리·비용·별도 대상 복원 |

SQL과 Python에 익숙하다면 Spark부터 시작하세요. 분산 파일 저장이나 자원 관리가 궁금하면 Hadoop 00~04를 먼저 읽어도 됩니다.

기존 [Kafka](../streaming/kafka/README.md)는 source offset·재처리, [PostgreSQL](../databases/postgresql/README.md)은 원본 transaction과 CDC, [ClickHouse](../databases/clickhouse/README.md)는 분석 저장·집계 비교에 연결합니다. [LLM 논문 실험](../ai-models/llm-paper-lab/README.md)의 corpus·평가 데이터 준비에도 적용할 수 있지만 모델 품질과 데이터 파이프라인 성공을 별개로 평가합니다.

## Databricks 시작점

- [28주 커리큘럼](databricks/curriculum.md): 14모듈과 심화 강의 7개
- [실습 준비와 Delta SQL](databricks/labs/README.md), [관측·진단](databricks/operations.md): 실제 query/job·권한·비용, 로컬/관리형 환경의 경계
- [소스·논문](databricks/source-reading.md): 공개 Delta와 비공개/관리형 구성요소의 구분
- [평가](databricks/assessment.md): 정합성·권한·비용·복구의 필수 게이트
- [Lakehouse 캡스톤](../capstones/governed-lakehouse.md): 선택 8주 실전 프로젝트

[Apache Spark 트랙](spark/README.md)과 병행하면 plan·shuffle·state·메모리의 원리를 플랫폼 관측과 연결할 수 있습니다. DBR/Spark/Delta의 버전을 자동으로 동일시하거나 로컬 API 성공을 Photon·Unity Catalog 검증으로 확대하지 않습니다.

## 다른 카테고리와의 연결

| 카테고리 | 연결되는 주제 |
| --- | --- |
| [이벤트 스트리밍](../streaming/README.md) | Kafka source offset·재처리 |
| [데이터베이스](../databases/README.md) | 원본 transaction·CDC와 분석 저장 |
| [MLOps](../ai-mlops/README.md) | 학습 데이터 파이프라인 |
| [관측](../observability/README.md) | Hadoop JMX 지표(복제 부족·손상·유실 블록) 수집 |
| [실전 프로젝트](../capstones/README.md) | Lakehouse 연구 |

[전체 카테고리 지도](../STUDY_GUIDE.md#카테고리-지도)
