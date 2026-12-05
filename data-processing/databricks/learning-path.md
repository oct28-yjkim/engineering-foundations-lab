# Databricks — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

Databricks는 데이터 처리 runtime, Delta 테이블, 권한·거버넌스, 작업 배포를 묶은 관리형 플랫폼입니다. Spark 계산, Delta commit, Unity Catalog 인가와 Jobs 실행은 책임이 다릅니다. 먼저 허가된 학습 schema에서 작은 Delta 변경의 정답을 확인합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](labs/README.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. Delta SQL을 구역별로 실행해 물리 3행·active 2행·active amount 합 175를 검산합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | 플랫폼·runtime: 실행 주체와 runtime 지문을 고정한다 | [설명 1](lessons/01-lakehouse-runtime.md) |학습 workspace/compute/schema 준비와 실제 query history 확인 — [실습으로 이동](labs/README.md) | DBR/warehouse·identity·query ID | 별도 환경 + 수동 절차 |
| 02 | Delta: snapshot과 MERGE의 업무 규칙을 분리한다 | [설명 2](lessons/02-delta-transactions.md) |제공 delta-contract.sql을 구역별 실행하고 replay — [실습으로 이동](labs/README.md) | version·tombstone·175 정답 유지 | 제공 코드 + 별도 환경 |
| 03 | Unity Catalog: 계층 권한과 storage 우회를 함께 확인한다 | [설명 3](lessons/03-unity-catalog.md) |학습 identity 둘의 허용/거부 matrix 구성 — [실습으로 이동](lessons/03-unity-catalog.md) | table/volume·직접 storage 접근 결과 | 직접 구현 + 별도 환경 |
| 04 | 수집·streaming: 발견한 파일과 처리한 업무 이벤트는 다르다 | [설명 4](lessons/04-ingestion-streaming.md) |Auto Loader/CDC의 checkpoint·재개 과제 구성 — [실습으로 이동](lessons/04-ingestion-streaming.md) | 입력 원장과 sink version 대조 | 직접 구현 + 별도 환경 |
| 05 | 성능·비용: 성공한 업무 단위당 비용을 비교한다 | [설명 5](lessons/05-performance-cost.md) |같은 입력·결과에서 Photon/배치 설정 대조 — [실습으로 이동](lessons/05-performance-cost.md) | 정답·runtime·시간·비용 조건 | 별도 환경 |
| 06 | 배포·복구: 코드·run-as·복구 객체를 묶어 관리한다 | [설명 6](lessons/06-delivery-recovery.md) |Jobs/Bundles와 독립 복원 시나리오 작성·실행 — [실습으로 이동](lessons/06-delivery-recovery.md) | 실행 identity·artifact·복구 시점 | 직접 구현 + 별도 환경 |
| 07 | 연구: 공개 구현과 관리형 내부를 구분한다 | [설명 7](lessons/07-research-capstone.md) |orders lakehouse 한 경로의 재현·반례 — [실습으로 이동](lessons/07-research-capstone.md) | 실측 자료와 추정의 경계 | 직접 구현 + 별도 환경 |

## 4. 어디까지 제공되는가

관리형 환경용 SQL fixture와 수동 과제가 제공됩니다. workspace·compute·UC 권한·비용은 사용자가 준비하며 계정별 기능 가용성을 확인합니다. 로컬 Spark 결과로 Photon·UC를 이수하지 않습니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
