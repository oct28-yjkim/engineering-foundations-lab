# MCP — 순서대로 읽고 실습하기

[전체 학습 지도](../../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

MCP는 host가 외부 도구·자료·프롬프트와 통신하는 계약입니다. host/client/server의 역할, 전송 계층, tool schema와 업무 권한을 나누어 배웁니다. 기본 실습은 모델 없이 실제 SDK client와 child server가 stdio로 통신합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](environment.md)을 읽고 사용할 OS·도구·자원·버전을 확인합니다. 명령을 실행할 셸과 작업 디렉터리는 해당 문서를 따릅니다.
2. 아래 표의 **첫 설명 문서**를 먼저 읽습니다. 입력이 어디로 들어가 어떤 결과로 나오는지 말로 설명한 뒤 실행합니다.
3. [첫 실습](labs/README.md)에서 정상 입력의 기대값을 적고 명령을 한 구역씩 수행합니다. SDK check→run-local로 tools/resources/prompts와 오류 뒤 정상 호출 등 10개 검사를 확인합니다.
4. 아래 표를 위에서 아래로 진행합니다. 한 강의 안에 모듈이 둘 이상이면 모듈 번호 순서입니다. 이미 끝낸 기본 실습은 결과를 다시 읽고 연결하며 불필요하게 환경을 새로 만들지 않습니다.

## 3. 기능 → 설명 → 실습 → 완료 기준

제공 코드는 저장소 파일을 실행하는 단계, 수동 절차는 문서의 명령/화면을 따라가는 단계입니다. 직접 구현은 강의 명세로 앱·실험을 작성하는 과제이고, 별도 환경은 장비·계정·추가 토폴로지가 필요합니다. 기능의 제품 지원 여부와 이 코스의 제공 수준은 다릅니다.

| 순서 | 기능과 동작 설명 | 읽을 문서 | 이어서 할 실습 | 완료 증거 | 제공 수준 |
| --- | --- | --- | --- | --- | --- |
| 01 | 구조·revision: 명세 세대와 SDK 동작을 고정한다 | [설명 1](lessons/01-architecture-revisions.md) |실제 SDK fixture의 protocol/transport 출력 대조 — [실습으로 이동](labs/README.md) | 버전·revision과 역할별 요청 흐름 | 제공 코드 |
| 02 | tools·resources·prompts: schema와 업무 정답은 별도다 | [설명 2](lessons/02-contracts-context-cache.md) |재고 7/0·resource·prompt·입력 오류를 검산 — [실습으로 이동](labs/README.md) | structured result·RPC/tool error 구분 | 제공 코드 |
| 03 | transport: stdio의 child 수명과 HTTP 경계가 다르다 | [설명 3](lessons/03-transports-routing.md) |기본 stdio 실행 후 HTTP/SSE 서버를 별도 구성 — [실습으로 이동](labs/README.md) | 정상 종료, deadline과 HTTP 헤더/라우팅 | 제공 코드 + 직접 구현 |
| 04 | 인가·신뢰: 데이터가 권한을 결정하지 않도록 한다 | [설명 4](lessons/04-authorization-trust.md) |별도 principal/OAuth·악성 자료 fixture 구성 — [실습으로 이동](lessons/04-authorization-trust.md) | 허용/거부와 권한 누출 음성 결과 | 직접 구현 + 별도 환경 |
| 05 | 재시도·취소·확장: 응답 유실과 업무 중복을 분리한다 | [설명 5](lessons/05-mrtr-recovery-extensions.md) |MRTR·deadline·idempotency 원장 구현 — [실습으로 이동](lessons/05-mrtr-recovery-extensions.md) | 재시도 ID와 업무 효과, 취소 후 상태 | 직접 구현 |
| 06 | SDK·관측: 오류 층과 자원 상한을 관찰한다 | [설명 6](lessons/06-sdk-observability-operations.md) |운영 문서로 요청 계측·child 실패·회복 실험 — [실습으로 이동](lessons/06-sdk-observability-operations.md) | 지연·오류 분류·같은 재고 정답 회복 | 수동 절차 + 직접 구현 |
| 07 | 상호운용·연구: 명세와 구현 차이를 감추지 않는다 | [설명 7](lessons/07-interop-migration-research.md) |compatibility 표를 바탕으로 cross-SDK 비교 — [실습으로 이동](lessons/07-interop-migration-research.md) | revision별 wire 증거와 미지원 기능 | 직접 구현 + 별도 환경 |

## 4. 어디까지 제공되는가

기본은 고정 SDK/revision의 stdio fixture입니다. HTTP/OAuth·host 연결·실제 LLM·Tasks/Apps 확장은 별도이며 smoke는 공식 conformance 전체 통과를 의미하지 않습니다.

직접 구현·별도 환경 행도 학습 순서에 포함됩니다. 준비하지 않았다면 해당 행을 **설명 학습/설계 완료·실행 미완료**로 기록하고, 기본 실습 완료와 전체 심화 이수를 구분합니다. 제품의 세부 지원 조건은 해당 강의의 고정 버전·공식 출처에서 확인합니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [기존 실행 검증 범위](labs/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
