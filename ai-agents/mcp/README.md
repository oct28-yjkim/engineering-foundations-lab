# MCP: Zero to Hero → Protocol, Trust & Tool Execution Engineering

[전체 지도](../../STUDY_GUIDE.md) › [AI 에이전트](../README.md) › MCP

> **처음 시작한다면 [순서대로 읽고 실습하기](learning-path.md)부터 읽으세요.** 개념 설명·실행 위치·예상 결과·지원 범위를 한 단계씩 연결합니다.

Model Context Protocol을 함수 연결법에서 출발하여 **프로토콜 계약·권한 경계·장애 후 실행 결과·구현 검증**까지 연구하는 개요 1강 + 기본 7강(14모듈) 과정입니다. “연결 성공”을 “안전한 agent”와 같은 뜻으로 쓰지 않습니다. 기본은 실제 client/server 실행·요청 관측·오류 진단이며 GPU·모델 API·외부 계정은 필수가 아닙니다.

## 강의 (기본 트랙)

모든 강의는 [강의 표준](../../foundations/lesson-standard.md)의 여덟 칸(쉬운 말 → 구조(물리·논리 그림) → 동작 흐름 → 기능 → LAB → 제약 → 문제 해결 → 확인 문제)을 따릅니다. LAB은 합성 재고 서버 [`course_server.py`](labs/course_server.py) 하나를 stdio와 HTTP로 직접 불러 보며, 모든 예상 출력은 `scripts/lab_run.py`로 실측한 값입니다. 용어는 [용어 사전](glossary.md)에 모았습니다.

| 강의 | 모듈 | 핵심 질문 | 대표 LAB |
| --- | --- | --- | --- |
| [00 한눈에 보기](lessons/00-overview-first-call.md) | — | 호스트·클라이언트·서버는 각각 무엇을 맡는가? | SDK venv, 첫 호출, 바이트로 보기 |
| [01 아키텍처·JSON-RPC·규격 버전](lessons/01-architecture-revisions.md) | MC01–02 | 요청 `id`·`clientInfo`·`_meta`가 보장하는 것과 못 하는 것은? | 봉투 누락·버전 불일치 오류 코드 |
| [02 도구·리소스·프롬프트 계약과 캐시](lessons/02-contracts-context-cache.md) | MC03–04 | 스키마 통과가 실행 가능·안전을 뜻하는가? | SDK의 느슨한 인자 변환, `cacheScope` 오설정 |
| [03 전송: stdio와 Streamable HTTP](lessons/03-transports-routing.md) | MC05–06 | 메시지 도착과 올바른 처리는 같은가? | 프레이밍·stdout 오염, HTTP 헤더·Origin·SSE 취소 |
| [04 인가·신뢰 경계](lessons/04-authorization-trust.md) | MC07–08 | 인증된 호출에서도 무엇을 거부해야 하는가? | 401·403·테넌트 격리·`requestState` 주체 묶기 |
| [05 추가 입력·취소·재시도](lessons/05-mrtr-recovery-extensions.md) | MC09–10 | 응답이 끊겨도 한 번만 실행되게 하려면? | MRTR 왕복·봉인의 한계·멱등 키 재시도 |
| [06 SDK 내부·관측·운영](lessons/06-sdk-observability-operations.md) | MC11–12 | SDK 편의 기능 뒤의 실제 경로와 실패 층은? | 소스 위치 찾기·오류 층·왕복 시간·남은 프로세스 |
| [07 상호 운용·이전·미니 연구](lessons/07-interop-migration-research.md) | MC13–14 | 한 구현의 성공을 다른 세대·구현에 일반화할 수 있는가? | 두 세대 stdio·HTTP 비교, 호환성 기록표 |

빠른 시작(저장소 루트, bash·Python 3.10+·curl·jq):

```bash
source ai-agents/mcp/labs/env.sh
mcp_setup          # 별도 venv에 mcp==2.3.0
sdkdemo discover   # SDK 클라이언트로 첫 호출
```

기준일은 **2026-12-06**, 규격은 **2026-07-28**, Python SDK는 **2.3.0**입니다. SDK 버전과 규격 버전은 서로 다른 축입니다. [공식 버전 규칙](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning), [변경 사항](https://modelcontextprotocol.io/specification/2026-07-28/changelog), [SDK 릴리스](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.3.0)를 함께 확인합니다.

## 더 깊이

여러 창고가 똑같이 `lookup_inventory`를 제공한다면 [MCP Gateway & Registry 실습](../mcp-gateway-registry/lessons/00-virtual-tools.md)에서 두 도구를 한 주소로 묶고 별칭으로 창고를 선택해 보세요.

1. [환경·안전 범위](environment.md)와 [28주 심화 커리큘럼](curriculum.md): 강의별 제출물과 평가 기준.
2. [운영·트러블슈팅](operations.md)과 [소스 지도](source-reading.md): 강의 LAB에서 본 실패를 규격·구현·시험에 연결.
3. [호환성 지도](compatibility.md): 현대·이전 규격과 구현별 차이.
4. [평가표](assessment.md): 실행한 범위, 설계만 한 범위, 미검증 환경을 구분해 제출.

권장 시간은 **28주 × 주 12시간 = 336시간**입니다. MC14는 기존 자산을 사용하는 2주 연구이며, [8주 MCP 경계·복구 캡스톤](../../capstones/mcp-tool-boundary-recovery.md)은 별도 확장 과정입니다. 기간이나 테스트 수 자체를 숙련도의 보장으로 사용하지 않습니다.

## 제공물과 증거 경계

| 범위 | 이 코스가 제공하고 실측한 것 | 증명하지 않는 것 |
| --- | --- | --- |
| 와이어(stdio) | `mcpwire.py`로 JSON-RPC 줄을 직접 보내고 받음: 봉투·오류 코드·프레이밍·취소·세대 결정(00·01·03·05·07강) | 다른 SDK·호스트의 파서 동작 |
| SDK 클라이언트 | `sdk_demo.py`: 탐색·legacy·캐시·MRTR 루프·타임아웃·오류 층·stdout 오염(00·02·03·05·06·07강) | 다른 언어 SDK, 실제 AI 앱의 승인 화면 |
| HTTP | 127.0.0.1 Streamable HTTP: MCP 헤더·Accept·Origin·SSE 진행 알림·스트림 끊기 취소·옛 세션 방식(03·07강) | TLS·프록시·다중 인스턴스 배포 |
| 인가 | 합성 토큰 표로 401·403·대상·범위·테넌트 격리·`requestState` 주체 묶기(04강) | 실제 인가 서버·JWT 서명 검증·동의 화면 |
| 복구 | 메모리 원장으로 멱등 키 재시도·거절·위조 상태·재사용(05강) | 동시 재시도의 원자성, 영구 저장소 |
| 회귀 검사 | `sdk_lab.py --run-local` 10개, 원리 모형 단위 테스트 151개(06강) | 공식 규격 준수 검사(conformance) 전체 |

실행 상태와 테스트 수는 [검증 기록](labs/validation.md)에 적습니다. 가벼운 모형이 다루지 않는 부분을 강의의 수동 실험과 구술 질문으로 명확히 남깁니다.

## 학습 중 반드시 지킬 경계

tool 설명·annotations·resource 내용·prompt template은 권한을 주는 명령이 아닙니다. roots도 OS sandbox가 아닙니다. MCP 연결 인증과 앱의 작업 승인, downstream 데이터 접근 권한은 각각 확인합니다. 실제 토큰·DB 암호·클라우드 키를 모델 prompt·tool 결과·trace에 싣지 않습니다. secret 사용 설계는 [OpenBao](../../secrets-management/openbao/README.md)와 [Vault](../../secrets-management/vault/README.md) 트랙으로 확장하되, 기본 실습에는 자격 증명을 넣지 않습니다.

현재 규격에서 Roots·Sampling·Logging은 Deprecated이고 Tasks는 선택 extension입니다. 새 구현에 deprecated 기능을 추가하는 대신 이전 시스템 분석·마이그레이션 과제로 다룹니다. 모든 기능이 모든 client에 지원된다고 가정하지 않습니다. [공식 변경 사항](https://modelcontextprotocol.io/specification/2026-07-28/changelog)

**LLM 호출 경계:** agent가 부르는 모델 API를 [LiteLLM](../../ai-inference/litellm/README.md) 같은 AI 게이트웨이 뒤로 모으면 공급자 키를 agent에 주지 않고 가상 키·예산·rate limit으로 통제할 수 있습니다. MCP 도구 권한과 모델 호출 권한은 별개로 설계합니다.
