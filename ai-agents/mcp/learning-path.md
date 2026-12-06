# MCP — 순서대로 읽고 실습하기

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

MCP는 호스트가 외부 도구·리소스·프롬프트와 통신하는 계약입니다. 호스트·클라이언트·서버의 역할, 전송, 도구 스키마와 업무 권한을 나누어 배웁니다. LAB은 모델 없이 합성 재고 서버 하나(`labs/course_server.py`)를 stdio와 127.0.0.1 HTTP로 직접 불러 보며, 모든 예상 출력은 실측값입니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](environment.md)을 확인합니다. 필요한 것은 bash, Python 3.10 이상, curl, jq입니다(Ubuntu·Amazon Linux 공용).
2. [00 한눈에 보기](lessons/00-overview-first-call.md)의 LAB 0-1~0-4로 SDK venv를 만들고 첫 호출을 합니다.
3. 아래 표를 위에서 아래로 진행합니다. 각 강의의 `## 5. LAB` 블록을 터미널 하나에서 차례로 붙여 넣으면 됩니다(앞 블록의 변수가 뒤 블록에 이어짐).

## 3. 강의 → LAB → 완료 증거

| 순서 | 강의 | LAB에서 직접 확인하는 것 | 완료 증거 |
| --- | --- | --- | --- |
| 00 | [한눈에 보기](lessons/00-overview-first-call.md) | SDK 클라이언트와 원시 바이트로 같은 도구 호출 | `structuredContent`와 `_meta` 봉투를 설명 |
| 01 | [아키텍처·JSON-RPC·규격 버전](lessons/01-architecture-revisions.md) | 봉투 누락 `-32602`, 버전 불일치 `-32022`, 같은 `id` 재사용 | 오류 코드별 원인, `id` ≠ 업무 키 |
| 02 | [도구·리소스·프롬프트 계약과 캐시](lessons/02-contracts-context-cache.md) | `"2"`·`true`가 정수로 통과, 업무 규칙 오류, 캐시 횟수, `public` 오설정 | 스키마·업무 규칙·권한 층 구분 |
| 03 | [전송](lessons/03-transports-routing.md) | 분할·잘못된 줄, stdout 오염, EOF, HTTP 400·406·403, SSE 끊기 취소 | 거부 층별 상태 코드 표 |
| 04 | [인가·신뢰 경계](lessons/04-authorization-trust.md) | 401·403, 대상 불일치, 쓰기 범위, 테넌트 격리, 상태 주체 묶기 | 질문별 검사 위치 표 |
| 05 | [추가 입력·취소·재시도](lessons/05-mrtr-recovery-extensions.md) | MRTR 수락·거절, 위조·재사용 상태, 취소, 타임아웃, 멱등 키 재시도 | 와이어 시도와 업무 작업의 이중 장부 |
| 06 | [SDK 내부·관측·운영](lessons/06-sdk-observability-operations.md) | SDK 소스 위치, 오류 층, 왕복 시간, 남은 프로세스, 회귀 검사 | 실패 층별 지표 설계 |
| 07 | [상호 운용·이전·미니 연구](lessons/07-interop-migration-research.md) | SDK auto/legacy, stdio·HTTP 두 세대, 세대 섞기 거부 | 호환성 기록표, 2주 연구 계획 |

## 4. 어디까지 제공되는가

LAB 범위는 합성 서버 하나, 공식 Python SDK 2.3.0, 규격 2026-07-28(비교용 2025-11-25)입니다. 실제 인가 서버·JWT 서명 검증·TLS·프록시·다른 언어 SDK·실제 AI 앱·Tasks/Apps 확장은 강의 설명과 [캡스톤](../../capstones/mcp-tool-boundary-recovery.md)에서 별도 환경으로 다룹니다. LAB 통과는 공식 규격 준수 검사 통과를 뜻하지 않습니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [실행 검증 기록](labs/validation.md)

이 안내의 문서 연결 점검은 제품/GPU/cloud를 새로 실행했다는 뜻이 아닙니다. 실제 수행한 단계와 결과만 자신의 학습 기록에 표시합니다.
