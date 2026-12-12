# 08 분석 — Glue(카탈로그·크롤러·잡) · Athena · Redshift

저장소에 쌓인 파일을 SQL로 조회하려면 먼저 파일의 열과 자료형을 알아야 합니다. 파일 구조를 등록하고 데이터를 변환한 뒤 쿼리를 실행하는 서비스의 역할을 구분합니다.

[← 07 관측](07-observability.md) · [대응표 목록](README.md) · [다음: 09 CI/CD·운영 도구 →](09-delivery-operations.md)

●● 많이 씀 · ● 씀 · 표시 없음 = 비교용 참고

| AWS | GCP | Azure | 한 줄 선택 기준 |
| --- | --- | --- | --- |
| ●● Glue Data Catalog | BigLake 메타스토어·Dataplex Universal Catalog | Microsoft Purview·Fabric OneLake 카탈로그 | S3 파일에 "테이블" 이름과 스키마를 붙임 |
| ●● Glue 크롤러 | Dataplex 자동 검색 | Purview 스캔 | 파일을 훑어 스키마·파티션을 자동 등록 |
| ●● Glue ETL 잡 | Dataflow·Dataproc Serverless(Spark) | Data Factory·Fabric Spark·Synapse Spark | 서버 없이 Spark로 변환·적재 |
| ●● Athena | BigQuery(외부 테이블·BigLake) | Synapse 서버리스 SQL 풀·Fabric SQL | S3 파일에 바로 SQL |
| ● Redshift | BigQuery | Synapse 전용 SQL 풀·Fabric Warehouse | 반복 조회가 많은 데이터 웨어하우스 |
| Lake Formation | Dataplex·BigLake 권한 | Purview·OneLake 보안 | 테이블·열 단위 권한 |

**그림 8-1. 논리 구조: S3 데이터 레이크·Glue 카탈로그·Athena·Redshift 분석 경로**

```mermaid
flowchart LR
    SRC["원본: 앱 로그·CloudTrail·ALB 로그·DB 내보내기"] --> S3R["S3 raw/"]
    S3R --> CR["Glue 크롤러<br/>스키마·파티션 추론"] --> CAT["Glue Data Catalog<br/>DB·테이블·파티션"]
    S3R --> JOB["Glue ETL 잡(Spark)<br/>정제·Parquet 변환"] --> S3C["S3 curated/ (Parquet, 날짜 파티션)"]
    JOB --> CAT
    CAT --> ATH["Athena (SQL)"]
    CAT --> RS["Redshift Spectrum"]
    CAT --> EMR["EMR·Spark"]
    EB["EventBridge Scheduler"] -.주기 실행.-> CR & JOB
```

<a id="glue-catalog"></a>

## ●● Glue Data Catalog · 크롤러

| | AWS Glue Data Catalog · 크롤러 | GCP BigLake 메타스토어 · Dataplex | Azure Purview · OneLake |
| --- | --- | --- | --- |
| 기반 | **Hive 메타스토어 호환** 카탈로그: 데이터베이스 → 테이블(열·형식·S3 위치) → 파티션. Athena·EMR·Redshift Spectrum·Glue 잡이 같은 카탈로그를 공유. 크롤러는 S3 경로를 훑어 형식(JSON·CSV·Parquet)과 열을 추론하고 `dt=2026-12-06/` 같은 폴더를 파티션으로 등록. Iceberg 테이블 지원 | BigLake 메타스토어(Iceberg·Hive 호환), Dataplex가 자산 검색·품질·계보 | Purview가 데이터 맵·스캔·분류, Fabric은 OneLake에 Delta 테이블 |
| 제약 | 크롤러가 **스키마를 잘못 추론**하거나(혼합 형식·헤더 없는 CSV) 파일마다 테이블을 따로 만들 수 있음 → 포함 경로·분류기·"단일 스키마로 묶기" 옵션. 파티션이 많으면 크롤러가 느림 → Athena **파티션 프로젝션**으로 대체. 계정 간 공유는 리소스 정책·Lake Formation | — | — |
| 사용 사례 | 로그 버킷·데이터 레이크에 테이블 이름 붙이기, Athena 조사(CloudTrail·ALB 로그), 여러 계정 데이터를 한 카탈로그로 | 동일 | 동일 |
| 요금 | 카탈로그 객체 **100만 개까지 무료**, 이후 10만 개당 월 $1. 크롤러 **DPU-시간 $0.44**(초 단위, 최소 10분) | 메타스토어·스캔 사용량 | 스캔 vCore-시간 |
| 공식 문서 | [Data Catalog](https://docs.aws.amazon.com/glue/latest/dg/catalog-and-crawler.html) · [크롤러](https://docs.aws.amazon.com/glue/latest/dg/add-crawler.html) · [요금](https://aws.amazon.com/glue/pricing/) | [BigLake 메타스토어](https://cloud.google.com/bigquery/docs/about-blms) | [Purview 데이터 맵](https://learn.microsoft.com/purview/concept-elastic-data-map) |

<a id="glue-jobs"></a>

## ●● Glue ETL 잡

| | AWS Glue ETL 잡 | GCP Dataflow · Dataproc Serverless | Azure Data Factory · Fabric Spark |
| --- | --- | --- | --- |
| 기반 | 서버리스 **Spark**(또는 Python shell·Ray). 작업자 수·유형(G.1X·G.2X·Flex)을 정하면 실행 시간만큼 과금. DynamicFrame·잡 북마크(처리한 파일 기억)·Data Quality 규칙. Glue Studio로 시각 편집 | Dataflow(Apache Beam, 스트리밍·배치), Dataproc Serverless(Spark) | Data Factory(복사·매핑 데이터 흐름·파이프라인), Fabric·Synapse Spark |
| 제약 | 시작 지연(수십 초~1분), 최소 과금 1분(Glue 2.0+). 작은 파일이 많으면 느림 → 압축·병합. 잡 북마크는 소스 유형별 동작이 다름 | — | — |
| 사용 사례 | JSON 로그 → Parquet 변환·날짜 파티션, DB 스냅샷 → 레이크, 집계 테이블 생성 | 동일 | 동일 |
| 요금 | **DPU-시간 $0.308**(Glue 6.0+, 초 단위), Flex $0.203, 이전 버전 $0.44 | vCPU·메모리 시간 | 활동·DIU·vCore 시간 |
| 공식 문서 | [Glue ETL](https://docs.aws.amazon.com/glue/latest/dg/author-job-glue.html) · [잡 북마크](https://docs.aws.amazon.com/glue/latest/dg/monitor-continuations.html) | [Dataflow](https://cloud.google.com/dataflow/docs/overview) · [Dataproc Serverless](https://cloud.google.com/dataproc-serverless/docs/overview) | [Data Factory](https://learn.microsoft.com/azure/data-factory/introduction) |

<a id="athena"></a>

## ●● Athena

| | AWS Athena | GCP BigQuery | Azure Synapse 서버리스 SQL |
| --- | --- | --- | --- |
| 기반 | Trino 기반 서버리스 SQL. Glue 카탈로그 테이블을 읽어 S3를 직접 스캔. **작업 그룹**으로 결과 위치·쿼리당 스캔 한도·비용 분리. CTAS·INSERT INTO로 결과를 Parquet 테이블로, Iceberg 테이블(UPDATE·MERGE), 연합 쿼리(커넥터) | 저장·계산 분리 웨어하우스. 외부 테이블·BigLake로 Cloud Storage 파일 조회 | OPENROWSET·외부 테이블로 Data Lake 파일 조회 |
| 제약 | **스캔한 양만큼 과금** → 파티션 조건·열 형식(Parquet)·압축이 비용을 좌우. 쿼리 최소 10MB 과금. DML 쿼리 동시 실행 한도(계정·리전), 쿼리 시간 한도. 결과는 S3에 쌓이므로 수명 주기로 삭제 | 온디맨드는 스캔 TiB당, 슬롯 예약 선택 | 처리 TB당 |
| 사용 사례 | CloudTrail·ALB·VPC Flow·WAF 로그 조사, 데이터 레이크 임시 분석, 비용 보고서(CUR) 조회 | 동일 | 동일 |
| 요금 | 스캔 **TB당 $5** | 온디맨드 TiB당 약 $6.25(월 1TiB 무료) | 처리 TB당 약 $5 |
| 공식 문서 | [Athena](https://docs.aws.amazon.com/athena/latest/ug/what-is.html) · [파티션 프로젝션](https://docs.aws.amazon.com/athena/latest/ug/partition-projection.html) · [요금](https://aws.amazon.com/athena/pricing/) | [BigQuery 외부 테이블](https://cloud.google.com/bigquery/docs/external-tables) | [서버리스 SQL 풀](https://learn.microsoft.com/azure/synapse-analytics/sql/on-demand-workspace-overview) |

<a id="redshift"></a>

## ● Redshift

| | AWS Redshift | GCP BigQuery | Azure Synapse 전용 SQL · Fabric Warehouse |
| --- | --- | --- | --- |
| 기반 | 열 기반 MPP 웨어하우스. RA3 노드(관리형 스토리지) 또는 **Serverless**(RPU 자동 확장). 분산 키·정렬 키, 구체화된 뷰, Spectrum으로 S3 외부 테이블, 제로 ETL 통합(Aurora·DynamoDB → Redshift), 데이터 공유 | 서버리스 웨어하우스(슬롯) | 전용 SQL 풀(DWU), Fabric Warehouse |
| 제약 | 분산·정렬 키 설계가 성능 좌우. Serverless는 기본 RPU·최대 RPU로 비용 상한. 동시성 확장·WLM 설정 | — | 일시 중지하지 않으면 시간 과금 |
| 사용 사례 | BI 대시보드처럼 같은 데이터를 반복 조회, 정형 데이터 마트 | 동일 | 동일 |
| 요금 | Serverless **RPU-시간 $0.375**(최소 기본 RPU 단위·초 단위), 관리형 스토리지 GB-월 | 스캔·슬롯 | DWU 시간 |
| 공식 문서 | [Redshift Serverless](https://docs.aws.amazon.com/redshift/latest/mgmt/serverless-whatis.html) · [요금](https://aws.amazon.com/redshift/pricing/) | [BigQuery](https://cloud.google.com/bigquery/docs/introduction) | [Fabric Warehouse](https://learn.microsoft.com/fabric/data-warehouse/data-warehousing) |

**Athena와 Redshift 고르기:** 가끔·탐색적으로 조회하면 Athena(쓴 만큼), 같은 쿼리를 하루 수천 번 돌리는 대시보드면 Redshift(예측 가능한 성능)입니다.

LAB: [AWS 15 Glue·Athena](../../aws/lessons/15-glue-athena.md) · [AWS 13](../../aws/lessons/13-cloudtrail-investigation.md)(CloudTrail을 Athena로) · 분석 엔진 원리는 리포의 [ClickHouse](../../../databases/clickhouse/README.md)·[DuckDB](../../../databases/duckdb/README.md)

## 확인 문제

1. 크롤러가 하루 폴더마다 테이블을 하나씩 만들었습니다. 원인과 해결책은?
2. 같은 JSON 로그를 Parquet + 날짜 파티션으로 바꾸면 Athena 비용이 줄어드는 이유 두 가지는?
3. 매일 새 파티션이 생기는 테이블에서 크롤러 대신 쓸 수 있는 방법은?
