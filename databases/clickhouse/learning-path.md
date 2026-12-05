# ClickHouse — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

ClickHouse는 많은 행의 일부 열을 읽고 집계하는 분석용 데이터베이스입니다. MergeTree의 part와 정렬 키가 읽을 범위를 줄이고 실행 pipeline이 블록을 처리합니다. INSERT 응답, background merge, 최종 집계가 서로 다른 시점의 일임을 실습으로 구분합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](../shared/environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. 전용 Compose에서 SQL 정답과 query log를 확보합니다. part 수와 읽은 rows/bytes도 함께 기록합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | 타입·SQL 의미: NULL·중복·시간대가 집계 정답을 바꾼다 | [설명 1](lessons/01-foundations-and-types.md) |강의의 작은 데이터로 count·sum·타입 변환 결과 비교 — [실습으로 이동](lessons/01-foundations-and-types.md) | 입력 행에 대한 독립 집계 정답 | 수동 절차 |
| 02 | MergeTree·pruning: 정렬 키는 읽기 범위를 줄이는 기준이다 | [설명 2](lessons/02-storage-and-pruning.md) |서로 다른 정렬 키와 조건으로 같은 결과를 조회 — [실습으로 이동](lessons/02-storage-and-pruning.md) | EXPLAIN, parts, read_rows/read_bytes | 수동 절차 |
| 03 | query pipeline: 계획과 실행 병렬성을 구분한다 | [설명 3](lessons/03-query-engine.md) |EXPLAIN 구역 뒤 같은 query의 threads·메모리 관측 — [실습으로 이동](lessons/03-query-engine.md) | plan/pipeline과 query log의 같은 query_id | 수동 절차 |
| 04 | JOIN·집계: 관계의 multiplicity와 집계 상태를 검산한다 | [설명 4](lessons/04-joins-and-aggregation.md) |중복 key JOIN과 부분 집계 병합을 실행 — [실습으로 이동](lessons/04-joins-and-aggregation.md) | 행 수 증가 이유, 병합 결과와 exact 정답 | 수동 절차 |
| 05 | 쓰기·Replacing: merge가 업무 중복 제거를 항상 대신하지 않는다 | [설명 5](lessons/05-ingestion-and-correctness.md) |작은 INSERT와 version 충돌·FINAL 실험 — [실습으로 이동](lessons/05-ingestion-and-correctness.md) | part 변화와 최신값 선택의 조건 | 수동 절차 |
| 06 | MV·TTL·backfill: 삽입 블록 단위 처리와 과거 데이터 처리는 다르다 | [설명 6](lessons/06-materialization-and-lifecycle.md) |materialized view 생성 시점 전후 데이터를 비교하고 backfill 설계 — [실습으로 이동](lessons/06-materialization-and-lifecycle.md) | 원본과 집계의 중복·누락 대조 | 수동 절차 + 직접 구현 |
| 07 | 분산·복구: shard와 replica는 다른 책임이다 | [설명 7](lessons/07-distributed-and-recovery.md) |강의의 별도 topology와 복원 원장에 따라 확장 — [실습으로 이동](lessons/07-distributed-and-recovery.md) | 장애 시 읽기/쓰기 결과, 독립 복구본 정답 | 별도 환경 |

## 4. 어디까지 제공되는가

기본 Compose는 단일 노드입니다. Keeper·ReplicatedMergeTree·Distributed 토폴로지와 독립 백업 저장소는 별도 구성입니다. 단일 노드의 merge 실험으로 HA를 이수하지 않습니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](../shared/compose-validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
