# Databricks — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 파일이 여러 개인데 어느 상태가 최신 테이블일까?

**Which files make up the latest table?**

**해설 / Reading**　기초 / Basic

작업이 새 파일을 기록한 직후 멈췄습니다. 폴더의 최신 파일을 모두 읽으면 아직 확정되지 않은 행까지 섞일 수 있습니다.

A writer stops after creating new files. Reading the newest files in a directory can include uncommitted rows.

Delta 테이블은 거래 기록인 트랜잭션 로그로 특정 버전에 포함될 파일을 정합니다. 복원 기준으로 파일 시각보다 독자가 읽은 버전을 먼저 적으세요.

A Delta table uses its transaction log to select the files in a version. Capture the version a reader saw before planning a restore.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

트랜잭션 전후 버전과 읽은 행을 대조해 되돌릴 지점을 고른다.

Compare the rows visible in two versions and choose a recovery point.

[과제 자료 / Exercise material](lessons/02-delta-transactions.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-table.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

Databricks는 컨트롤 플레인, 컴퓨트, 객체 스토리지, Unity Catalog가 각자 맡은 일을 하며 협력하는 플랫폼입니다. 그래서 이 코스는 **컴포넌트 하나씩 깊게 파고드는 강의 8개(00~07)**로 되어 있고, 모든 강의는 같은 틀입니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 정리 |
| 2 | 구조 | 물리 구조(어디서 돌아가나)와 논리 구조(무엇이 무엇을 가리키나) 그림 |
| 3 | 동작 흐름 | 요청 하나가 실제로 처리되는 순서(시퀀스 그림), 필요하면 상태 변화 그림 |
| 4 | 기능 한눈에 | 하고 싶은 일 → 명령·설정 |
| 5 | LAB | 복사해서 실행하는 bash 명령과 실제로 실행해 확인한 예상 출력 |
| 6 | 제약사항과 주의점 | 무엇이 안 되고, 왜 그렇고, 어떻게 대처하나 |
| 7 | 문제 해결 | 증상 → 원인 → 확인 명령 |
| - | 확인 문제 | 접어 둔 답과 함께 |

막히는 용어는 [용어 사전](glossary.md)에서 찾습니다.

## 2. 준비

| 항목 | 내용 |
| --- | --- |
| 실행 환경 | Ubuntu 24.04·Amazon Linux 2023·WSL2 Ubuntu. bash, Docker, Java 17 또는 21, Python 3.10+, jq, curl |
| 자원 | 여유 메모리 3GiB(Spark 드라이버 2GiB + UC 서버), 디스크 1.5GiB |
| 구성 | Spark Connect 서버(PySpark 4.1.1, delta-spark 4.2.0, unitycatalog-spark 0.4.1) + Unity Catalog OSS 0.4.0 컨테이너 |
| 비용 | 로컬 $0. 각 강의 끝의 선택 블록만 Databricks 작업 공간 필요([비용 표](README.md#비용)) |
| 시작 | [00 강의 LAB 0-1](lessons/00-overview-first-table.md#lab-0-1-세-층-띄우기)에서 `source …/env.sh` → `lab_up` |

## 3. 강의 순서

| 강의 | 컴포넌트 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-table.md) | 전체 구조 + 첫 테이블 | SQL 한 줄이 어떤 층을 거쳐 파일이 되나? | 세 층 띄우기, 테이블 폴더와 `_delta_log` 열기 | 2시간 |
| [01](lessons/01-lakehouse-runtime.md) | 런타임과 실행 계층 | 드라이버·실행기·계획은 어떻게 나뉘고, 런타임 차이는 어디서 결과를 바꾸나? | 실행 지문, EXPLAIN, 스캔 지표, ANSI·시간대 | 3시간 |
| [02](lessons/02-delta-transactions.md) | Delta 트랜잭션 | 커밋은 무엇이고, 동시에 쓰면 무슨 일이 생기나? | UPDATE의 파일 교체, 고아 파일, 쓰기 충돌, MERGE 계약, CDF | 5시간 |
| [03](lessons/03-unity-catalog.md) | Unity Catalog | 권한은 어디서 검사되고, 무엇이 그것을 우회하나? | 권한 사슬, 자격 증명 발급, 경로 직접 읽기, 이름과 파일 수명 | 4시간 |
| [04](lessons/04-ingestion-streaming.md) | 수집과 스트리밍 | 체크포인트는 무엇을 약속하고 무엇을 약속하지 않나? | 브론즈 스트림, 중복 이벤트, 실버 MERGE, 선언형 파이프라인 | 5시간 |
| [05](lessons/05-performance-cost.md) | 성능과 비용 | 읽는 파일 수를 어떻게 줄이고, 비용은 어떻게 비교하나? | 작은 파일, 파일 통계, 리퀴드 클러스터링, 업무 단위당 비용 | 4시간 |
| [06](lessons/06-delivery-recovery.md) | 배포와 복구 | 재시도를 안전하게 만들고, 어디까지 되돌릴 수 있나? | 멱등 쓰기, 백필 함정, RESTORE, 얕은 복제, VACUUM, 번들 검토 | 4시간 |
| [07](lessons/07-research-capstone.md) | 운영과 장애 훈련 | 증상에서 원인까지 어떤 순서로 좁히나? | 체크포인트 삭제 중복, 403 진단, Delta 소스 판정 줄, 사후 분석 | 4시간 |

강의는 앞 강의의 테이블에 의존하지 않습니다. 각 강의 LAB은 자기 스키마(`shop`, `rt`, `tx`, `main.sales`, `ingest`, `perf`, `ops`, `drill`)를 처음에 지우고 새로 만듭니다. 다만 `lab_up`은 한 번 해 둔 상태를 전제로 합니다.

## 4. 강의마다 남길 것

각 LAB에서 `입력 → 예상 → 실제 출력 → 이유 → 제약`을 짧게 적습니다. 예상 출력과 다르면 먼저 같은 명령을 다시 실행해 보고(시간·경로처럼 바뀌는 값은 러너가 가립니다), 그래도 다르면 그 강의의 **7. 문제 해결** 표에서 증상을 찾습니다.

| 강의 | 완료 증거 |
| --- | --- |
| 00 | 테이블 폴더의 Parquet 파일과 `_delta_log` 커밋 파일을 짚어 설명 |
| 01 | 실행 지문(Spark·Delta 버전, ANSI, 시간대)과 계획의 스캔·셔플 위치 |
| 02 | UPDATE 한 번의 `remove`·`add`, 쓰기 충돌 오류 이름과 재시도 결과 |
| 03 | 403 → 권한 추가 → 읽기 성공 순서, 경로 우회가 되는 이유 |
| 04 | 다시 실행해도 행이 늘지 않는 이유(체크포인트)와 다른 파일 중복이 들어가는 이유 |
| 05 | OPTIMIZE·클러스터링 전후 `files_read`, 두 설정의 업무 단위당 비용 |
| 06 | 멱등 쓰기의 `txn` 기록, 건너뛴 백필, VACUUM 뒤 읽기 실패 |
| 07 | 장애 하나의 사후 분석(타임라인·근거·복구·재발 방지) |

## 5. 마치고 다음으로

- [모듈별 심화 과제](curriculum.md)에서 부족한 영역을 골라 확장합니다.
- 실제 Databricks를 쓸 수 있으면 각 강의의 선택 블록을 Free Edition에서 실행하고, 로컬 결과와 다른 점을 [검증 기록](labs/validation.md) 형식으로 남깁니다.
- [평가](assessment.md)의 미니 캡스톤으로 마무리합니다.
