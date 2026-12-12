# 04 데이터 — S3 · RDS·Aurora · ElastiCache · DynamoDB · DocumentDB · EFS · OpenSearch

백업 파일을 보관할 때와 주문 내역을 자주 조회하고 수정할 때는 필요한 저장 방식이 다릅니다. 저장할 데이터와 읽는 방법을 기준으로 서비스를 비교합니다.

[← 03 컴퓨트·서버리스](03-compute-serverless.md) · [대응표 목록](README.md) · [다음: 05 메시징·이벤트 →](05-messaging-events.md)

MSK(관리형 Kafka)는 [05 메시징·이벤트](05-messaging-events.md#msk)로 옮겼습니다.

●● 많이 씀 · ● 씀 · 표시 없음 = 비교용 참고

| AWS | GCP | Azure | 한 줄 선택 기준 |
| --- | --- | --- | --- |
| ●● S3 | Cloud Storage | Blob Storage | 파일·로그·백업·정적 자산 |
| ● DynamoDB | Firestore·Bigtable·Spanner | Cosmos DB | 키로 찾는 대량 요청, 스키마 유연 |
| ●● RDS·Aurora | Cloud SQL·AlloyDB | Database for PostgreSQL/MySQL Flexible | 관계형·트랜잭션·SQL |
| ●● ElastiCache(Valkey·Redis OSS·Memcached) | Memorystore | Azure Cache for Redis / Managed Redis | 캐시·세션·속도 제한 |
| ● OpenSearch Service | (관리형 없음) Elastic Cloud on GCP 마켓플레이스 / Vertex AI Search | (관리형 없음) Elastic on Azure / Azure AI Search | 전문 검색·로그 분석 |
| ● DocumentDB | Firestore(MongoDB 호환) | Cosmos DB for MongoDB | MongoDB 앱을 관리형으로 |
| ● EFS | Filestore | Azure Files | 여러 서버가 같이 쓰는 파일 |

<a id="s3"></a>

## ●● S3 — 객체 저장소

| | AWS S3 | GCP Cloud Storage | Azure Blob Storage |
| --- | --- | --- | --- |
| 기반 | 버킷(전역 고유 이름, 리전에 저장) 안 객체. 쓰기 직후 읽기 강한 일관성. 스토리지 클래스(Standard·IA·Glacier·Intelligent-Tiering), 수명 주기 규칙, 버전 관리, 객체 잠금, 버킷 정책 + IAM | 버킷(리전·이중 리전·멀티 리전), 클래스(Standard·Nearline·Coldline·Archive), 객체 수명 주기, 균일 버킷 수준 액세스 | 스토리지 계정 → 컨테이너 → Blob. 액세스 계층(Hot·Cool·Cold·Archive), 수명 주기 관리, 불변 정책 |
| 제약 | 버킷 이름 전역 고유·변경 불가. 객체 최대 5TB(단일 PUT 5GB). 접두사당 초당 PUT 3,500·GET 5,500. **보관 클래스는 최소 보관 기간**(IA 30일, Glacier 90~180일) 전 삭제 시 남은 기간 과금 | 클래스별 최소 보관 기간(30·90·365일) | 계정당 처리량 한도, Archive는 재수화 수 시간 |
| 사용 사례 | ALB·CloudFront·WAF·Flow Logs·CloudTrail 로그 버킷 → 30일 후 IA, 1년 후 삭제. 정적 웹, 백업, 데이터 레이크(Athena) | 동일 | 동일 |
| 요금 | Standard **GB-월 $0.023**(첫 50TB), 요청 1,000건당 PUT $0.005·GET $0.0004 | Standard GB-월 약 $0.020(리전) | Hot GB-월 약 $0.018~0.02 |
| 공식 문서 | [S3](https://docs.aws.amazon.com/AmazonS3/latest/userguide/Welcome.html) · [수명 주기](https://docs.aws.amazon.com/AmazonS3/latest/userguide/object-lifecycle-mgmt.html) · [요금](https://aws.amazon.com/s3/pricing/) | [Cloud Storage](https://cloud.google.com/storage/docs/introduction) · [수명 주기](https://cloud.google.com/storage/docs/lifecycle) | [Blob](https://learn.microsoft.com/azure/storage/blobs/storage-blobs-overview) · [수명 주기](https://learn.microsoft.com/azure/storage/blobs/lifecycle-management-overview) |

LAB: [AWS 13](../../aws/lessons/13-cloudtrail-investigation.md)의 감사 로그 버킷에 수명 주기 규칙을 붙입니다.

<a id="dynamodb"></a>

## ● DynamoDB — 키-값·문서 DB

| | AWS DynamoDB | GCP Firestore · Bigtable · Spanner | Azure Cosmos DB |
| --- | --- | --- | --- |
| 기반 | 파티션 키(+정렬 키)로 데이터가 파티션에 분산. 서버 관리 없음. 용량 모드: 온디맨드 / 프로비저닝(+오토스케일링). GSI·LSI, Streams(변경 이벤트), TTL, PITR, 전역 테이블(다중 리전 쓰기) | Firestore: 문서 DB(서버리스). Bigtable: 와이드 컬럼(대용량 시계열). Spanner: 전역 분산 관계형 | 다중 모델(NoSQL·MongoDB·Cassandra·Gremlin API), 파티션 키, RU 단위 처리량, 일관성 5단계 |
| 제약 | 항목 최대 400KB. **접근 패턴을 먼저 설계**해야 함(조인 없음, 키 없이 찾으면 Scan). 파티션당 초당 3,000 RCU·1,000 WCU → 키가 몰리면 핫 파티션. 트랜잭션은 100개 항목까지 | Firestore는 문서 1MiB, 쓰기 속도 한도 | 항목 2MB, 파티션 키 변경 불가, 논리 파티션 20GB |
| 사용 사례 | 세션·장바구니·사용자 상태·멱등 키·작업 잠금, Streams로 이벤트 전파 | 모바일·웹 백엔드(Firestore) | 전역 분산 앱 |
| 요금 | 온디맨드 쓰기 백만 건당 약 $0.625·읽기 약 $0.125, 저장 **GB-월 $0.25**(25GB 무료), PITR GB-월 $0.20 | 문서 읽기·쓰기·저장 | RU/s 또는 서버리스 RU |
| 공식 문서 | [DynamoDB 핵심](https://docs.aws.amazon.com/amazondynamodb/latest/developerguide/HowItWorks.CoreComponents.html) · [요금](https://aws.amazon.com/dynamodb/pricing/) | [Firestore](https://cloud.google.com/firestore/docs/overview) | [Cosmos DB](https://learn.microsoft.com/azure/cosmos-db/introduction) |

<a id="rds"></a>

## ●● RDS · Aurora — 관리형 관계형 DB

| | AWS RDS · Aurora | GCP Cloud SQL · AlloyDB | Azure Database for PostgreSQL/MySQL Flexible |
| --- | --- | --- | --- |
| 기반 | RDS: 인스턴스 + EBS, Multi-AZ는 대기 인스턴스로 동기 복제, 자동 백업·PITR. **Aurora**: 컴퓨팅과 스토리지 분리, 스토리지가 3 AZ에 6벌 복제, 읽기 복제본 15개, Serverless v2(ACU 단위 자동 확장) | Cloud SQL: 인스턴스 + HA(리전 대기). AlloyDB: PostgreSQL 호환, 스토리지 분리, 분석 가속 | 인스턴스 + 존 중복 HA, PITR, 읽기 복제본 |
| 제약 | 메이저 버전 업그레이드는 다운타임. 저장소는 늘리기만. Multi-AZ 장애 조치 1~2분(DNS 전환). 연결 수 많으면 RDS Proxy | 장애 조치 시 IP 유지, 유지 보수 창 다운타임 | HA 플래그 `--zonal-resiliency`, 일부 리전 존 제한 |
| 사용 사례 | 주문·결제 같은 트랜잭션 데이터 | 동일 | 동일 |
| 요금 | db.t4g.micro PostgreSQL Single-AZ $0.016/시간 | db-f1-micro $0.0105/시간 | B1ms 12개월 750시간 무료 |
| 공식 문서 | [RDS](https://docs.aws.amazon.com/AmazonRDS/latest/UserGuide/Welcome.html) · [Aurora](https://docs.aws.amazon.com/AmazonRDS/latest/AuroraUserGuide/CHAP_AuroraOverview.html) | [Cloud SQL](https://cloud.google.com/sql/docs/introduction) · [AlloyDB](https://cloud.google.com/alloydb/docs/overview) | [PostgreSQL Flexible](https://learn.microsoft.com/azure/postgresql/flexible-server/overview) |

LAB: [AWS 04 RDS](../../aws/lessons/04-rds.md) · [GCP 04](../../gcp/lessons/04-cloud-sql.md) · [Azure 04](../../azure/lessons/04-postgresql.md) · 내부 동작은 [PostgreSQL](../../../databases/postgresql/README.md)·[MySQL](../../../databases/mysql/README.md)

<a id="elasticache"></a>

## ●● ElastiCache — 인메모리 캐시

| | AWS ElastiCache | GCP Memorystore | Azure Cache for Redis / Managed Redis |
| --- | --- | --- | --- |
| 기반 | Valkey·Redis OSS·Memcached. 노드 기반(샤드·복제본) 또는 **Serverless**(용량 자동). VPC 안에서만 접근 | Valkey·Redis·Memcached 관리형, 클러스터 모드 | Redis 티어(Basic~Enterprise), Azure Managed Redis |
| 제약 | 공인 접근 불가(VPC 내부). 클러스터 모드 전환 제약. 메모리가 차면 축출 정책에 따라 키 삭제 | VPC 피어링·PSC 접속 | Basic은 SLA 없음 |
| 사용 사례 | DB 앞 읽기 캐시, 세션, 속도 제한 카운터, 분산 잠금 | 동일 | 동일 |
| 요금 | 노드 시간 요금 또는 Serverless(GB-시간 + ECPU) | 용량 GB-시간 | 티어별 시간 요금 |
| 공식 문서 | [ElastiCache](https://docs.aws.amazon.com/AmazonElastiCache/latest/dg/WhatIs.html) | [Memorystore](https://cloud.google.com/memorystore/docs) | [Azure Cache for Redis](https://learn.microsoft.com/azure/azure-cache-for-redis/cache-overview) |

<a id="opensearch"></a>

## ● OpenSearch Service — 검색·로그 분석

| | AWS OpenSearch Service | GCP | Azure |
| --- | --- | --- | --- |
| 기반 | 관리형 OpenSearch 도메인(데이터·전용 마스터·UltraWarm·콜드 노드), 또는 **Serverless 컬렉션**(OCU 단위). VPC 접근, 세분화된 접근 제어, 인덱스 상태 관리(ISM)로 롤오버·삭제, 스냅샷 자동 | **관리형 OpenSearch 없음.** GKE 위 직접 운영, 마켓플레이스 Elastic Cloud, 앱 검색은 Vertex AI Search | **관리형 OpenSearch 없음.** Elastic Cloud(Azure 네이티브 통합), 앱 검색은 Azure AI Search |
| 제약 | 샤드 크기 10~50GB 권장, 노드당 샤드 수 한도. 도메인 설정 변경 시 블루/그린 배포로 시간 소요. 클러스터 상태 Red·Yellow 관리가 운영 핵심. Serverless는 최소 OCU 과금 | 직접 운영 시 업그레이드·스냅샷 책임 | 동일 |
| 사용 사례 | 애플리케이션 로그 검색, 상품·문서 검색, 벡터 검색(k-NN) | — | — |
| 요금 | 인스턴스 시간 + EBS, Serverless는 OCU-시간 | — | — |
| 공식 문서 | [OpenSearch Service](https://docs.aws.amazon.com/opensearch-service/latest/developerguide/what-is.html) | [Vertex AI Search](https://cloud.google.com/enterprise-search) | [Azure AI Search](https://learn.microsoft.com/azure/search/search-what-is-azure-search) |

내부 동작(샤드·매핑·ISM)은 리포의 [OpenSearch 코스](../../../search/opensearch/README.md)에서 로컬로 실습합니다.

<a id="documentdb"></a>

## ● DocumentDB — MongoDB 호환 문서 DB

| | AWS DocumentDB | GCP Firestore(MongoDB 호환) | Azure Cosmos DB for MongoDB |
| --- | --- | --- | --- |
| 기반 | Aurora와 같은 구조: 컴퓨팅(기본 1 + 읽기 복제본 15) + 3 AZ에 복제되는 공유 스토리지. **MongoDB API 호환**(드라이버 그대로), 탄력적 클러스터(샤딩)·Serverless | Firestore Enterprise의 MongoDB 호환 API | Cosmos DB의 MongoDB API(RU 기반) 또는 vCore 클러스터 |
| 제약 | MongoDB와 **완전히 같지 않음**(일부 연산자·집계 단계·트랜잭션 제약) → 지원 기능 표 확인. VPC 안에서만 접근, TLS 기본 | 호환 범위 확인 | API 버전별 기능 차이 |
| 사용 사례 | 기존 MongoDB 앱을 관리형으로, JSON 문서 저장 | 동일 | 동일 |
| 요금 | 인스턴스 시간 + 스토리지 GB-월 + I/O(또는 I/O 최적화) | 읽기·쓰기·저장 | RU 또는 vCore 시간 |
| 공식 문서 | [DocumentDB](https://docs.aws.amazon.com/documentdb/latest/developerguide/what-is.html) · [MongoDB 호환성](https://docs.aws.amazon.com/documentdb/latest/developerguide/compatibility.html) | [Firestore MongoDB 호환](https://cloud.google.com/firestore/mongodb-compatibility/docs/overview) | [Cosmos DB for MongoDB](https://learn.microsoft.com/azure/cosmos-db/mongodb/introduction) |

<a id="efs"></a>

## ● EFS — 공유 파일 시스템(NFS)

| | AWS EFS | GCP Filestore | Azure Files |
| --- | --- | --- | --- |
| 기반 | 여러 AZ의 EC2·ECS·EKS·Lambda가 **동시에 마운트**하는 NFS v4. 용량은 쓴 만큼 자동 증감, 처리량 모드(Elastic·Provisioned), 수명 주기로 IA·Archive 계층 이동, 액세스 포인트(경로·사용자 고정) | 관리형 NFS(티어별 최소 용량) | SMB·NFS 파일 공유, Premium(SSD) |
| 제약 | 블록 디스크(EBS)보다 지연이 큼 → DB 데이터 디렉터리로 부적합. 작은 파일이 많은 작업은 느림. 마운트 대상은 AZ마다 하나(SG로 2049 허용) | 최소 용량 단위 과금 | — |
| 사용 사례 | 여러 컨테이너가 같이 쓰는 업로드 파일·모델 파일, EKS ReadWriteMany 볼륨 | 동일 | 동일 |
| 요금 | Standard GB-월 약 $0.30, IA $0.016, One Zone $0.16 | 용량 GiB-월 | 용량 GiB-월 |
| 공식 문서 | [EFS](https://docs.aws.amazon.com/efs/latest/ug/whatisefs.html) · [요금](https://aws.amazon.com/efs/pricing/) | [Filestore](https://cloud.google.com/filestore/docs/overview) | [Azure Files](https://learn.microsoft.com/azure/storage/files/storage-files-introduction) |

## 확인 문제

1. 로그 버킷에 "30일 후 Glacier, 60일 후 삭제" 규칙을 걸면 어떤 추가 비용이 생기나요?
2. DynamoDB 테이블의 파티션 키를 `날짜`로 잡으면 어떤 문제가 생기나요?
3. MongoDB 앱을 DocumentDB로 옮기기 전에 확인해야 할 것은?
