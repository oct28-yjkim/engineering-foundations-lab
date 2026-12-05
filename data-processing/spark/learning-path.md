# Apache Spark — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

Spark는 데이터 변환을 즉시 모두 실행하지 않고 계획을 만든 뒤 action에서 job·stage·task로 실행합니다. shuffle은 데이터가 task 사이를 이동하는 경계이고 checkpoint는 스트리밍 진행 상태를 보존합니다. 작은 정답부터 확인하고 실행 계획과 자원 비용을 연결합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](labs/README.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. LOCAL-SPARK runner의 6행 집계와 file streaming 정상 재시작 정답을 확보합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | 실행 모델: lazy plan과 실행 attempt를 구분한다 | [설명 1](lessons/01-execution-model.md) |실제 runner의 배치·streaming을 실행하고 job/stage 흐름 설명 — [실습으로 이동](labs/README.md) | 6행 oracle와 query/run ID | 제공 코드 + 수동 절차 |
| 02 | Catalyst·실행: logical/physical plan과 언어 경계가 다르다 | [설명 2](lessons/02-sql-catalyst.md) |explain 출력과 NULL-safe join 비교 — [실습으로 이동](labs/README.md) | 같은 정답, 달라진 plan과 변환 위치 | 제공 코드 + 직접 구현 |
| 03 | shuffle·AQE: 결과 cardinality와 데이터 이동을 먼저 계산한다 | [설명 3](lessons/03-shuffle-joins.md) |join/repartition/skew 대조 데이터 구현 — [실습으로 이동](lessons/03-shuffle-joins.md) | 정답 동등성, stage별 분포·shuffle bytes | 직접 구현 |
| 04 | memory·I/O: heap·spill·파일 배치를 나누어 측정한다 | [설명 4](lessons/04-memory-io.md) |강의의 spill·파일 크기 실험을 제한된 데이터로 수행 — [실습으로 이동](lessons/04-memory-io.md) | 메모리/GC/I/O와 동일 결과 | 직접 구현 |
| 05 | streaming: checkpoint 재시작과 업무 exactly-once는 다르다 | [설명 5](lessons/05-structured-streaming.md) |제공 file-source 재시작 후 watermark·외부 sink 확장 — [실습으로 이동](labs/README.md) | query ID 유지·새 run ID·sink 행 정답 | 제공 코드 + 직접 구현 |
| 06 | 운영·복구: driver와 executor의 관측을 연결한다 | [설명 6](lessons/06-operations.md) |별도 실험 앱에서 UI/event log·장애·복구 수집 — [실습으로 이동](lessons/06-operations.md) | task retry와 업무 효과, 비용 단위 | 직접 구현 + 별도 환경 |
| 07 | 소스·연구: 한 성능 현상에 대조군을 둔다 | [설명 7](lessons/07-research-capstone.md) |고정 소스 추적과 한 변인 개선 실험 — [실습으로 이동](lessons/07-research-capstone.md) | 정확성 유지·반복 측정·회귀 | 직접 구현 |

## 4. 어디까지 제공되는가

기본 runner는 local[2]와 file source/parquet sink이며 UI를 끕니다. UI/event log 관측은 강의의 별도 앱 설정이 필요합니다. 분산 cluster·Kafka·Delta·강제 종료 복구는 기본 PASS 밖입니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](labs/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.

[다음 코스: Databricks](../../platforms/databricks/learning-path.md)
