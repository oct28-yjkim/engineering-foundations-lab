# NATS — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

NATS Core는 subject로 메시지를 라우팅하고 JetStream은 저장·consumer 상태·재전달을 추가합니다. 보낸 횟수, 저장된 메시지 수, 전달 횟수와 업무 완료 수가 일치하지 않을 수 있습니다. Core의 전달 패턴부터 JetStream의 ACK와 복구까지 같은 메시지 원장으로 연결합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/native.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. 고정 SDK/서버를 준비하고 native fixture의 subject·dedup·재전달 정답을 확인합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | Core·subject: 이름이 라우팅과 권한의 입력이다 | [설명 1](lessons/01-architecture-subjects.md) |native fixture와 subject wildcard 예측을 비교 — [실습으로 이동](labs/native.md) | 구독자별 수신 ID와 기대 집합 | 제공 코드 + 수동 절차 |
| 02 | client·전달: request/reply·queue group의 의미를 구별한다 | [설명 2](lessons/02-delivery-clients.md) |강의의 패턴별 client와 reconnect/slow consumer 실험 구성 — [실습으로 이동](lessons/02-delivery-clients.md) | 송신·수신·timeout 원장 | 직접 구현 |
| 03 | stream·publish: 보존과 dedup에는 설정 범위가 있다 | [설명 3](lessons/03-streams-publishing.md) |native dedup 확인 뒤 retention·중복 window 반례 수행 — [실습으로 이동](labs/native.md) | publish ACK, stream 저장 ID/건수 | 제공 코드 + 직접 구현 |
| 04 | consumer·ACK: 재전달을 업무 중복과 구분한다 | [설명 4](lessons/04-consumers-ack.md) |native 재전달 뒤 처리/ACK 사이 장애 시점 추가 — [실습으로 이동](labs/native.md) | delivery attempt와 업무 효과/ACK 비교 | 제공 코드 + 직접 구현 |
| 05 | Raft·복원: 어떤 그룹의 과반수가 필요한지 센다 | [설명 5](lessons/05-raft-recovery.md) |별도 3노드와 독립 restore 대상 준비 — [실습으로 이동](lessons/05-raft-recovery.md) | 그룹별 leader/quorum, 복구 ID | 별도 환경 |
| 06 | 보안·운영: 연결 인증과 subject 권한을 각각 검사한다 | [설명 6](lessons/06-security-operations.md) |별도 user/account와 제한된 부하에서 허용/거부·backlog 비교 — [실습으로 이동](lessons/06-security-operations.md) | 권한 음성 테스트, 회복 후 정상 처리 | 직접 구현 + 별도 환경 |
| 07 | 소스·연구: 편의 API 뒤의 전달 계약을 추적한다 | [설명 7](lessons/07-source-research.md) |하나의 현상을 고정 소스와 대조하고 2주 연구 — [실습으로 이동](lessons/07-source-research.md) | 재현·반례·아직 보장하지 않는 조건 | 직접 구현 |

## 4. 어디까지 제공되는가

native 단일 서버 fixture가 제공됩니다. 다중 노드 Raft, 운영 TLS/account, 외부 업무 DB와 영구 멱등성은 추가 구축입니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](labs/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
