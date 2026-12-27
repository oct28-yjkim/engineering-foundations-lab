# PostgreSQL — 구성 요소별 딥다이브로 배우는 관계형 데이터베이스

[전체 지도](../../STUDY_GUIDE.md) › [데이터베이스](../README.md) › PostgreSQL

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.**

PostgreSQL을 **구성 요소 하나씩** 열어 봅니다. 프로세스 구조, 페이지와 WAL, MVCC, 잠금, 플래너와 인덱스, VACUUM, 백업과 복제, 운영을 차례로 다룹니다. 각 강의는 "쉬운 용어 → 구조 → 동작 흐름 → 기능 → 복사해서 실행하는 LAB → 제약사항 → 문제 해결 → 확인 문제" 순서이고, 모든 LAB은 **bash + Docker Compose**로 Ubuntu·Amazon Linux 2023·WSL2에서 같은 명령으로 실행합니다. LAB의 예상 출력은 PostgreSQL 18.7 컨테이너에서 실제로 실행한 값입니다.

[주문 실습 한 번에 실행하기](learning-path.md#order-lab)에서 응답 유실, 중복 주문, 마지막 한 권의 재고 경쟁, 복원 후 재청구를 비교합니다.

## 시작하기

| 순서 | 문서 | 내용 |
| --- | --- | --- |
| ① | [순서대로 읽고 실습하기](learning-path.md) | 준비물, 공통 함수(`labs/env.sh`), 기본·심화 트랙 구성 |
| ② | [00 한눈에 보기와 첫 쿼리](lessons/00-overview-first-query.md) | 프로세스 구조를 직접 보고 첫 실행 계획 읽기 |
| 참고 | [쉬운 용어 사전](glossary.md) | 강의를 읽다 막히는 용어 |
| 참고 | [환경 안내](../shared/environment.md) | PostgreSQL·ClickHouse 공통 Compose 규칙, 버전 고정 |

```bash
cd engineering-foundations-lab
source databases/postgresql/labs/env.sh
lab_up                 # 기동 + Healthy 대기 + 실험 스키마 dd
pg -c "SELECT version()"
lab_down               # 끝나면 컨테이너·볼륨 삭제
```

강의의 bash 블록 전체를 한 번에 실행하고 예상 출력과 비교하려면 저장소 루트에서 `python3 scripts/lab_run.py databases/postgresql`을 실행합니다([LAB 표준](../../foundations/lab-standard.md)).

## 기본 트랙: 구성 요소별 딥다이브

| 강의 | 구성 요소 | 한 줄 설명 |
| --- | --- | --- |
| [00](lessons/00-overview-first-query.md) | 전체 구조 + 첫 쿼리 | 접속마다 프로세스 하나, SQL 한 줄이 결과가 되는 경로 |
| [01](lessons/01-storage-wal.md) | 페이지·버퍼·WAL | 행의 물리 위치, 강제 종료 후 복구, [커밋 응답이 끊긴 주문 확인](lessons/01-storage-wal.md#client-outcomes) |
| [02](lessons/02-mvcc-isolation.md) | MVCC·격리 수준 | 스냅샷, write skew, [격리 수준별 중복 주문](lessons/02-mvcc-isolation.md#order-isolation) |
| [03](lessons/03-locks.md) | 잠금·교착 | 잠금 대기, deadlock, [마지막 한 권을 두고 경쟁하는 고객 10명](lessons/03-locks.md#order-stock) |
| [04](lessons/04-planner-indexes.md) | 플래너·인덱스 | 추정 행 수와 계획 선택, 커버링 인덱스, PG18 skip scan |
| [05](lessons/05-vacuum-hot.md) | VACUUM·HOT | 옛 버전 청소, 긴 트랜잭션의 방해, fillfactor와 HOT update |
| [06](lessons/06-backup-replication.md) | 백업·복제 | pg_dump 복원 검증, 스트리밍 복제본, 슬롯, promote |
| [07](lessons/07-operations.md) | 운영·장애 대응 | pg_stat_statements, 접속 한도, 타임아웃, 종합 장애 훈련 |

## 심화 트랙

기본 트랙 이후 소스 코드·PITR·별도 토폴로지·평가 과제까지 다루는 **14모듈·28주** 과정입니다. [심화 트랙 안내](advanced/README.md)에서 순서와 완료 기준을 봅니다.

| 심화 강의 | 모듈 | 핵심 질문 |
| --- | --- | --- |
| [심화 01](advanced/01-foundations-and-architecture.md) | M01–02 | 정답인 SQL과 빠른 SQL을 어떻게 구분하며, 요청은 어떤 경로로 실행되는가? |
| [심화 02](advanced/02-storage-buffer-wal.md) | M03–04 | 행 변경이 언제 메모리에 있고 언제 내구성을 얻는가? |
| [심화 03](advanced/03-mvcc-ssi-locking.md) | M05–06 | 각 세션은 무엇을 볼 수 있고, 어떤 업무 불변식이 깨질 수 있는가? |
| [심화 04](advanced/04-planner-and-indexes.md) | M07–08 | 추정 오차가 왜 잘못된 접근 경로로 이어지는가? |
| [심화 05](advanced/05-executor-and-maintenance.md) | M09–10 | 병렬성과 메모리가 왜 오히려 느려지게 만들며, 버전은 언제 회수되는가? |
| [심화 06](advanced/06-recovery-and-replication.md) | M11–12 | 백업을 실제로 살릴 수 있고, 장애조치 후 무엇을 잃을 수 있는가? |
| [심화 07](advanced/07-production-and-capstone.md) | M13–14 | [주문을 복원하고 결제를 재시도하면 두 번 청구될까?](advanced/07-production-and-capstone.md#order-payments) |

## 자료 모음

| 문서 | 역할 |
| --- | --- |
| [커리큘럼](curriculum.md) | 심화 트랙 주차별 계획과 선수 지식 |
| [운영 실습](operations.md) | 기준선·잠금·느린 쿼리·vacuum 진단 카드 |
| [소스 읽기 지도](source-reading.md) | 동작별 PostgreSQL 소스 위치 |
| [평가·캡스톤](assessment.md) | 심화 트랙 평가 기준 |
| [공통 캡스톤](../../capstones/data-pipeline-pg-kafka-ch.md) | PostgreSQL·Kafka·ClickHouse 통합 과제 |

## 실습 환경

| 항목 | 내용 |
| --- | --- |
| Compose | [compose.yaml](compose.yaml), 프로젝트 이름 `engineering-foundations-postgresql-lab` (다른 제품과 network·volume 공유 안 함) |
| 이미지 | `postgres:18.7-trixie` (`pg_stat_statements` 로드, `track_io_timing=on`) |
| 접속 | 컨테이너 안 `psql -U lab -d lab`, 호스트 `127.0.0.1:5432` (비밀번호 `lab_password`, 학습 전용) |
| 초기 데이터 | [00_setup.sql](sql/00_setup.sql): 사용자 1만, 상품 1천, 주문 10만, 주문 항목 30만, 계좌 2 (새 volume에서만 자동 생성) |
| 실험 객체 | 강의 LAB은 스키마 `dd`에만 테이블을 만들고 각 강의 끝에서 지움 |
| 기존 환경 | 루트 Compose를 썼다면 [기존 환경 전환 안내](../shared/compose-migration.md), 옛 볼륨 연결은 [compose.legacy-volume.yaml](compose.legacy-volume.yaml) |

SQL 자산: [01_exercises.sql](sql/01_exercises.sql)(SQL·운영 기본 문제), [02_solutions.sql](sql/02_solutions.sql)(답안), [03_internals.sql](sql/03_internals.sql)(읽기 전용 내부 상태 진단). 공식 기준: [PostgreSQL 18 문서](https://www.postgresql.org/docs/18/), [18 릴리스 노트](https://www.postgresql.org/docs/18/release-18.html).

## 벤치마크 재현 LAB

[벤치마크 재현 LAB](labs/benchmark.md): pgbench로 TPC-B 유사 부하를 걸고 클라이언트 수·`synchronous_commit`·스케일(행 잠금 경합)을 바꿔 TPS와 p50/p95/p99를 잽니다. 공식 벤치마크 소개와 결과 읽는 법은 [DB 벤치마크 지도](../benchmarks/README.md)에 있습니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 주문 3번은 사라졌는데 다음 번호는 왜 4번일까?](lessons/08-objects-and-ownership.md)
- [09. 주문을 저장했는데 읽기 서버에는 왜 보이지 않을까?](lessons/09-routing-and-replay.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
