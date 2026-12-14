# ClickHouse — 구성 요소별 딥다이브로 배우는 분석용 DB

[전체 지도](../../STUDY_GUIDE.md) › [데이터베이스](../README.md) › ClickHouse

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.**

ClickHouse를 **구성 요소 하나씩** 열어 봅니다. 기본 트랙의 각 강의는 "쉬운 용어 → 구조 → 동작 흐름 → 기능 → 복사해서 실행하는 LAB → 제약사항 → 문제 해결" 순서이고, 모든 LAB은 Docker로 띄운 단일 노드 서버에 `curl`로 SQL을 보내 따라 합니다. LAB 예상 출력은 ClickHouse 26.8.56.12에서 실제로 실행한 값입니다.

## 시작하기

| 순서 | 문서 | 내용 |
| --- | --- | --- |
| ① | [순서대로 읽고 실습하기](learning-path.md) | 기본·심화 트랙 구성과 강의 순서 |
| ② | [00 한눈에 보기와 첫 쿼리](lessons/00-overview-first-query.md) | 서버를 띄우고 curl로 첫 쿼리, 읽은 행 수 확인 |
| 참고 | [쉬운 용어 사전](glossary.md) | 강의를 읽다 막히는 용어 |
| 참고 | [LAB 도구](labs/README.md) | `chq`·`chj`·`qlog` 함수, 전체 LAB 일괄 검증 스크립트 |

## 기본 트랙: 구성 요소별 딥다이브

| 강의 | 구성 요소 | 한 줄 설명 |
| --- | --- | --- |
| [00](lessons/00-overview-first-query.md) | 전체 구조 + 첫 쿼리 | 접속 창구·쿼리 처리기·MergeTree·system 테이블의 역할 |
| [01](lessons/01-columns-and-types.md) | 열 저장·자료형·압축 | 쓴 열만 읽고, 타입과 코덱으로 작게 저장 |
| [02](lessons/02-mergetree-parts-index.md) | MergeTree | part·granule·정렬 키 목차로 읽을 범위 줄이기 |
| [03](lessons/03-query-execution.md) | 쿼리 실행 | SQL → 계획 → pipeline, 스레드·메모리 관측 |
| [04](lessons/04-insert-merge-mutation.md) | 쓰기 경로 | INSERT는 새 part, merge·mutation은 뒤에서 |
| [05](lessons/05-engines-and-mv.md) | 엔진 계열·MV | Replacing·Aggregating, Materialized View, projection |
| [06](lessons/06-joins-and-aggregation.md) | JOIN·집계 | hash JOIN, Dictionary, 근사 집계의 오차 |
| [07](lessons/07-operations.md) | 운영·장애 대응 | system 테이블로 원인 좁히기, TTL·백업·UNDROP |

## 심화 트랙

기본 트랙 다음에 정확성 증명·소스·분산을 다룹니다. 14개 모듈, 명목상 28주(주 12시간 기준 약 336시간) 과정이며 모듈별 통과 증거로 다음 단계에 진입합니다.

| 강의 | 주제 |
| --- | --- |
| [심화 01](advanced/01-foundations-and-types.md) | M01–M02 결과의 의미, 자료 표현, 비용 모델 |
| [심화 02](advanced/02-storage-and-pruning.md) | M03–M04 MergeTree 저장 구조와 읽기 범위 선택 |
| [심화 03](advanced/03-query-engine.md) | M05–M06 Analyzer·계획·Processor 실행 |
| [심화 04](advanced/04-joins-and-aggregation.md) | M07–M08 JOIN·집계·근사 알고리즘 |
| [심화 05](advanced/05-ingestion-and-correctness.md) | M09–M10 적재·병합·갱신·Replacing 정확성 |
| [심화 06](advanced/06-materialization-and-lifecycle.md) | M11–M12 집계 상태·MV·backfill·TTL |
| [심화 07](advanced/07-distributed-and-recovery.md) | M13–M14 분산·Keeper·복구·워크로드 관리 |

## 자료 모음

| 문서 | 역할 |
| --- | --- |
| [일정과 모듈](curriculum.md) | 28주 심화 계획과 단계별 통과 기준 |
| [운영 실습](operations.md) | 정상 기준선·query/part/merge 지표·사건 진단 카드 ([기본 LAB 카드](operations.md#basic-lab)) |
| [소스 읽기](source-reading.md) | 버전을 고정한 코드 탐색 지도 |
| [평가](assessment.md) | 종합 프로젝트와 구술 평가 |

공통 선수 과정은 [기초 원리](../../foundations/systems-foundations.md), 실험 규칙은 [측정 방법](../../foundations/experiment-method.md), 환경 범위는 [환경 안내](../shared/environment.md), LAB 공통 규칙은 [공통 LAB 계약](../../foundations/lab-contract.md)입니다. 두 DB를 연결하는 후속 과제는 [8주 실전 프로젝트](../../capstones/data-pipeline-pg-kafka-ch.md)입니다.

## 실행 범위

| 표시 | 의미 | 현재 저장소에서 제공하는 것 |
| --- | --- | --- |
| `LOCAL` | 단일 ClickHouse에서 실행 | Compose, 50만 이벤트 seed, SQL 연습과 관찰 쿼리 |
| `SOURCE` | 소스 탐색; 빌드·디버거는 별도 환경 | 고정 릴리스의 코드 탐색 지도와 검증 절차 |
| `CLUSTER-DESIGN` | 다중 노드가 필요한 설계·실행 과제 | 토폴로지, 장애 주입 계획, 검증 기준; 클러스터 배포 파일은 미제공 |
| `OPS-DESIGN` | 백업 저장소·제한 계정·설정 파일 등이 필요한 과제 | 운영 실험 명세; 백업 디스크나 부하 발생기는 미구성 |

`CLUSTER-DESIGN` 문서를 읽은 것과 실험을 완료한 것은 다릅니다. M13–M14의 실행 증거가 없으면 수료 기록에 **단일 노드 과정 완료, 분산·운영 검증 미완료**라고 남깁니다.

## 시작

저장소 루트에서 [ClickHouse 전용 Compose](compose.yaml)를 명시해 실행합니다. 프로젝트 `engineering-foundations-clickhouse-lab`은 PostgreSQL·다른 제품과 network·volume·수명 주기를 공유하지 않습니다. 명령은 bash 기준이며 한 줄씩 실행합니다.

이전에 루트 Compose를 사용했다면 **아래 기동 전에 [기존 환경 전환 안내](../shared/compose-migration.md)를 먼저 확인합니다.** 기본 구성은 새 프로젝트 volume을 사용하며 기존 데이터를 자동으로 옮기지 않습니다. 기존 컨테이너가 실행 중이면 같은 호스트 포트도 충돌할 수 있습니다.

```bash
source databases/clickhouse/labs/env.sh
lab_up                 # docker compose up -d --wait + seed 50만 행 확인
docker compose -f databases/clickhouse/compose.yaml exec clickhouse clickhouse-client --user lab --password lab_password --database lab
```

접속 후:

```sql
SELECT version(), timezone();
SELECT name, value FROM system.build_options WHERE name ILIKE '%VERSION%' OR name ILIKE '%GIT%';
SHOW CREATE TABLE lab.events;
SELECT count(), uniqExact(event_id), min(event_time), max(event_time) FROM lab.events;
CREATE DATABASE IF NOT EXISTS ch_course;
```

`lab.events`는 기본 연습용, `ch_course`는 교재가 지시하는 별도 실험용입니다. 첫 초기화 시 seed는 500,000행입니다. 기존 Docker 볼륨이 있으면 초기화 SQL 변경이 자동 적용되지 않습니다. 현재 행 수가 다르면 원인을 기록한 후 실험 기준선을 정합니다. 기존 볼륨을 지우거나 seed를 중복 적재하는 방식으로 숫자를 맞추지 않습니다.

Compose의 이미지 `26.8`은 패치가 바뀔 수 있는 태그입니다. `SELECT version()`·이미지 digest·빌드 commit을 기록하고 [소스 버전 대응 절차](source-reading.md#실행-바이너리와-소스-맞추기)를 따릅니다. 문서는 26.8 계열을 기준으로 하며 최신 문서의 기능을 자동으로 이 환경에 적용하지 않습니다.

## 실습 파일과 반복 규칙

- [`sql/00_setup.sql`](sql/00_setup.sql): 최초 seed 생성용.
- [`sql/01_exercises.sql`](sql/01_exercises.sql): 먼저 직접 해결할 문제.
- [`sql/02_solutions.sql`](sql/02_solutions.sql): 자신의 결과와 대조할 답안. DDL·backfill 구간은 내용을 확인하고 필요한 구간만 실행합니다.
- [`sql/03_internals.sql`](sql/03_internals.sql): 내부 상태를 관찰하는 진단 쿼리.

Compose는 SQL 디렉터리를 `/lab/sql`로 읽기 전용 마운트합니다. 진단 파일은 저장소 루트에서 다음처럼 실행할 수 있습니다.

```text
docker compose -f databases/clickhouse/compose.yaml exec -T clickhouse clickhouse-client --user lab --password lab_password --database lab --multiquery --queries-file /lab/sql/03_internals.sql
```

교재의 `CREATE TABLE`은 한 번만 실행하는 실험을 전제로 합니다. 같은 이름이 있으면 새 suffix로 실험을 분리하거나 자신이 만든 해당 테이블의 재사용 조건부터 검토합니다. `INSERT`와 backfill을 다시 실행하면 결과가 바뀝니다. 각 절은 **가설 → 예상 불변식 → 실행 → 실제 증거 → 반례 → 설계 결정** 순서로 기록합니다. 교재의 숫자는 입력 규모와 평가 기준이며, 실행했다고 주장하는 벤치마크 결과가 아닙니다.

## 반드시 끝까지 지킬 구분

- primary key는 유일성 제약이 아닙니다. 정렬 키, sparse index, 파티션의 역할을 분리합니다.
- 물리 merge가 끝나는 시각과 논리적으로 올바른 결과가 필요한 시각은 다릅니다.
- incremental MV는 삽입 블록에 반응합니다. 원본의 수정·삭제·중복 제거를 자동 재계산하지 않습니다.
- 근사 집계 오차, 이벤트 중복, 잘못된 JOIN으로 생긴 오차는 서로 다른 문제입니다.
- insert 응답, replica 반영, 사용자 읽기, 매체 내구성, 백업 복구는 각각 별도 보장입니다.

공식 문서의 보장과 실험 결과가 다르면 숨기지 말고 버전·설정·재현 조건부터 비교합니다. 각 강의 말미에 근거를 연결했습니다.

## 벤치마크 재현 LAB

[벤치마크 재현 LAB](labs/benchmark.md): 공식 SSB `lineorder_flat` 13쿼리를 ClickBench 규칙(3회, cold/hot)으로 실행하고 SF1·SF10, `max_threads`에 따른 시간과 읽은 행 수를 비교합니다. 공식 벤치마크 소개와 결과 읽는 법은 [DB 벤치마크 지도](../benchmarks/README.md)에 있습니다.

## 이어서 실습하기

기본 과정 뒤에 진행합니다. 실행 전 예상한 값과 관측값을 나란히 적고, 두 값이 다르면 어느 단계에서 갈렸는지 설명하세요.

- [08. 접수 서버는 균등한데 왜 한 샤드만 바쁠까?](lessons/08-cluster-operations.md)

[실습 준비와 실행](../shared/db-practice/README.md) · [비교 과제](../shared/db-practice/workbook.md) · [실측 기록](../shared/db-practice/validation.md)
