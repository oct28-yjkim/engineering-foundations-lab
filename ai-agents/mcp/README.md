# MCP · 도구 탐색부터 호출과 복구까지

[전체 학습 지도](../../STUDY_GUIDE.md) · [AI 에이전트](../README.md) · [학습 순서](learning-path.md)

“상품이 몇 개 남았나요?” 앱은 먼저 `tools/list`로 도구 이름과 입력 형식을 확인합니다. 그다음 `tools/call`로 `lookup_inventory`에 상품 코드를 보내면 수량을 받습니다. 재고를 조회해도 예약 건수는 그대로입니다.

이 과정에서는 **MCP(Model Context Protocol)**를 따라 클라이언트와 서버가 어떤 메시지를 주고받는지 확인합니다. 모델, GPU, 외부 계정 없이 합성 재고 서버를 실행합니다.

## 재고를 한 번 조회하려면

[실습 환경](environment.md)을 준비한 뒤 저장소 최상위 폴더에서 Bash로 실행하세요. Python 3.10 이상, curl, jq가 필요합니다. 첫 실행에서는 별도 가상환경에 SDK를 설치합니다.

```bash
source ai-agents/mcp/labs/env.sh
mcp_setup
sdkdemo discover
wire --raw <<'EOF'
tools/call {"name":"lookup_inventory","arguments":{"sku":"widget-a"}}
EOF
```

`sdkdemo discover`가 출력하는 목록에서 `lookup_inventory`를 찾으세요. 마지막 명령이 실제로 재고를 조회합니다. 응답의 `structuredContent`에 `sku`가 `widget-a`, `quantity`가 7이면 됩니다. [첫 강의에서 요청과 응답 읽기](lessons/00-overview-first-call.md#5-lab)

## 강의 (기본 트랙)

입문 1강과 기본 7강으로 구성됩니다. 강의마다 [실습용 서버](labs/course_server.py)로 확인할 항목을 정리했습니다. [용어 사전](glossary.md) · [강의별 실습과 완료 기준](learning-path.md#mcp-practice)

| 강의 | 모듈 | 핵심 질문 | 대표 실습 |
| --- | --- | --- | --- |
| [00 한눈에 보기](lessons/00-overview-first-call.md) | — | 호스트·클라이언트·서버는 각각 무엇을 맡는가? | SDK venv, 첫 호출, 바이트로 보기 |
| [01 아키텍처·JSON-RPC·규격 버전](lessons/01-architecture-revisions.md) | MC01–02 | 요청 `id`·`clientInfo`·`_meta`가 보장하는 것과 못 하는 것은? | 봉투 누락·버전 불일치 오류 코드 |
| [02 도구·리소스·프롬프트 계약과 캐시](lessons/02-contracts-context-cache.md) | MC03–04 | 스키마 통과가 실행 가능·안전을 뜻하는가? | SDK의 느슨한 인자 변환, `cacheScope` 오설정 |
| [03 전송: stdio와 Streamable HTTP](lessons/03-transports-routing.md) | MC05–06 | 메시지 도착과 올바른 처리는 같은가? | 프레이밍·stdout 오염, HTTP 헤더·Origin·SSE 취소 |
| [04 인가·신뢰 경계](lessons/04-authorization-trust.md) | MC07–08 | 인증된 호출에서도 무엇을 거부해야 하는가? | 401·403·테넌트 격리·`requestState` 주체 묶기 |
| [05 추가 입력·취소·재시도](lessons/05-mrtr-recovery-extensions.md) | MC09–10 | 응답이 끊겨도 한 번만 실행되게 하려면? | MRTR 왕복·봉인의 한계·멱등 키 재시도 |
| [06 SDK 내부·관측·운영](lessons/06-sdk-observability-operations.md) | MC11–12 | SDK 편의 기능 뒤의 실제 경로와 실패 층은? | 소스 위치 찾기·오류 층·왕복 시간·남은 프로세스 |
| [07 상호 운용·이전·미니 연구](lessons/07-interop-migration-research.md) | MC13–14 | 한 구현의 성공을 다른 세대·구현에 일반화할 수 있는가? | 두 세대 stdio·HTTP 비교, 호환성 기록표 |

기준일은 **2026-12-06**, 규격은 **2026-07-28**, Python SDK는 **2.3.0**입니다. SDK 버전과 규격 버전은 서로 다른 축입니다. [공식 버전 규칙](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning), [변경 사항](https://modelcontextprotocol.io/specification/2026-07-28/changelog), [SDK 릴리스](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.3.0)를 함께 확인합니다.

## 더 깊이

| 다음 목표 | 안내 |
| --- | --- |
| 배포한 MCP 서버를 연결하고 권한을 확인하기 | [백엔드 온보딩 초안](../mcp-gateway-registry/backend-onboarding.md) · [신청·검증 양식](../mcp-gateway-registry/onboarding-checklist.md) |
| 이름이 같은 도구를 한 목록에서 구별하기 | [MCP Gateway & Registry 실습](../mcp-gateway-registry/lessons/00-virtual-tools.md) |
| 오류를 진단하고 근거 확인하기 | [운영 실습](operations.md) · [소스 지도](source-reading.md) · [호환성 지도](compatibility.md) |
| 14모듈을 순서대로 공부하기 | [28주 심화 과정](curriculum.md) · [평가표](assessment.md) · [8주 실전 프로젝트](../../capstones/mcp-tool-boundary-recovery.md) |

심화 과정의 권장 시간은 28주 × 주 12시간으로 총 336시간입니다. 마지막 모듈은 2주간의 미니 연구입니다. 8주 실전 프로젝트는 별도로 진행합니다.

## 제공물과 증거 경계

| 범위 | 이 코스가 제공하고 실측한 것 | 증명하지 않는 것 |
| --- | --- | --- |
| 와이어(stdio) | `mcpwire.py`로 JSON-RPC 줄을 직접 보내고 받음: 봉투·오류 코드·프레이밍·취소·세대 결정(00·01·03·05·07강) | 다른 SDK·호스트의 파서 동작 |
| SDK 클라이언트 | `sdk_demo.py`: 탐색·legacy·캐시·MRTR 루프·타임아웃·오류 층·stdout 오염(00·02·03·05·06·07강) | 다른 언어 SDK, 실제 AI 앱의 승인 화면 |
| HTTP | 127.0.0.1 Streamable HTTP: MCP 헤더·Accept·Origin·SSE 진행 알림·스트림 끊기 취소·옛 세션 방식(03·07강) | TLS·프록시·다중 인스턴스 배포 |
| 인가 | 합성 토큰 표로 401·403·대상·범위·테넌트 격리·`requestState` 주체 묶기(04강) | 실제 인가 서버·JWT 서명 검증·동의 화면 |
| 복구 | 메모리 원장으로 멱등 키 재시도·거절·위조 상태·재사용(05강) | 동시 재시도의 원자성, 영구 저장소 |
| 회귀 검사 | `sdk_lab.py --run-local` 10개, 원리 모형 단위 테스트 151개(06강) | 공식 규격 준수 검사(conformance) 전체 |

[검증 기록](labs/validation.md)에서 실행 환경, 확인한 항목과 한계를 확인하세요.

## 학습 중 반드시 지킬 경계

도구 설명, 주석, 리소스 내용과 프롬프트는 접근 권한을 부여하지 않습니다. `roots`만으로 운영체제의 파일 접근을 제한할 수도 없습니다. 연결 인증, 앱의 작업 승인, 백엔드 데이터 권한을 각각 확인하세요.

토큰과 비밀번호는 프롬프트, 도구 결과, 추적 로그에서 제외합니다. 자격 증명 관리는 [OpenBao](../../secrets-management/openbao/README.md)와 [Vault](../../secrets-management/vault/README.md)에서 다룹니다. [LiteLLM](../../ai-inference/litellm/README.md)으로 모델 호출 비용과 키를 관리할 때도 MCP 도구 권한은 별도로 설정합니다.

이 과정의 규격에서 Roots·Sampling·Logging은 사용 중단 예정이며 Tasks는 선택 확장입니다. [규격 변경 사항](https://modelcontextprotocol.io/specification/2026-07-28/changelog)과 클라이언트의 지원 범위를 함께 확인하세요.
