# MySQL — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

MySQL 서버가 SQL을 해석하고 실행 계획을 만들면 InnoDB가 인덱스·버퍼·트랜잭션을 처리합니다. clustered index에 저장된 행, undo로 읽는 과거 버전, redo와 binlog의 복구 책임을 순서대로 연결합니다. PostgreSQL과 같은 isolation 이름이어도 결과를 새로 검산합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](labs/README.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. engine_lab의 합성 SQL 정답을 확보한 뒤 다중 세션 실습으로 넘어갑니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | SQL·clustered index: PK와 secondary index의 접근 비용이 다르다 | [설명 1](lessons/01-foundations-storage.md) |실제 엔진 fixture를 실행하고 1강의 PK·secondary 조회 비교 — [실습으로 이동](labs/README.md) | 행 정답과 실행 계획의 접근 경로 | 제공 코드 + 수동 절차 |
| 02 | buffer·redo·MVCC: dirty page와 commit, snapshot을 나누어 본다 | [설명 2](lessons/02-buffer-redo-mvcc.md) |BEGIN/첫 consistent read/current read 시간표 실행 — [실습으로 이동](lessons/02-buffer-redo-mvcc.md) | 시점별 보이는 값과 transaction 상태 | 수동 절차 |
| 03 | 잠금·트랜잭션: 대기와 deadlock은 다른 상태다 | [설명 3](lessons/03-locking-transactions.md) |두 세션의 접근 순서를 바꾸고 진단·재시도 — [실습으로 이동](lessons/03-locking-transactions.md) | lock edge, deadlock 증거, 업무 불변식 회복 | 수동 절차 |
| 04 | optimizer·실행: 분포와 인덱스가 계획을 바꾼다 | [설명 4](lessons/04-optimizer-execution.md) |편중 fixture와 복합 인덱스를 설계하고 EXPLAIN 비교 — [실습으로 이동](lessons/04-optimizer-execution.md) | estimated/actual rows, 정렬과 쓰기 비용 | 직접 구현 |
| 05 | DDL·복구: metadata lock과 데이터 복원은 별도 관문이다 | [설명 5](lessons/05-maintenance-recovery.md) |MDL 대기 실습 후 별도 환경에서 backup/PITR 수행 — [실습으로 이동](lessons/05-maintenance-recovery.md) | blocker 해소, 복원본 행·불변식 | 수동 절차 + 별도 환경 |
| 06 | binlog·GTID·복제: 로그 위치만으로 업무 정합성이 완성되지 않는다 | [설명 6](lessons/06-binlog-replication.md) |source/replica topology를 만들고 지연·장애 시간표 적용 — [실습으로 이동](lessons/06-binlog-replication.md) | committed/visible/lost 상태 원장 | 별도 환경 |
| 07 | 운영·보안·연구: 최소 권한과 한 가지 개선을 검증한다 | [설명 7](lessons/07-production-research.md) |Performance Schema 조사와 권한 음성 테스트, 미니 연구 — [실습으로 이동](lessons/07-production-research.md) | 원인 가설·수정·회귀 증거 | 수동 절차 + 직접 구현 |

## 4. 어디까지 제공되는가

단일 노드 engine runner와 SQL fixture가 제공됩니다. replica·Group Replication·PITR 토폴로지 및 실제 장애/디스크 손실 실험은 별도 구성입니다. offline_lab은 InnoDB 실행기가 아닙니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](labs/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
