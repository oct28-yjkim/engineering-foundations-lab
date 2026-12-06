# Databricks 용어 사전 — 쉬운 말로

[전체 지도](../../STUDY_GUIDE.md) › [데이터 처리·Lakehouse](../README.md) › [Databricks](README.md) › 용어 사전

강의를 읽다 막히는 용어를 여기서 찾습니다. 한글 표기는 [용어 표준](../../foundations/terminology.md)(AWS 한국어 문서 기준)을 따릅니다. 정확한 동작은 오른쪽 강의의 LAB으로 확인합니다.

## 00. 전체 구조

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 작업 공간 | workspace | 노트북·작업·웨어하우스·권한이 모인 단위. URL 하나(`https://<이름>.cloud.databricks.com`) | [00](lessons/00-overview-first-table.md) |
| 컨트롤 플레인 | control plane | 웹 화면, 작업 예약, Unity Catalog 같은 관리 서비스. Databricks 계정 안에서 돌아감 | [00](lessons/00-overview-first-table.md) |
| 컴퓨트 플레인 | compute plane | SQL·Spark를 실행하는 VM들. 클래식은 내 클라우드 계정, 서버리스는 Databricks 계정 안 | [00](lessons/00-overview-first-table.md) |
| SQL 웨어하우스 | SQL warehouse | SQL만 받는 컴퓨트. 크기(2X-Small~4X-Large)를 고르면 켜지고 꺼짐 | [00](lessons/00-overview-first-table.md) |
| 클러스터 | cluster | 드라이버 1대 + 워커 N대의 Spark 실행 묶음. 노트북·작업에 붙여 씀 | [00](lessons/00-overview-first-table.md) |
| Unity Catalog | — | `카탈로그.스키마.테이블` 이름과 위치·권한·소유자를 기록하는 카탈로그 서비스 | [00](lessons/00-overview-first-table.md) |
| Delta Lake | — | Parquet 파일 + `_delta_log` 커밋 기록으로 트랜잭션을 지원하는 테이블 형식 | [00](lessons/00-overview-first-table.md) |
| 커밋 | commit | `_delta_log/00000000000000000001.json` 같은 번호 붙은 파일 하나. 적힌 순간 새 버전이 보임 | [00](lessons/00-overview-first-table.md) |
| 레이크하우스 | lakehouse | 객체 스토리지의 개방형 파일 위에서 BI·ML·스트리밍을 같이 하는 구조 | [00](lessons/00-overview-first-table.md) |
| Databricks Runtime | DBR | Spark·Delta·Python 라이브러리를 묶은 실행 이미지. 18.x LTS = Spark 4.1.0 + Delta 4.2.0 | [00](lessons/00-overview-first-table.md) |

## 01. 런타임과 실행

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 드라이버 | driver | SQL을 받아 계획을 세우고 태스크를 나눠 주는 프로세스 | [01](lessons/01-lakehouse-runtime.md) |
| 워커·실행기 | worker·executor | 태스크를 받아 파일을 읽고 계산하는 프로세스 | [01](lessons/01-lakehouse-runtime.md) |
| 논리 계획 | logical plan | 테이블·필터·조인·집계를 나타낸 트리. 아직 실행 방법 없음 | [01](lessons/01-lakehouse-runtime.md) |
| 물리 계획 | physical plan | 조인 방식(브로드캐스트·정렬 병합), 스캔 방법이 정해진 트리 | [01](lessons/01-lakehouse-runtime.md) |
| 셔플 | shuffle | 키별로 행을 다시 나눠 다른 워커로 보내는 단계. 계획에서 `Exchange` | [01](lessons/01-lakehouse-runtime.md) |
| AQE | Adaptive Query Execution | 셔플 결과 크기를 보고 실행 중에 조인 방식·파티션 수를 바꿈 | [01](lessons/01-lakehouse-runtime.md) |
| Photon | — | Databricks의 C++ 벡터화 실행 엔진. 지원 안 되는 연산은 Spark로 되돌아감 | [01](lessons/01-lakehouse-runtime.md) |
| ANSI 모드 | ANSI mode | 잘못된 형 변환·오버플로를 NULL 대신 오류로. Spark 4·DBR 17+ 기본 켬 | [01](lessons/01-lakehouse-runtime.md) |
| 실행 지문 | fingerprint | 런타임·컴퓨트 종류·설정·시간대 등 결과에 영향을 주는 값 묶음 | [01](lessons/01-lakehouse-runtime.md) |

## 02. Delta 트랜잭션

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 트랜잭션 로그 | `_delta_log` | 버전마다 JSON 파일 하나. 줄마다 동작(action) 하나 | [02](lessons/02-delta-transactions.md) |
| 동작 | action | `add`(파일 추가), `remove`(파일 제외), `metaData`(스키마), `protocol`, `commitInfo` | [02](lessons/02-delta-transactions.md) |
| 스냅샷 | snapshot | 버전 N까지 적용한 결과 = 그 시점 살아 있는 파일 목록 + 스키마 | [02](lessons/02-delta-transactions.md) |
| 체크포인트(로그) | checkpoint | 기본 10커밋마다 쓰는 Parquet 요약. 처음부터 다시 읽지 않게 해 줌 | [02](lessons/02-delta-transactions.md) |
| 낙관적 동시성 제어 | OCC | 잠금 없이 계산한 뒤, 커밋 직전에 그사이 다른 커밋과 겹치는지 검사 | [02](lessons/02-delta-transactions.md) |
| 쓰기 충돌 | write conflict | 내가 읽은 범위에 다른 트랜잭션이 파일을 추가·제외함 → 예외 | [02](lessons/02-delta-transactions.md) |
| 시간 여행 | time travel | `VERSION AS OF 3`. 그 버전의 파일이 아직 지워지지 않았을 때만 가능 | [02](lessons/02-delta-transactions.md) |
| MERGE | — | 원본과 대상을 키로 맞춰 UPDATE·INSERT·DELETE를 한 커밋에 | [02](lessons/02-delta-transactions.md) |
| 삭제 표시 | tombstone | 행을 지우지 않고 `is_deleted=true`로 남겨 늦게 온 옛 이벤트가 되살리지 못하게 함 | [02](lessons/02-delta-transactions.md) |
| 변경 데이터 피드 | CDF | 행 단위 insert·update 전후·delete를 버전과 함께 읽는 기능 | [02](lessons/02-delta-transactions.md) |
| 스키마 강제·진화 | schema enforcement·evolution | 다른 열이 오면 거절(기본), 허락하면 열을 추가(autoMerge) | [02](lessons/02-delta-transactions.md) |

## 03. Unity Catalog

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 메타스토어 | metastore | UC의 최상위 컨테이너. 리전당 하나, 여러 작업 공간이 공유 | [03](lessons/03-unity-catalog.md) |
| 보안 개체 | securable | 권한을 붙일 수 있는 대상: 카탈로그·스키마·테이블·볼륨·외부 위치·스토리지 자격 증명 등 | [03](lessons/03-unity-catalog.md) |
| 주체 | principal | 사용자·그룹·서비스 주체(service principal) | [03](lessons/03-unity-catalog.md) |
| 권한 | privilege | `USE CATALOG`, `USE SCHEMA`, `SELECT`, `MODIFY`, `CREATE TABLE` 등 | [03](lessons/03-unity-catalog.md) |
| 소유자 | owner | 모든 권한 + 남에게 권한 부여 가능 | [03](lessons/03-unity-catalog.md) |
| 관리형 테이블 | managed table | UC가 정한 위치에 파일을 두고, DROP하면 파일도 정리 | [03](lessons/03-unity-catalog.md) |
| 외부 테이블 | external table | 내가 정한 경로(`LOCATION`). DROP해도 파일은 남음 | [03](lessons/03-unity-catalog.md) |
| 외부 위치 | external location | 스토리지 경로 + 그 경로용 스토리지 자격 증명 묶음 | [03](lessons/03-unity-catalog.md) |
| 자격 증명 발급 | credential vending | UC가 권한을 확인하고 테이블 경로 전용 임시 키(STS 토큰·SAS 등)를 컴퓨트에 줌 | [03](lessons/03-unity-catalog.md) |
| 접근 모드 | access mode | 클러스터가 UC 권한을 사용자별로 지키는 방식(표준·전용). UC를 쓰려면 둘 중 하나 | [03](lessons/03-unity-catalog.md) |

## 04. 수집과 스트리밍

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 구조적 스트리밍 | Structured Streaming | 새로 들어온 입력만 마이크로 배치로 처리하는 Spark 엔진 | [04](lessons/04-ingestion-streaming.md) |
| 체크포인트(스트리밍) | checkpoint | `offsets/`(이번 배치 범위), `commits/`(끝난 배치), `sources/`(처리한 파일 목록) | [04](lessons/04-ingestion-streaming.md) |
| 마이크로 배치 | micro-batch | 배치 번호가 붙은 처리 단위. 실패하면 같은 번호로 다시 | [04](lessons/04-ingestion-streaming.md) |
| `availableNow` 트리거 | availableNow trigger | 지금까지 도착한 입력을 다 처리하고 멈춤. 예약 작업으로 스트리밍을 돌릴 때 | [04](lessons/04-ingestion-streaming.md) |
| Auto Loader | `cloudFiles` | Databricks의 증분 파일 수집기. 발견 목록을 RocksDB에, 스키마를 따로 추적 | [04](lessons/04-ingestion-streaming.md) |
| 메달리온(브론즈·실버·골드) | medallion architecture | 원본 그대로 → 정리·중복 제거 → 업무 집계. 이름일 뿐 정확성 보장은 아님 | [04](lessons/04-ingestion-streaming.md) |
| 정확히 한 번 | exactly-once | 체크포인트 + 멱등 싱크(Delta)로 "같은 배치를 두 번 반영하지 않음" | [04](lessons/04-ingestion-streaming.md) |
| 업무 키 중복 제거 | deduplication by business key | `event_id` 같은 업무 키로 MERGE. 파일 수준 약속과 별개 | [04](lessons/04-ingestion-streaming.md) |
| 격리 | quarantine | 형식이 깨진 행을 버리지 않고 따로 모아 원인과 함께 남김 | [04](lessons/04-ingestion-streaming.md) |
| 선언형 파이프라인 | declarative pipelines | 테이블·뷰 정의로 데이터 흐름 그래프를 만들고 엔진이 실행. Databricks는 Lakeflow, OSS는 Spark 4.1+ | [04](lessons/04-ingestion-streaming.md) |
| 구체화된 뷰 | materialized view | 쿼리 결과를 테이블로 저장하고 갱신 때 다시 계산(가능하면 증분) | [04](lessons/04-ingestion-streaming.md) |

## 05. 성능과 비용

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 데이터 건너뛰기 | data skipping | 파일별 열 최솟값·최댓값으로 조건에 안 맞는 파일을 읽지 않음. 처음 32개 열 기본 | [05](lessons/05-performance-cost.md) |
| 작은 파일 문제 | small file problem | 파일이 많으면 목록·열기·메타데이터 비용이 데이터 읽기보다 커짐 | [05](lessons/05-performance-cost.md) |
| OPTIMIZE | — | 작은 파일을 목표 크기(Databricks 기본 자동 조정, OSS 1GB)로 다시 씀 | [05](lessons/05-performance-cost.md) |
| Z-order | — | 여러 열 값을 섞은 순서로 행을 정렬해 파일별 범위를 좁힘. OPTIMIZE 때 1회성 | [05](lessons/05-performance-cost.md) |
| 리퀴드 클러스터링 | liquid clustering | `CLUSTER BY (열)`을 테이블에 저장. OPTIMIZE가 점진적으로 그 열 기준으로 모음. 키 변경 가능 | [05](lessons/05-performance-cost.md) |
| 파티셔닝 | partitioning | 열 값마다 폴더를 나눔. 값 종류가 많으면 작은 파일 폭증 → 새 테이블은 리퀴드 권장 | [05](lessons/05-performance-cost.md) |
| 예측 최적화 | predictive optimization | Databricks가 UC 관리형 테이블에 OPTIMIZE·VACUUM을 자동 실행 | [05](lessons/05-performance-cost.md) |
| 디스크 캐시 | disk cache | 워커 로컬 SSD에 원격 파일 사본. 두 번째 쿼리가 빨라지는 이유 | [05](lessons/05-performance-cost.md) |
| DBU | Databricks Unit | 컴퓨트 사용량 단위. 서버리스 SQL 2X-Small = 4 DBU/시간, Small = 12 | [05](lessons/05-performance-cost.md) |
| 업무 단위당 비용 | cost per unit of work | 총비용 ÷ 검증을 통과한 결과 수(주문 수, 리포트 수) | [05](lessons/05-performance-cost.md) |

## 06. 배포와 복구

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 작업 | Lakeflow Jobs | 태스크 여러 개를 순서·일정·재시도 규칙과 함께 실행. 옛 이름 Databricks Workflows | [06](lessons/06-delivery-recovery.md) |
| 태스크 | task | 노트북·Python·SQL·파이프라인 하나를 실행하는 단위. 앞 태스크에 의존 가능 | [06](lessons/06-delivery-recovery.md) |
| 재시도 | retry | 태스크 설정 `max_retries`. 같은 코드를 처음부터 다시 실행 | [06](lessons/06-delivery-recovery.md) |
| 수리 실행 | repair run | 실패한 태스크와 그 뒤 태스크만 다시 실행. 성공한 태스크는 건너뜀 | [06](lessons/06-delivery-recovery.md) |
| 멱등 | idempotent | 같은 입력으로 여러 번 실행해도 결과가 한 번 실행과 같음 | [06](lessons/06-delivery-recovery.md) |
| `txnAppId`·`txnVersion` | — | Delta 쓰기 옵션. 같은 앱 ID에서 이미 커밋한 버전 이하의 쓰기는 건너뜀 | [06](lessons/06-delivery-recovery.md) |
| 번들 | bundle | `databricks.yml`에 작업·파이프라인·대상을 적고 CLI로 검증·배포 | [06](lessons/06-delivery-recovery.md) |
| 대상 | target | 번들 안의 배포 환경 묶음(`dev`, `prod`). 작업 공간·스키마·실행 ID를 다르게 | [06](lessons/06-delivery-recovery.md) |
| 실행 ID | `run_as` | 작업이 실행될 때의 사용자·서비스 주체. 배포한 사람과 다를 수 있음 | [06](lessons/06-delivery-recovery.md) |
| 서비스 주체 | service principal | 자동화용 ID. 운영 작업의 실행 ID로 권장 | [06](lessons/06-delivery-recovery.md) |
| RESTORE | — | 테이블을 옛 버전 상태로 되돌리는 **새 커밋** | [06](lessons/06-delivery-recovery.md) |
| VACUUM | — | 보존 기간(기본 7일)이 지난, 어떤 버전도 안 쓰는 파일을 실제로 삭제 | [06](lessons/06-delivery-recovery.md) |
| 얕은 복제 | shallow clone | 커밋 기록만 새로 만들고 데이터 파일은 원본 것을 참조 | [06](lessons/06-delivery-recovery.md) |
| 깊은 복제 | deep clone | 데이터 파일까지 복사. 원본과 독립 | [06](lessons/06-delivery-recovery.md) |
| RPO·RTO | recovery point·time objective | 복구 목표 시점(데이터 손실 허용 범위)·복구 목표 시간 | [06](lessons/06-delivery-recovery.md) |

## 07. 운영과 장애 훈련

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 런북 | runbook | 증상별 확인 명령·복구 절차를 미리 적은 문서 | [07](lessons/07-research-capstone.md) |
| 정답 검사 | oracle | 실행 결과와 비교할 독립적인 기대값(행 수, 고유 키 수, 합계) | [07](lessons/07-research-capstone.md) |
| 쿼리 ID | query ID | 체크포인트 `metadata` 파일에 저장된 ID. Delta 싱크의 `txn` 앱 ID로 쓰임 | [07](lessons/07-research-capstone.md) |
| 배치 ID | batch ID | 체크포인트 `commits/` 번호. Delta 싱크의 `txn` 버전으로 쓰임 | [07](lessons/07-research-capstone.md) |
| 권한 사슬 | privilege chain | 테이블을 읽으려면 `USE CATALOG` + `USE SCHEMA` + `SELECT`가 모두 필요 | [07](lessons/07-research-capstone.md) |
| 영향 범위 | blast radius | 잘못된 데이터가 흘러간 다운스트림 테이블·대시보드·작업 | [07](lessons/07-research-capstone.md) |
| 사후 분석 | postmortem | 타임라인·원인·영향·복구·재발 방지를 비난 없이 기록 | [07](lessons/07-research-capstone.md) |
| 고정 커밋 | pinned commit | 소스를 읽을 때 태그가 아니라 커밋 SHA로 위치를 고정 | [07](lessons/07-research-capstone.md) |
| 시스템 테이블 | system tables | Databricks의 `system.access.audit`·`system.lakeflow.*`·`system.billing.*` 운영 기록 | [07](lessons/07-research-capstone.md) |
