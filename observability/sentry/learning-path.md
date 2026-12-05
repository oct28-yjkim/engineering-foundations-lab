# Sentry — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

Sentry는 앱의 오류와 실행 맥락을 SDK로 수집해 조사할 수 있게 하는 관측 도구입니다. 앱에서 capture한 이벤트가 SDK의 hook·transport를 거쳐 서버의 처리·grouping·검색으로 이어집니다. 먼저 SDK가 실제로 만든 이벤트를 확인한 뒤 테스트 프로젝트의 수집 결과와 연결합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](labs/sdk-walkthrough.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/sdk-walkthrough.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. 메모리 transport의 2개 이벤트와 개인정보 표식 제거를 확인합니다. 서버 수집은 이후 별도 프로젝트에서 확인합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | telemetry 계약: 오류 건수와 issue 수는 다르다 | [설명 1](lessons/01-telemetry-contracts.md) |SDK 예제 전에 어떤 입력이 몇 개의 이벤트가 될지 적기 — [실습으로 이동](labs/sdk-walkthrough.md) | 원본 행동 2건과 SDK 이벤트 2건 대응 | 제공 코드 + 수동 절차 |
| 02 | SDK·ingestion: capture와 flush는 서버 검색 완료가 아니다 | [설명 2](lessons/02-sdk-ingestion.md) |SDK walkthrough 실행 후 local-lab의 프로젝트 대조 절차 — [실습으로 이동](labs/sdk-walkthrough.md) | hook/transport 결과, 실제 사용 시 event ID 조회 | 제공 코드 + 별도 환경 |
| 03 | grouping·release: 같은 원인이 어떤 issue로 묶이는지 확인한다 | [설명 3](lessons/03-grouping-releases.md) |학습 프로젝트에서 release/fingerprint 대조군 생성 — [실습으로 이동](lessons/03-grouping-releases.md) | 이벤트 ID→issue→release 연결 | 직접 구현 + 별도 환경 |
| 04 | trace·sampling: 분모와 선택 확률을 잃으면 비율이 바뀐다 | [설명 4](lessons/04-tracing-sampling.md) |sampling oracle 실행 후 별도 앱의 parent/child trace 관측 — [실습으로 이동](labs/local-lab.md) | 원본/표본 비율과 실제 trace 연결 | 제공 코드 + 직접 구현 |
| 05 | 처리 pipeline: SDK 전송과 저장소 가시성은 별도 단계다 | [설명 5](lessons/05-data-pipeline.md) |self-hosted 확장 환경에서 backlog와 처리 단계 조사 — [실습으로 이동](lessons/05-data-pipeline.md) | 각 구간의 지연·누락 위치 | 별도 환경 |
| 06 | 운영·privacy: 이벤트 종류마다 제거 경로를 확인한다 | [설명 6](lessons/06-operations-privacy.md) |synthetic 표식을 넣고 outgoing payload 검사, 수집 문제 진단 — [실습으로 이동](labs/sdk-walkthrough.md) | 금지 표식 부재와 같은 정상 입력의 회복 | 제공 코드 + 직접 구현 |
| 07 | 연구: 하나의 원인과 수집 경계를 끝까지 추적한다 | [설명 7](lessons/07-research-capstone.md) |SDK/서버 한 경로를 선택하고 재현·반례 보고서 — [실습으로 이동](lessons/07-research-capstone.md) | 실제 실행 범위와 미검증 서버 구간 | 직접 구현 + 별도 환경 |

## 4. 어디까지 제공되는가

메모리 SDK 예제와 sampling oracle는 로컬 실행입니다. Sentry 프로젝트·DSN·self-hosted 스택·tracing 앱은 자동 생성하지 않습니다. grouping·symbolication·서버 복구는 실제 프로젝트 단계의 별도 관문입니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
