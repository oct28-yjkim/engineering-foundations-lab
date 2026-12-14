# MySQL: Zero to Hero → InnoDB Internals & Production Engineering

[전체 지도](../../STUDY_GUIDE.md) › [데이터베이스](../README.md) › MySQL

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

SQL 기초에서 InnoDB의 페이지·버퍼·redo·undo·read view를 거쳐 잠금, 최적화, 복구·복제, 소스 코드까지 연결하는 **28주·14모듈·8강** 과정입니다. 목표는 설정값을 외우는 것이 아니라, 업무 불변식이 언제 깨지는지 재현하고 관측·구현 근거로 개선안을 검증하는 것입니다. 학습 기간 자체가 전문성을 보장하지는 않습니다.

기준은 **MySQL Community Server 8.4 LTS / InnoDB**, 재현용 이미지는 `mysql:8.4.11`입니다. 이 번호를 MySQL 전체 배포판의 최신 버전이라는 의미로 사용하지 않습니다. 실제 서버 버전·이미지 digest·설정은 매 실행에 기록하고, 소스 기준은 [읽기 지도](source-reading.md)에서 확인합니다. MariaDB, Aurora MySQL, HeatWave, NDB의 내부 동작·운영 보장을 이 트랙의 결과로 대체하지 않습니다.

## 기본 LAB 입구

**정상 기능 → 동작 원리 → 관측 → 제약 → 진단·복구** 순서로 시작합니다. 정상 InnoDB 트랜잭션과 SELECT를 먼저 실행하고 row lock·MDL·계획 변화의 차이를 배웁니다. [제품별 기본 LAB 카드](operations.md#basic-lab)에서 정상 결과·직접 볼 지표·자주 만나는 사건 2개·회복 검산과 환경 제공 범위를 확인합니다.

[공통 LAB 계약](../../foundations/lab-contract.md)을 적용하며 **28주 심화 과정을 먼저 마칠 필요는 없습니다.** 실행 환경이나 수동 준비가 필요한 단계는 준비/미실행으로 구분하고, 아래 심화 커리큘럼은 기본 LAB 이후 필요한 부분부터 확장합니다.

## 학습 순서

1. [커리큘럼](curriculum.md)과 [공통 선수 지식](../../foundations/systems-foundations.md)을 읽고 SQL·자료구조·OS·트랜잭션 진입 수준을 확인합니다.
2. [실제 엔진 실습](labs/README.md)에서 단일 서버를 준비하고 [운영 실습](operations.md)의 기준선·잠금/MDL·느린 쿼리 진단을 수행합니다.
3. 각 강의의 수동 실험에서 세션 순서·결과·오류를 기록하고 [소스 지도](source-reading.md)로 책임 경계를 추적합니다.
4. [평가 기준](assessment.md)에 범위별 증거를 모읍니다. 실행하지 않은 복구·복제·보안은 미검증으로 남깁니다.

| 모듈 | 강의 | 핵심 질문 |
| --- | --- | --- |
| MY01 | [00 개요와 첫 쿼리](lessons/00-overview-first-query.md) | 쿼리 한 줄은 서버 계층과 InnoDB의 어느 단계를 지나고, 어느 파일에 닿는가? |
| MY02 | [01 저장 구조](lessons/01-foundations-storage.md) | 클러스터형·보조 인덱스와 PK 순서가 페이지 수와 조회 경로를 어떻게 바꾸는가? |
| MY03–04 | [02 버퍼 풀·redo·undo·MVCC](lessons/02-buffer-redo-mvcc.md) | 커밋된 변경은 무엇에 기록되며, 각 읽기는 어떤 버전을 보는가? |
| MY05–06 | [03 잠금과 트랜잭션](lessons/03-locking-transactions.md) | 갭 잠금·교착·write skew를 어떻게 재현하고 재시도를 설계하는가? |
| MY07–08 | [04 옵티마이저와 실행](lessons/04-optimizer-execution.md) | 추정이 틀린 지점과 실제 비용을 분리할 수 있는가? |
| MY09–10 | [05 DDL·백업·복구](lessons/05-maintenance-recovery.md) | MDL 줄서기를 막고, 실수 직전 시점을 복원해 업무 상태를 검산할 수 있는가? |
| MY11–12 | [06 binlog·GTID·복제](lessons/06-binlog-replication.md) | 커밋·수신·적용·읽기 가시성의 경계는 어디인가? |
| MY13–14 | [07 운영·관측·보안](lessons/07-production-research.md) | 느린 원인을 다이제스트·잠금 대기로 좁히고 최소 권한을 시험할 수 있는가? |

모든 강의는 [강의 표준](../../foundations/lesson-standard.md)의 여덟 칸(쉬운 말 → 구조(물리·논리 그림) → 동작 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)을 따르고, LAB은 `mysql:8.4.11`에서 실측한 출력입니다. 용어는 [용어 사전](glossary.md)에 모았습니다. 05·06강은 같은 Compose 프로젝트에 두 번째 서버(`replica`)를 띄워 복원·복제를 실제로 실행합니다(메모리 1GB 추가, 비용 없음). 강의마다 `## 2. 구조` 안에 **컴포넌트별 상세**(부품마다 하는 일 · 구조 · 동작 · 저장 형식 · 기본값과 제약 · 관측) 카드가 있고, 디스크에 남는 부품은 **파일 형식**(바이트 오프셋 표)을 붙였습니다. LAB에서 `.ibd`·redo·doublewrite·undo·binlog·relay log 파일을 [innodb_files.py](labs/innodb_files.py)로 직접 엽니다.

권장 페이스는 **28주 × 주 12시간 = 336시간**이며 선수 지식 보충, 별도 토폴로지 구축, 미통과 실험 반복은 추가 시간입니다. MY14는 앞선 자산을 재사용하는 **2주 미니 연구**입니다. 큰 통합은 별도 [8주 트랜잭션·복구 캡스톤](../../capstones/mysql-transaction-recovery.md)으로 분리합니다.

## 제공 범위와 실행 경계

| 표시 | 제공·학습 내용 | 완료 증거 |
| --- | --- | --- |
| LOCAL-ENGINE / OPERATIONS | 주 실습: 단일 MySQL·정상 기준선·운영 사건 진단 | 실제 서버 출력·사건 2개·회복 후 업무 검산 |
| LOCAL-SESSIONS | 강의의 2–3세션 MVCC·잠금·MDL 수동 과제 | 실행 순서·connection ID·대기·최종 불변식 |
| RESTORE-LAB | 별도 target의 백업 복원·binlog PITR·실패 주입 설계 | 복원 후 업무 원장·경계·RPO/RTO; 자동 배포 없음 |
| REPLICA-LAB | 비동기/세미동기·GTID·승격·Group Replication 비교 과제 | 실제 다중 서버·실패 이력·읽기 검산; 자동 배포 없음 |
| SECURITY-LAB / BUILD | 서로 다른 주체의 권한/TLS 시험, 일치하는 소스의 debug/test 과제 | 실제 자격 증명별 거부·허용, 빌드/테스트 출력 |
| OFFLINE (선택 보조) | `index-lookup`, `read-view`, `deadlock`, `commit-recovery`의 원리 모형 | 독립 기대값·반례·생략 조건; 운영 통과 증거 아님 |

CPU의 `commit-recovery`는 durable marker를 입력받는 결정 모형입니다. 실제 redo 파일, fsync, binlog 복구, 전원 상실을 구현하지 않습니다. 단일 노드의 성공은 HA·PITR·replica 가시성·운영 보안을 증명하지 않습니다. 현재 검증 상태는 [검증 기록](labs/validation.md)에 따릅니다.

Docker 시작·접속·보존 절차는 [실습 안내](labs/README.md)의 전용 구성을 따르고 [운영 실습](operations.md)으로 진행합니다. 실제 환경이 없으면 설계·원리 학습만 진행하며 운영 관문은 미완료로 남깁니다. 기존 PostgreSQL/ClickHouse 볼륨이나 운영 서버를 실험 대상으로 사용하지 않습니다. 강의의 `sql` 블록은 [env.sh](labs/env.sh)의 `myl`로 개인 실습 schema `efl_lab`에서 실행합니다. 처음 상태로 돌릴 때는 `my_lab_schema`가 이 전용 Compose project 안의 `efl_lab`만 지우고 다시 만듭니다. `CREATE TABLE IF NOT EXISTS`로 예상과 다른 기존 fixture를 숨기지 않습니다. 강의 전체 자동 검증은 `python3 scripts/lab_run.py databases/mysql`입니다.

DDL은 implicit commit을 일으킬 수 있고, `EXPLAIN ANALYZE`는 대상 쿼리를 실제 실행합니다. `ROLLBACK`은 외부 API·이미 전송한 메시지·이미 발생한 I/O를 취소하지 않습니다. [공통 실험 방법](../../foundations/experiment-method.md)에 가설·음성 대조군·자원 상한·미검증 경계를 기록합니다.

공식 기준: [MySQL 8.4 매뉴얼](https://dev.mysql.com/doc/refman/8.4/en/), [8.4 릴리스 노트](https://dev.mysql.com/doc/relnotes/mysql/8.4/en/).

## 선택 원리 부록

[오프라인 원리 모형](labs/offline.md)은 인덱스·가시성·대기·commit 경계를 작은 입력으로 검산할 때 사용합니다. 필수 선행 과정이 아니며 코드와 기존 검증 기록은 보존합니다.

```bash
python3 -B databases/mysql/labs/offline_lab.py --lab all
```

## 벤치마크 재현 LAB

[벤치마크 재현 LAB](labs/benchmark.md): sysbench `oltp_read_write`로 스레드 수에 따른 처리량을 재고, 내구성 설정을 풀어도 빨라지지 않는 CPU 병목을 확인합니다. TPC-C 유사(sysbench-tpcc) 명령 포함. 공식 벤치마크 소개와 결과 읽는 법은 [DB 벤치마크 지도](../benchmarks/README.md)에 있습니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 주문 이력의 10번은 어느 파티션에 들어갈까?](lessons/08-objects-and-partitions.md)
- [09. 복제 대기가 끝나지 않으면 주문 조회를 어디로 보낼까?](lessons/09-routing-and-gtid.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
