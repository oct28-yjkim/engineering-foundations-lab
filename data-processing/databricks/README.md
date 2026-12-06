# Databricks — 레이크하우스를 컴포넌트별로 뜯어 보고 내 PC에서 실행하기

[전체 지도](../../STUDY_GUIDE.md) › [데이터 처리·Lakehouse](../README.md) › Databricks

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 강의마다 구조 그림 → 동작 흐름 → 복사해 실행하는 LAB → 제약사항 순서로 되어 있습니다.

Databricks를 "노트북에서 SQL을 돌리는 화면"이 아니라 **컨트롤 플레인(관리) · 컴퓨트(Spark·SQL 웨어하우스) · 객체 스토리지(Delta 테이블) · Unity Catalog(이름·권한)**가 맞물린 시스템으로 배웁니다. 각 컴포넌트가 무엇을 기록하고, 요청 하나가 어떤 순서로 지나가며, 어디서 어긋나면 어떤 증상이 나는지를 LAB으로 직접 확인합니다.

**LAB은 내 PC에서 $0으로 돌아갑니다.** Databricks 계정 없이 Spark Connect 서버(Spark 4.1.1 + Delta 4.2.0, Databricks Runtime 18 LTS와 같은 Delta 버전)와 Unity Catalog OSS 0.4.0 서버를 띄워, 실제 제품과 같은 모양의 클라이언트 → 컴퓨트 → 카탈로그 → 스토리지 경로를 만듭니다. Photon·Auto Loader·Lakeflow·시스템 테이블처럼 Databricks에만 있는 기능은 각 강의 끝의 **선택 블록**(Free Edition 또는 유료 작업 공간)으로 둡니다.

## 강의

| 강의 | 컴포넌트 | 핵심 질문 | 대표 LAB |
| --- | --- | --- | --- |
| [00](lessons/00-overview-first-table.md) | 전체 구조 + 첫 테이블 | SQL 한 줄이 어떤 층을 거쳐 파일이 되나? | 세 층 띄우기, `_delta_log` 열어 보기 |
| [01](lessons/01-lakehouse-runtime.md) | 런타임과 실행 계층 | 같은 SQL이 런타임마다 다른 결과를 내는 이유는? | 실행 지문, 물리 계획, ANSI·시간대 차이 |
| [02](lessons/02-delta-transactions.md) | Delta 트랜잭션 | 파일이 있어도 테이블에 안 보이는 때는? 두 쓰기가 부딪히면? | 커밋 기록, 고아 파일, 쓰기 충돌 재현, CDF |
| [03](lessons/03-unity-catalog.md) | Unity Catalog | 권한은 어디서 검사되고, 무엇이 그것을 우회하나? | 권한 한 층씩 주기, 자격 증명 발급, 경로 우회 |
| [04](lessons/04-ingestion-streaming.md) | 수집과 스트리밍 | 파일 한 번, 이벤트 한 번, 업무 결과 한 번은 왜 다른가? | 체크포인트, 중복 이벤트, MERGE, 선언형 파이프라인 |
| [05](lessons/05-performance-cost.md) | 성능과 비용 | 덜 읽으면 빨라지는 원리와, 빨라도 싸지 않은 경우는? | OPTIMIZE 20→1 파일, 리퀴드 클러스터링 8→1 파일 |
| [06](lessons/06-delivery-recovery.md) | 배포와 복구 | 재시도해도 한 번만 쓰려면? 어디까지 되돌릴 수 있나? | 멱등 쓰기, 백필 함정, RESTORE, VACUUM이 깨는 것 |
| [07](lessons/07-research-capstone.md) | 운영과 장애 훈련 | 증상에서 원인까지 같은 순서로 따라가려면? | 체크포인트 삭제 중복, 403 권한 사슬, 소스 판정 줄 |

막히는 용어는 [용어 사전](glossary.md)에서 찾습니다.

## LAB 환경

강의의 bash 블록은 저장소 루트의 터미널(Ubuntu·Amazon Linux·WSL2 Ubuntu)에서 실행합니다. [labs/env.sh](labs/env.sh)를 불러오면 환경 함수가 생깁니다. 자세한 구성은 [실습 안내](labs/README.md)에 있습니다.

```bash
source data-processing/databricks/labs/env.sh
lab_up      # Unity Catalog 컨테이너 + Spark Connect 서버 기동 (첫 실행은 jar 내려받기로 2~4분)
lab_check   # Delta 테이블 만들기·쓰기·읽기 한 바퀴
lab_down    # 프로세스·컨테이너·작업 폴더 삭제
```

강의 블록을 차례로 실행하고 예상 출력과 비교하려면 공통 러너를 씁니다([LAB 표준](../../foundations/lab-standard.md)).

```bash
python3 scripts/lab_run.py data-processing/databricks              # 전체 강의 (약 6분, 첫 실행은 jar 내려받기로 +3분)
python3 scripts/lab_run.py data-processing/databricks --mode smoke # lab_up → lab_check → lab_down
```

## 비용

| 경로 | 비용 | 무엇을 확인하나 |
| --- | --- | --- |
| 로컬 LAB(기본) | $0. 메모리 약 3GiB, 디스크 약 1.5GiB(jar·venv·이미지) | 강의 00~07의 모든 기본 LAB |
| Databricks Free Edition | $0. 서버리스만, SQL 웨어하우스 1개(2X-Small), 하루 할당량을 넘으면 그날 컴퓨트 정지([제한](https://docs.databricks.com/aws/en/getting-started/free-edition-limitations)) | 선택 블록: Photon 실행 지문, Auto Loader, Lakeflow, 번들 배포 |
| 유료 작업 공간 | 서버리스 SQL 2X-Small 4 DBU/시간 × DBU 단가. 단가 예시 $0.70이면 약 $2.8/시간 | 선택 블록 + 시스템 테이블(`system.billing.*`) |

DBU 단가는 클라우드·리전·플랜·계약마다 다르므로 [공식 요금 페이지](https://www.databricks.com/product/pricing/databricks-sql)에서 확인합니다. 선택 블록은 실습 뒤 웨어하우스를 멈추는 [`dbx_cloud_stop`](labs/README.md#선택-실제-databricks에서-실행)까지 포함합니다.

## 더 깊이

- [모듈별 심화 과제](curriculum.md): D01~D14 모듈이 어느 강의·LAB에 연결되고, 그 위에서 무엇을 더 해 볼지.
- [운영 런북](operations.md): 증상별 진단 순서와 실제 Databricks의 관측 위치(쿼리 프로필, 작업 실행, 시스템 테이블).
- [소스·논문 지도](source-reading.md): Delta 4.2.0 고정 커밋의 구현 경로, Delta Lake·Lakehouse·Photon 논문.
- [평가](assessment.md): 강의별 완료 기준과 미니 캡스톤.
- [검증 기록](labs/validation.md): LAB을 어떤 환경에서 실제로 돌렸는지.

## 다른 코스와 연결

- [Apache Spark](../spark/README.md): 실행 계획·셔플·구조적 스트리밍의 엔진 원리. 이 코스는 그 위의 테이블·권한·운영 계약에 집중합니다.
- [Apache Kafka](../../streaming/kafka/README.md): 오프셋·재처리 경계. 04·07강의 체크포인트와 비교합니다.
- [PostgreSQL](../../databases/postgresql/README.md)·[ClickHouse](../../databases/clickhouse/README.md): OLTP 원천과 분석 서빙. MVCC·병합 정책을 Delta의 OCC·OPTIMIZE와 대조합니다.

공식 입구: [Databricks 아키텍처](https://docs.databricks.com/aws/en/getting-started/high-level-architecture) · [Delta Lake 문서](https://docs.delta.io/latest/index.html) · [Unity Catalog OSS](https://docs.unitycatalog.io/) · [Spark Connect](https://spark.apache.org/docs/4.1.1/spark-connect-overview.html). 문서 확인일 2026-12-06.
