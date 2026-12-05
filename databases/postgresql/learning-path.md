# PostgreSQL — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

PostgreSQL은 SQL 요청을 계획하고 실행하며, 여러 세션의 변경을 트랜잭션으로 관리하는 관계형 데이터베이스입니다. 행은 페이지에 저장되고 MVCC가 보이는 버전을 정하며 WAL이 복구의 근거를 남깁니다. 먼저 같은 SQL의 결과를 예측한 뒤 페이지·잠금·실행 계획으로 그 결과가 나온 이유를 확인합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](../shared/environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. SQL 결과의 행·합계, 세션 상태와 EXPLAIN 결과를 보존합니다. 단일 서버 접속 성공과 복구·복제 완료는 별도입니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | SQL·세션: 요청마다 결과의 의미와 실행 주체가 있다 | [설명 1](lessons/01-foundations-and-architecture.md) |5행 NULL·중복 반례를 계산하고 세 세션의 생명주기 실험을 수행 — [실습으로 이동](lessons/01-foundations-and-architecture.md) | 손계산 결과와 실제 행, pg_stat_activity의 세션 상태 | 수동 절차 |
| 02 | 페이지·버퍼·WAL: 변경된 메모리와 내구성 기록의 역할이 다르다 | [설명 2](lessons/02-storage-buffer-wal.md) |강의의 페이지 크기와 ROLLBACK/WAL 비교 SQL을 순서대로 실행 — [실습으로 이동](lessons/02-storage-buffer-wal.md) | 논리 행/물리 크기, 트랜잭션 전후 WAL 위치 | 수동 절차 |
| 03 | MVCC·SSI·잠금: 읽는 시점과 경쟁하는 쓰기를 분리한다 | [설명 3](lessons/03-mvcc-ssi-locking.md) |A/B/관측 세션을 나누어 snapshot·write skew·deadlock 시간표 실행 — [실습으로 이동](lessons/03-mvcc-ssi-locking.md) | 각 세션의 결과, 대기 관계, 실패 뒤 재시도 결과 | 수동 절차 |
| 04 | planner·index: 추정한 행 수가 접근 경로 선택에 영향을 준다 | [설명 4](lessons/04-planner-and-indexes.md) |상관 데이터·통계·복합 인덱스를 바꾸고 EXPLAIN 비교 — [실습으로 이동](lessons/04-planner-and-indexes.md) | estimated/actual rows, buffer와 쓰기 비용 | 수동 절차 |
| 05 | 실행·유지보수: sort·HOT·vacuum은 자원과 가시성의 영향을 받는다 | [설명 5](lessons/05-executor-and-maintenance.md) |sort spill과 긴 snapshot 실험을 하나씩 수행 — [실습으로 이동](lessons/05-executor-and-maintenance.md) | temp I/O, HOT 조건, 정리 전후 상태 | 수동 절차 |
| 06 | 복원·복제: 백업 파일과 읽을 수 있는 복구본은 다르다 | [설명 6](lessons/06-recovery-and-replication.md) |먼저 별도 DB 논리 복원; 이후 별도 토폴로지의 PITR·복제 명세 수행 — [실습으로 이동](lessons/06-recovery-and-replication.md) | 원본/복구본 정답 일치, 복제 위치·손실 구간 | 수동 절차 + 별도 환경 |
| 07 | 운영·소스 연구: 증상에서 원인 가설로 좁힌다 | [설명 7](lessons/07-production-and-capstone.md) |읽기 전용 조사 → 최소 권한 실험 → 한 현상의 소스 추적 — [실습으로 이동](lessons/07-production-and-capstone.md) | 관측·반례·변경 전후 결과와 미니 캡스톤 | 수동 절차 + 직접 구현 |

## 4. 어디까지 제공되는가

기본 Compose는 단일 서버입니다. PITR용 archive, standby·logical subscriber, failover/fencing과 운영 HA는 강의의 별도 구축 단계입니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](../shared/compose-validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
