# MCP 용어 사전

[전체 지도](../../STUDY_GUIDE.md) › [AI 에이전트](../README.md) › [MCP](README.md) › 용어 사전

강의에 처음 나오는 용어를 모았습니다. 표기는 [용어 표준](../../foundations/terminology.md)을 따르고, 메서드·필드·헤더 이름은 원문 그대로 씁니다. 기준은 규격 2026-07-28, 공식 Python SDK 2.3.0입니다.

## 구조와 메시지

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 호스트 | host | 사용자·모델이 대화하는 AI 앱. 서버 연결과 승인을 관리 | [00](lessons/00-overview-first-call.md) |
| 클라이언트 | client | 호스트 안에서 서버 하나와 메시지를 주고받는 부분(서버와 1:1) | [00](lessons/00-overview-first-call.md) |
| 서버 | server | 도구·리소스·프롬프트를 제공하고 권한을 검사하는 프로그램 | [00](lessons/00-overview-first-call.md) |
| 규격 버전 | revision | `2026-07-28` 같은 날짜 이름. SDK 버전과 별개 | [00](lessons/00-overview-first-call.md) |
| JSON-RPC | JSON-RPC 2.0 | `id`·`method`·`params`로 요청하고 `result`나 `error`로 답하는 형식 | [00](lessons/00-overview-first-call.md) |
| 신뢰 경계 | trust boundary | 요청·데이터가 다른 책임 주체로 넘어가는 지점 | [01](lessons/01-architecture-revisions.md) |
| 요청 | request | `id`가 있어 응답이 하나 돌아오는 메시지 | [01](lessons/01-architecture-revisions.md) |
| 응답 | response | 같은 `id`에 `result` 또는 `error` 중 하나 | [01](lessons/01-architecture-revisions.md) |
| 알림 | notification | `id`가 없고 응답이 없는 메시지 | [01](lessons/01-architecture-revisions.md) |
| `_meta` 봉투 | request envelope | 요청마다 넣는 `protocolVersion`·`clientCapabilities`(필수)·`clientInfo`(권장) | [01](lessons/01-architecture-revisions.md) |
| 기능 선언 | capabilities | 처리할 수 있는 기능 목록. 데이터 공유 동의가 아님 | [01](lessons/01-architecture-revisions.md) |
| `resultType` | result type | `complete` 또는 `input_required`. 없으면 `complete` | [01](lessons/01-architecture-revisions.md) |
| 핸드셰이크 세대 | handshake era | 2025-11-25까지의 `initialize` 기반 방식 | [01](lessons/01-architecture-revisions.md) |

## 도구·리소스·프롬프트

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 도구 | tool | 이름과 인자로 부르는 함수. 부작용이 있을 수 있음 | [00](lessons/00-overview-first-call.md) |
| 리소스 | resource | URI로 읽는 데이터 | [00](lessons/00-overview-first-call.md) |
| 프롬프트 | prompt | 이름으로 받는 메시지 템플릿. 모델을 부르지 않음 | [00](lessons/00-overview-first-call.md) |
| 입력 스키마 | inputSchema | 도구 인자의 JSON Schema 2020-12 | [02](lessons/02-contracts-context-cache.md) |
| 출력 스키마 | outputSchema | `structuredContent`가 따라야 할 모양 | [02](lessons/02-contracts-context-cache.md) |
| 구조화 결과 | structuredContent | 기계가 읽는 결과 JSON 값 | [02](lessons/02-contracts-context-cache.md) |
| 도구 오류 표시 | isError | 실행·입력 오류를 결과 안에 담는 표시. JSON-RPC `error`와 다른 층 | [02](lessons/02-contracts-context-cache.md) |
| 힌트 | annotations | `readOnlyHint` 등 서버의 자기 설명. 권한 증명이 아님 | [02](lessons/02-contracts-context-cache.md) |
| 느슨한 변환 | lax coercion | pydantic이 `"2"`·`true`를 정수로 바꿔 받는 동작 | [02](lessons/02-contracts-context-cache.md) |
| 신선도 힌트 | ttlMs | 결과를 다시 써도 되는 시간(밀리초) | [02](lessons/02-contracts-context-cache.md) |
| 캐시 범위 | cacheScope | `public`(공유 가능) 또는 `private`(같은 권한 주체만) | [02](lessons/02-contracts-context-cache.md) |

## 전송

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 전송 | transport | 메시지를 나르는 방식 | [00](lessons/00-overview-first-call.md) |
| stdio | stdio | 서버를 자식 프로세스로 띄워 stdin/stdout으로 교환 | [03](lessons/03-transports-routing.md) |
| 프레이밍 | framing | 바이트 흐름에서 메시지 경계를 찾는 규칙. stdio는 줄바꿈 | [03](lessons/03-transports-routing.md) |
| stdout 오염 | stdout pollution | 서버가 stdout에 JSON-RPC가 아닌 글을 씀 | [03](lessons/03-transports-routing.md) |
| EOF | end of file | 클라이언트가 stdin을 닫음. stdio 서버의 종료 신호 | [03](lessons/03-transports-routing.md) |
| Streamable HTTP | Streamable HTTP | 단일 엔드포인트에 POST, 응답은 JSON 또는 SSE | [03](lessons/03-transports-routing.md) |
| SSE | Server-Sent Events | `text/event-stream` 응답. 진행 알림 뒤 최종 결과 | [03](lessons/03-transports-routing.md) |
| MCP 헤더 | MCP request headers | `MCP-Protocol-Version`·`Mcp-Method`·`Mcp-Name`. 본문과 일치해야 함 | [03](lessons/03-transports-routing.md) |
| Origin 검사 | Origin validation | 브라우저 요청의 출처 확인. DNS 리바인딩 방어, 인증 아님 | [03](lessons/03-transports-routing.md) |

## 인가와 신뢰

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 인증 | authentication | 토큰이 유효하고 누구 것인지 확인 | [04](lessons/04-authorization-trust.md) |
| 인가 | authorization | 그 주체가 이 대상에 이 작업을 해도 되는지 | [04](lessons/04-authorization-trust.md) |
| 리소스 서버 | resource server | 토큰을 검증만 하는 보호된 서버(MCP 서버) | [04](lessons/04-authorization-trust.md) |
| 인가 서버 | authorization server | 토큰을 발급하는 OAuth 서버 | [04](lessons/04-authorization-trust.md) |
| 보호 리소스 메타데이터 | Protected Resource Metadata (PRM) | 어느 인가 서버를 쓰는지 알려 주는 `/.well-known` 문서 | [04](lessons/04-authorization-trust.md) |
| 대상 | audience, resource indicator | 토큰이 어느 서버용인지(RFC 8707) | [04](lessons/04-authorization-trust.md) |
| 범위 | scope | 허락된 작업 묶음 | [04](lessons/04-authorization-trust.md) |
| 테넌트 | tenant | 데이터가 섞이면 안 되는 고객 단위 | [04](lessons/04-authorization-trust.md) |
| 혼동된 대리인 | confused deputy | 서버가 자기 권한으로 요청자에게 허락되지 않은 일을 대신 함 | [04](lessons/04-authorization-trust.md) |
| 토큰 패스스루 | token passthrough | 받은 토큰을 업무 API에 그대로 넘기는 금지된 설계 | [04](lessons/04-authorization-trust.md) |
| 프롬프트 인젝션 | prompt injection | 도구 결과·리소스에 섞인 실행 지시문 | [04](lessons/04-authorization-trust.md) |

## 추가 입력과 복구

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 추가 입력 요청(MRTR) | multi round-trip request | 질문을 결과로 돌려주고 클라이언트가 답을 넣어 재시도하는 방식 | [05](lessons/05-mrtr-recovery-extensions.md) |
| 입력 요청 | inputRequests | 키별 질문(`elicitation/create` 등) | [05](lessons/05-mrtr-recovery-extensions.md) |
| 입력 응답 | inputResponses | 키별 답(`action`·`content`) | [05](lessons/05-mrtr-recovery-extensions.md) |
| 요청 상태 | requestState | 서버가 봉인한 불투명 문자열. 클라이언트는 그대로 돌려줌 | [05](lessons/05-mrtr-recovery-extensions.md) |
| elicitation | elicitation | 사용자에게 묻는 양식. form 모드와 URL 모드 | [05](lessons/05-mrtr-recovery-extensions.md) |
| 취소 | cancellation | 처리 중 요청을 멈추라는 신호. 부작용을 되돌리지 않음 | [05](lessons/05-mrtr-recovery-extensions.md) |
| 멱등 키 | idempotency key | 같은 업무를 다시 보내도 한 번만 실행되게 하는 업무 키 | [05](lessons/05-mrtr-recovery-extensions.md) |
| 결과 불명 | unknown outcome | 요청은 갔지만 응답을 못 받아 실행 여부를 모르는 상태 | [05](lessons/05-mrtr-recovery-extensions.md) |

## SDK와 운영

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 디스패처 | dispatcher | 메시지를 분류하고 응답을 요청과 짝짓는 부분 | [06](lessons/06-sdk-observability-operations.md) |
| 대기표 | pending map | 보낸 요청 id → 응답 대기 대상 | [06](lessons/06-sdk-observability-operations.md) |
| 미들웨어 | middleware | 핸들러 앞뒤의 공통 처리(상태 봉인·인증) | [06](lessons/06-sdk-observability-operations.md) |
| 인자 모델 | argument model | 함수 시그니처로 만든 pydantic 모델 | [06](lessons/06-sdk-observability-operations.md) |
| 규격 준수 검사 | conformance | 규격 요구를 시험 묶음으로 확인. 스모크 테스트와 다름 | [06](lessons/06-sdk-observability-operations.md) |
| 관측 | observability | 지연·오류·자원을 구간별로 보는 것 | [06](lessons/06-sdk-observability-operations.md) |
| 카디널리티 | cardinality | 메트릭 라벨 값의 가짓수 | [06](lessons/06-sdk-observability-operations.md) |
| 정상 종료 | graceful shutdown | 새 요청을 막고 처리 중인 것을 끝낸 뒤 종료 | [06](lessons/06-sdk-observability-operations.md) |

## 상호 운용과 이전

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 상호 운용 | interoperability | 다른 구현·세대끼리 함께 동작 | [07](lessons/07-interop-migration-research.md) |
| 이중 세대 서버 | dual-era server | 두 규격 세대를 모두 받는 서버 | [07](lessons/07-interop-migration-research.md) |
| 탐색 | probe | `server/discover`로 서버 세대를 알아봄 | [07](lessons/07-interop-migration-research.md) |
| 대체 | fallback | 서버가 새 메서드를 모를 때만 옛 방식으로 내려감 | [07](lessons/07-interop-migration-research.md) |
| 세션 ID | Mcp-Session-Id | 옛 HTTP 방식의 세션 번호. 2026-07-28에서 제거 | [07](lessons/07-interop-migration-research.md) |
| 기능 행렬 | feature matrix | 구현·버전별 지원 여부 표. 빈칸은 미검증 | [07](lessons/07-interop-migration-research.md) |
