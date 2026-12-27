# PostgreSQL — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 인덱스가 있어도 왜 전체를 읽을까?

**Why scan the table when an index exists?**

**해설 / Reading**　기초 / Basic

주문 1만 건 중 9천 건이 배송 완료라면 인덱스에서 위치를 찾아 원본 행을 다시 읽는 일이 많습니다. 페이지를 순서대로 훑는 쪽이 더 저렴할 수 있습니다.

If 9,000 of 10,000 orders have shipped, an index may lead back to most table pages. A sequential scan can cost less.

같은 열에서 보류된 주문 세 건만 찾으면 선택도와 실행 계획이 달라질 수 있습니다. 예상 행 수와 실제 행 수가 벌어지면 통계부터 확인하세요.

Looking up three pending orders changes selectivity. Compare estimated and actual rows before blaming the index.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

두 세션에서 대기한 문장과 잠금을 쥔 문장을 짝짓는다.

Match a waiting statement to the transaction holding its lock.

[과제 자료 / Exercise material](lessons/03-locks.md) · [원리 더 읽기 / Further reading](lessons/04-planner-indexes.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 이 코스의 구성

PostgreSQL을 **내부 구성 요소 하나씩** 열어 보는 **기본 트랙(딥다이브 8강)** 과, 그 위에서 소스 코드·PITR·평가 과제를 다루는 **심화 트랙(14모듈)** 으로 나뉩니다.

기본 트랙의 모든 강의는 같은 틀입니다.

| 순서 | 섹션 | 무엇을 얻나 |
| --- | --- | --- |
| 1 | 쉬운 말로 먼저 | 용어를 비유와 함께 표로 정리 |
| 2 | 구조 | 프로세스·메모리·파일이 어떻게 연결되는지 (다이어그램) |
| 3 | 동작 흐름 | 명령 하나가 실제로 처리되는 순서 (시퀀스 다이어그램) |
| 4 | 기능 한눈에 | 주요 기능과 대표 명령 |
| 5 | LAB | 복사해서 실행하는 bash 명령, 실측 예상 출력, 정리 명령 |
| 6 | 제약사항 | 무엇이 안 되고, 그때 무슨 일이 생기고, 어떻게 대비하나 |
| 7 | 문제 해결 | 증상별로 먼저 볼 것 |
| - | 확인 문제 | 접어 둔 답과 함께 |

막히는 용어는 [쉬운 용어 사전](glossary.md)에서 찾습니다.

## 2. 준비

| 항목 | 내용 |
| --- | --- |
| OS | Ubuntu 22.04/24.04, Amazon Linux 2023, Windows는 WSL2(Ubuntu) + Docker Desktop |
| 도구 | Docker Engine과 Compose 플러그인, bash. psql은 컨테이너 안의 것을 쓰므로 설치하지 않아도 됨 |
| 자원 | CPU 2코어, RAM 2GB, 디스크 2GB 정도 |
| 버전 | `postgres:18.7-trixie` 이미지 (Docker 29.9, Compose v5.7에서 실행) |

```bash
git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git
cd engineering-foundations-lab
source databases/postgresql/labs/env.sh   # pg, pgsh, pgr, lab_up 함수
lab_up                                     # 처음이면 초기 데이터 생성까지 약 10초
pg -c "SELECT count(*) FROM commerce.orders"   # 100000
```

Amazon Linux 2023에서 Docker 설치: `sudo dnf install -y docker && sudo systemctl enable --now docker`, Compose 플러그인은 [Docker 문서](https://docs.docker.com/compose/install/linux/)를 따릅니다. 이전에 루트 Compose를 썼다면 [기존 환경 전환 안내](../shared/compose-migration.md)를 먼저 봅니다.

[`labs/env.sh`](labs/env.sh)의 함수:

| 함수 | 하는 일 |
| --- | --- |
| `pg` | 컨테이너 안의 `psql -X -U lab -d lab` 실행. `-c`, `-At`, heredoc 모두 사용 가능 |
| `pgsh` | 컨테이너 안에서 셸 명령 실행 (`ps`, `pg_dump` 등) |
| `pgr` | 06강 복제본 컨테이너의 psql |
| `lab_up` | Compose 기동, Healthy까지 대기, 실험용 스키마 `dd` 생성(원본 `commerce` 데이터는 건드리지 않음). 옛 이름 `pg_up`도 같음 |
| `lab_check` | 초기 데이터와 `dd` 쓰기 확인. 통과면 `OK: ...`, 실패면 `FAIL: 이유` |
| `lab_down` | 컨테이너·볼륨·06강 복제본(`pg-replica`)까지 삭제 |

강의 전체 검증: 저장소 루트에서 `python3 scripts/lab_run.py databases/postgresql`(전체, 약 2분 30초) 또는 `python3 scripts/lab_run.py databases/postgresql 03`(한 강의). 강의의 **예상 출력** 블록은 이 러너가 실제 출력과 비교합니다. PID·XID·LSN·시간처럼 실행마다 바뀌는 숫자는 비교에서 가립니다.

## 3. 기본 트랙: 딥다이브 8강

| 강의 | 구성 요소 | 핵심 질문 | 대표 LAB | 예상 시간 |
| --- | --- | --- | --- | --- |
| [00](lessons/00-overview-first-query.md) | 전체 구조 + 첫 쿼리 | SQL 한 줄은 어떤 프로세스를 거쳐 결과가 되나? | 프로세스 보기, 접속마다 fork 확인, 첫 EXPLAIN | 3시간 |
| [01](lessons/01-storage-wal.md) | 페이지·버퍼·WAL | [커밋 응답을 못 받은 주문은 저장됐을까?](lessons/01-storage-wal.md#client-outcomes) | 행의 위치와 WAL 양, 강제 종료 후 복구, [중복 없는 재시도](lessons/01-storage-wal.md#lab-client-ack) | 5시간 |
| [02](lessons/02-mvcc-isolation.md) | MVCC·격리 수준 | 각 세션은 어떤 버전을 보나? | RC vs RR, write skew와 SERIALIZABLE, 재시도 루프 | 5시간 |
| [03](lessons/03-locks.md) | 잠금·교착 | 누가 누구를 기다리나? | 대기 원인 찾기, deadlock, ALTER 잠금 줄서기, SKIP LOCKED | 5시간 |
| [04](lessons/04-planner-indexes.md) | 플래너·인덱스 | 왜 이 계획을 골랐나? | 인덱스 전후, 같은 인덱스 다른 선택, Index Only Scan, skip scan, 확장 통계 | 6시간 |
| [05](lessons/05-vacuum-hot.md) | VACUUM·HOT | 옛 버전은 언제 치워지나? | 부풀기와 재사용, 긴 트랜잭션의 방해, fillfactor와 HOT | 5시간 |
| [06](lessons/06-backup-replication.md) | 백업·복제 | 살릴 수 있는 사본은 어떻게 만드나? | pg_dump 복원 검증, 스트리밍 복제본, 슬롯 WAL 보관, promote | 6시간 |
| [07](lessons/07-operations.md) | 운영·장애 대응 | 증상에서 원인 세션까지 어떻게 좁히나? | pg_stat_statements, 접속 한도, 타임아웃, 종합 장애 훈련 | 5시간 |

합계 약 40시간입니다. 강의 순서대로 진행하며, 02와 03은 짝(같은 `dd.acct` 테이블), 05는 01·02의 결과를 이어서 해석합니다.

## 4. 심화 트랙

기본 트랙을 마친 뒤, 같은 주제를 **소스 코드·별도 토폴로지·평가 과제**까지 확장하는 14모듈(28주) 과정입니다. 상세 순서와 완료 기준은 [심화 트랙 안내](advanced/README.md)에 있습니다.

| 심화 강의 | 모듈 | 기본 트랙에서 이어지는 곳 |
| --- | --- | --- |
| [심화 01 관계 모델·SQL·프로세스](advanced/01-foundations-and-architecture.md) | M01–02 | 00 |
| [심화 02 페이지·버퍼·WAL](advanced/02-storage-buffer-wal.md) | M03–04 | 01 |
| [심화 03 MVCC·SSI·잠금](advanced/03-mvcc-ssi-locking.md) | M05–06 | 02, 03 |
| [심화 04 플래너·통계·인덱스](advanced/04-planner-and-indexes.md) | M07–08 | 04 |
| [심화 05 실행기·I/O·HOT·Vacuum](advanced/05-executor-and-maintenance.md) | M09–10 | 05 |
| [심화 06 복구·복제·타임라인](advanced/06-recovery-and-replication.md) | M11–12 | 06 (PITR 포함) |
| [심화 07 운영 판단·소스·캡스톤](advanced/07-production-and-capstone.md) | M13–14 | 07 |

## 5. 자료 모음

| 문서 | 역할 |
| --- | --- |
| [쉬운 용어 사전](glossary.md) | 강의 용어를 한곳에 |
| [운영 실습](operations.md) | 기준선·잠금·느린 쿼리·vacuum 진단 표 |
| [소스 읽기 지도](source-reading.md) | 동작별 PostgreSQL 소스 위치 |
| [평가·캡스톤](assessment.md) | 심화 트랙 평가 기준 |
| [SQL 자산](sql/00_setup.sql) | 초기 데이터, 연습 문제([01](sql/01_exercises.sql))·답([02](sql/02_solutions.sql)), 내부 진단([03](sql/03_internals.sql)) |
| [공통 캡스톤](../../capstones/data-pipeline-pg-kafka-ch.md) | PostgreSQL·Kafka·ClickHouse 통합 과제 |

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 주문 3번은 사라졌는데 다음 번호는 왜 4번일까?](lessons/08-objects-and-ownership.md)
- [09. 주문을 저장했는데 읽기 서버에는 왜 보이지 않을까?](lessons/09-routing-and-replay.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
