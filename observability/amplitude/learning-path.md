# Amplitude — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

Amplitude는 앱의 행동 이벤트를 사용자·세션과 연결해 funnel과 retention 같은 지표로 분석합니다. 버튼 클릭, SDK 호출, 전송, 서버 수집, 차트 계산은 각각 확인해야 합니다. 합성 사용자의 구매 흐름을 정답으로 삼아 숫자가 달라진 위치를 찾습니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. 웹 SDK 앱에서 Product Viewed→Checkout Started→Purchase Completed를 보내고 1→1→1 funnel을 검산합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | 이벤트 계약: 한 행동의 이름·속성·분모를 고정한다 | [설명 1](lessons/01-event-contracts.md) |웹 앱의 정상 구매 경로를 새 run으로 수행 — [실습으로 이동](labs/README.md) | 행동 원장과 세 이벤트의 ID/속성 | 제공 코드 + 별도 환경 |
| 02 | SDK 전달: queue·flush·앱 수명은 별도다 | [설명 2](lessons/02-sdk-delivery.md) |웹 offline/reconnect와 모바일 가이드의 lifecycle 비교 — [실습으로 이동](labs/mobile-lab.md) | SDK/Network/서버 가시성 대조 | 제공 코드 + 수동 절차 |
| 03 | identity·session: 로그인 상태와 서버의 과거 귀속을 구분한다 | [설명 3](lessons/03-identity-sessions.md) |A 로그인→user ID 비우기→reset을 별도 run에서 비교 — [실습으로 이동](labs/README.md) | user/device/session과 unique 수 | 제공 코드 + 수동 절차 |
| 04 | funnel·retention: 차트 정의가 정답을 결정한다 | [설명 4](lessons/04-analysis-semantics.md) |기본 1→1→1 뒤 HTTP 보조 fixture의 4→3→2 검산 — [실습으로 이동](labs/http-lab.md) | timezone·기간·순서·전환 창과 분모 | 제공 코드 + 수동 절차 |
| 05 | 품질·거버넌스: 수집 누락과 행동 감소를 분리한다 | [설명 5](lessons/05-quality-governance.md) |opt-out·중복 계측·잘못된 chart filter 사건 비교 — [실습으로 이동](labs/README.md) | 원인별 증거와 새 정상 이벤트 회복 | 제공 코드 + 수동 절차 |
| 06 | backfill·운영: 재전송은 과거 분석도 바꿀 수 있다 | [설명 6](lessons/06-backfill-operations.md) |별도 sender의 재개 원장과 429/backoff 설계 — [실습으로 이동](lessons/06-backfill-operations.md) | event ID별 accepted/unknown/visible 대조 | 직접 구현 + 별도 환경 |
| 07 | 연구: 분석 수치의 한 가지 불일치를 재현한다 | [설명 7](lessons/07-research-capstone.md) |SDK 경로·정의·서버 관측을 묶어 미니 연구 — [실습으로 이동](lessons/07-research-capstone.md) | 독립 숫자 정답과 반례 | 직접 구현 |

## 4. 어디까지 제공되는가

웹 SDK 앱과 HTTP 보조 fixture를 제공합니다. 실제 Amplitude 테스트 프로젝트와 키/region은 별도로 준비합니다. 모바일은 수동 절차이며 앱 프로젝트 전체와 SaaS 내부 운영 스택은 제공하지 않습니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](labs/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
