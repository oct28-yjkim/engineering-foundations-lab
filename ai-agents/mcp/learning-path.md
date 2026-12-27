# MCP — 순서대로 읽고 실습하기

<!-- reading:start -->

<a id="read"></a>

## 챗봇은 어떤 도구를 호출할 수 있는지 어떻게 알까?

**How does an assistant discover a tool?**

**해설 / Reading**　입문 / Intro

재고를 조회하는 도구는 상품 번호를 받는데 앱이 책 제목을 보냈습니다. 도구 이름을 찾았어도 입력을 만드는 일은 남습니다.

An inventory tool expects a product ID. The app sends a title. Discovering a name alone does not tell the app how to call it.

도구 목록의 입력 명세에서 필수 항목과 자료형을 확인합니다. 목록을 오래 저장했다면 호출 시점의 명세와 다를 수 있습니다.

Read the required fields and types in the input schema. A cached list may no longer describe the live tool.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

도구 목록과 입력 계약이 달라진 뒤 잘못된 호출을 찾아낸다.

Find the first invalid call after a schema change.

[과제 자료 / Exercise material](lessons/02-contracts-context-cache.md) · [원리 더 읽기 / Further reading](lessons/00-overview-first-call.md) · [관련 글 / Related · MCP Gateway & Registry](../mcp-gateway-registry/README.md#read)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [코스 개요](README.md)

## 1. 무엇을 배우는가

목표에 맞는 경로를 고르세요. 00~07강은 로컬에서 실습합니다.

- **처음 호출할 때** · [00강](lessons/00-overview-first-call.md)에서 목록과 수량을 확인한 뒤 01~02강에서 요청 형식을 읽습니다.
- **팀 서버를 연결할 때** · [03강 전송](lessons/03-transports-routing.md)과 [04강 권한](lessons/04-authorization-trust.md)을 읽고 [백엔드 온보딩 초안](../mcp-gateway-registry/backend-onboarding.md)에서 스테이징 검증으로 이어 갑니다.
- **서버가 여러 곳일 때** · [가상 서버 실습](../mcp-gateway-registry/lessons/00-virtual-tools.md)에서 별칭이 어느 창고를 가리키는지 확인합니다.
- **오류가 발생할 때** · 05~07강에서 재시도, 실행 기록, 규격 호환성을 확인합니다.

## 2. 첫 실행까지

1. [환경과 선수 조건](environment.md)을 확인합니다. 필요한 것은 bash, Python 3.10 이상, curl, jq입니다(Ubuntu·Amazon Linux 공용).
2. [00 한눈에 보기](lessons/00-overview-first-call.md)의 LAB 0-1~0-4로 SDK venv를 만들고 첫 호출을 합니다.
3. 한 강의의 5절 명령을 같은 터미널에서 순서대로 실행하세요. 앞에서 설정한 변수와 함수를 다음 명령에서도 사용합니다.

<a id="mcp-practice"></a>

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

실습 범위는 합성 서버 하나, 공식 Python SDK 2.3.0, 규격 2026-07-28(비교용 2025-11-25)입니다. 실제 인가 서버·JWT 서명 검증·TLS·프록시·다른 언어 SDK·실제 AI 앱·Tasks/Apps 확장은 강의 설명과 [캡스톤](../../capstones/mcp-tool-boundary-recovery.md)에서 별도 환경으로 다룹니다. LAB 통과는 공식 규격 준수 검사 통과를 뜻하지 않습니다.

## 5. 마치고 다음으로

각 단계마다 `입력/설정 → 예상 → 실제 결과 → 이유 → 제약 → 다음 확인`을 짧게 남깁니다. 실행 성공 메시지만 붙이지 말고 표의 완료 증거를 직접 확인합니다. 제품 코스의 운영 단계에서는 정상 기준선을 확보한 다음 서로 다른 문제 두 개를 진단하고 같은 입력으로 회복을 검산합니다.

[전체 모듈·시간 계획](curriculum.md) · [운영·진단](operations.md) · [평가·완료 기준](assessment.md) · [실행 검증 기록](labs/validation.md)

스테이징에서 서버를 등록했다면 [신청·검증 양식](../mcp-gateway-registry/onboarding-checklist.md)에 로컬 실습 결과와 구분해 기록하세요.
