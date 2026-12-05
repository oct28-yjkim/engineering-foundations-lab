# Apache Kafka — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

Kafka는 이벤트를 partition log에 저장하고 consumer가 offset을 기준으로 읽게 하는 시스템입니다. producer ACK, log의 복제, consumer의 처리 완료와 offset commit은 서로 다른 경계입니다. 먼저 작은 이벤트 집합의 전달을 확인한 뒤 중복·재처리·transaction을 배웁니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](labs/local-lab.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/local-lab.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. inspect → smoke → observe 순서로 실행해 partition별 offset과 정확한 이벤트 ID를 기록합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | log·partition: 순서는 partition 안에서 정의된다 | [설명 1](lessons/01-log-storage.md) |제공 smoke 후 1강의 key/partition·retention 관측 — [실습으로 이동](labs/local-lab.md) | topic 설정, partition별 ID/offset | 제공 코드 + 수동 절차 |
| 02 | producer·복제: ACK 조건과 업무 완료를 구분한다 | [설명 2](lessons/02-producer-replication.md) |local producer 설정 비교; callback 원장·다중 broker는 확장 — [실습으로 이동](lessons/02-producer-replication.md) | 시도/응답 원장, ISR·리더 변경 조건 | 수동 절차 + 직접 구현/별도 환경 |
| 03 | consumer group: poll·처리·commit 사이에 장애 창이 있다 | [설명 3](lessons/03-consumer-groups.md) |group 관측 뒤 crash 위치별 consumer 작성 — [실습으로 이동](lessons/03-consumer-groups.md) | 처리 ID, commit offset, 재전달 구간 | 수동 절차 + 직접 구현 |
| 04 | 멱등성·transaction: Kafka 안의 원자성과 외부 부작용을 분리한다 | [설명 4](lessons/04-transactions.md) |4강의 commit/abort와 read_committed producer/consumer 구현 — [실습으로 이동](lessons/04-transactions.md) | committed/aborted ID와 외부 효과 원장 | 직접 구현 |
| 05 | KRaft·운영: metadata 합의와 데이터 복제는 다른 경로다 | [설명 5](lessons/05-kraft-operations.md) |단일 노드 상태 관측 후 별도 quorum/보안/복구 실험 — [실습으로 이동](lessons/05-kraft-operations.md) | controller·ISR·지연과 회복 후 정답 | 수동 절차 + 별도 환경 |
| 06 | Streams·Connect: 상태와 checkpoint의 소유자를 추적한다 | [설명 6](lessons/06-streams-connect.md) |window oracle → Streams 앱 → CDC connector 순서로 확장 — [실습으로 이동](lessons/06-streams-connect.md) | event time, state 복원, sink 중복/누락 | 직접 구현 + 별도 환경 |
| 07 | 소스·통합: 한 보장을 코드와 반례로 입증한다 | [설명 7](lessons/07-research-capstone.md) |고정 소스의 한 경로를 추적하고 PG→Kafka→CH 설계 검증 — [실습으로 이동](lessons/07-research-capstone.md) | 최소 재현·회귀·통합 경계 보고서 | 직접 구현 + 별도 환경 |

## 4. 어디까지 제공되는가

제공 Compose와 shell smoke는 단일 KRaft 환경입니다. transaction client, Streams 앱, Connect/CDC 및 다중 broker 장애 구성은 강의 명세에 따라 추가합니다. smoke PASS를 exactly-once 증거로 사용하지 않습니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
