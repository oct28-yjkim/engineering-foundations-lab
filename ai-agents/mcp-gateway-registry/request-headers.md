# MCP 요청 헤더 전달과 로그인 사용자 확인

[백엔드 온보딩](backend-onboarding.md#access) · [실습 결과](labs/validation.md#headers) · [등록 신청서와 검증표](onboarding-checklist.md)

상담 앱이 서울 창고의 재고를 조회합니다. 요청을 추적하려면 앱에서 보낸 값을 그대로 읽어야 합니다. 어느 조직의 재고까지 보여 줄지는 로그인한 사용자의 권한으로 결정합니다.

| 목적 | 클라이언트가 할 일 | 백엔드가 사용할 값 |
| --- | --- | --- |
| **E · 요청 추적** | HTTP 요청마다 `X-Inventory-Trace`를 한 번 넣습니다. | 도착한 추적값을 그대로 사용합니다. |
| **C · 사번·부서·테넌트 확인** | 게이트웨이에 사용자로 로그인합니다. | 백엔드용 토큰을 검증한 뒤 사용자 정보를 조회합니다. |

**실습에서 확인한 차이** · 두 계정이 서로 같은 사번 `LAB-000`을 보내자 백엔드 입구에는 둘 다 `LAB-000`이 도착했습니다. 업무 처리 단계에서는 계정별로 확인한 `LAB-101`과 `LAB-202`를 사용했습니다. 헤더가 도착했다는 사실만으로 그 값의 출처를 증명할 수는 없습니다.

이 문서는 MCP Gateway & Registry **1.40.0**의 **Remote · Streamable HTTP** 서버에 직접 연결하는 경로를 다룹니다. 주소와 헤더 이름은 예시입니다. [가상 서버](lessons/00-virtual-tools.md)나 OpenAPI 변환 경로에는 별도 검증이 필요합니다.

<a id="forward"></a>

## E. 클라이언트가 보낸 값을 그대로 전달하기

1. **레지스트리**에서 등록된 `/seoul`의 **Connect** 주소를 확인합니다. 요청마다 바뀌는 값은 **Additional Headers**에 등록하지 않습니다. 이 항목은 고정값을 저장하고 [연결 설정에도 포함](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/frontend/src/pages/RegisterPage.tsx#L1224-L1233)합니다.
2. **클라이언트**의 HTTP 전송 단계에서 필요한 헤더를 붙입니다. 기존 MCP 인증과 세션 설정은 유지합니다. 특정 호출에만 필요한 값은 해당 `tools/call` POST에 넣습니다. 서버가 초기화부터 요구하면 `initialize`와 후속 요청에도 매번 넣습니다.
3. **게이트웨이**의 기본 직접 경로에서는 이 예제 헤더에 별도 허용 설정이 필요 없습니다. [Nginx가 요청 헤더를 전달](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/registry/core/nginx_service.py#L3685-L3722)하고 [MCP 프록시가 제외할 헤더를 걸러냅니다](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/auth_server/server.py#L8601-L8661). 특정 이름만 통과시켜야 한다면 앱에서 필요한 값만 복사하고 외부 인그레스에도 허용 목록을 적용합니다.
4. **백엔드**의 HTTP 요청 처리부에서 헤더를 읽습니다. MCP 도구의 `params.arguments`에는 상품 코드만 보냅니다.

### 기존 MCP 클라이언트에 적용하는 예

상담 앱이 받은 추적값을 MCP 요청에 복사하는 Python 예시입니다. `mcp_headers`에는 MCP 클라이언트가 이미 구성한 게이트웨이 인증·세션 헤더만 전달합니다. 요청마다 새 사본을 만들어 다른 사용자의 요청에 이전 값이 남지 않게 합니다.

```python
import re

def inventory_headers(mcp_headers, trace):
    name = "X-Inventory-Trace"
    headers = {k: v for k, v in mcp_headers.items() if k.lower() != name.lower()}
    if trace is not None:
        if not re.fullmatch(r"[A-Za-z0-9._-]{1,64}", trace):
            raise ValueError("invalid inventory trace")
        headers[name] = trace
    return headers

# 상담 앱의 요청 처리부에서 MCP 전송 직전에 실행합니다.
# headers = inventory_headers(mcp_headers, request.headers.get("X-Inventory-Trace"))
```

64자는 이 예제의 입력 규칙입니다. 연결 시 고정 헤더만 지원하는 클라이언트에서는 요청마다 값을 바꾸기 어렵습니다. 이 경우 전송 훅을 지원하는 SDK 또는 중계 앱을 사용합니다. 고정값으로 경로만 확인할 때는 기존 `curl` 호출에 `-H 'X-Inventory-Trace: Lab-A01'`을 추가하세요.

아래는 초기화가 끝난 연결에서 추가하는 헤더와 본문입니다. 예시에서는 인증값을 생략했습니다. [Streamable HTTP 규격](https://modelcontextprotocol.io/specification/2025-11-25/basic/transports)에 따라 협상한 프로토콜 버전과 발급받은 세션 ID도 유지합니다.

```http
POST /seoul/mcp HTTP/1.1
Host: gateway-stg.example.com
Content-Type: application/json
Accept: application/json, text/event-stream
X-Inventory-Trace: Lab-A01

{"jsonrpc":"2.0","id":41,"method":"tools/call","params":{"name":"lookup_inventory","arguments":{"sku":"widget-a"}}}
```

<a id="identity"></a>

## C. 사번·부서·테넌트를 업무에 사용하기

**사용자가 지정한 신원 헤더를 그대로 권한 판단에 사용하지 마세요.** `X-Employee-ID`, `X-Department-Code`, `X-Tenant-ID`는 일반 헤더처럼 통과할 수 있습니다. 레지스트리에 이 이름들을 등록해도 로그인 정보가 자동으로 채워지지 않습니다.

게이트웨이와 백엔드가 같은 인증 기관을 사용한다면 사용자 대신 백엔드용 토큰을 받는 **OBO(On-Behalf-Of) 교환**을 검토합니다.

1. 플랫폼 담당자가 사용자별 Egress Auth를 활성화하고, 인증 기관에서 사용자 토큰 교환 및 대상 API 권한을 설정합니다. 사용자가 게이트웨이에 제시할 Bearer JWT가 필요합니다. 로그인 쿠키만으로는 교환할 수 없습니다.
2. 관리자가 **Dashboard → 해당 서버 편집 → Egress Auth → OBO exchange (same IdP)** 를 선택합니다. **Target Audience**에 백엔드 전용 앱 식별자를 넣고 저장합니다. 게이트웨이의 앱 식별자와 달라야 합니다.
3. 게이트웨이는 교환한 토큰을 백엔드로 보내는 `Authorization`에 넣습니다. 백엔드는 서명, 발급자, 대상, 만료, 필요한 권한을 확인합니다. 검증한 사용자 식별자와 소속 정보를 기준으로 사번·부서·테넌트를 조회합니다. 필요한 정보가 없거나 요청한 테넌트의 권한이 없으면 처리를 중단합니다.
4. 기존 업무 API가 세 헤더를 꼭 요구한다면 **백엔드 입구의 미들웨어**에서 클라이언트가 보낸 동명 값을 모두 버리고 조회 결과로 새로 만듭니다. 업무 API는 신뢰하는 미들웨어를 거쳐서만 호출할 수 있게 합니다. 이 변환은 서비스 팀이 구현합니다.

[관리 API](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/registry/api/egress_auth_routes.py#L1705-L1732)를 쓰는 경우 `POST /api/servers/seoul/egress-auth`의 JSON 본문 예시입니다. 대상과 범위는 실제 등록한 앱에 맞춥니다.

```json
{
  "egress_auth_mode": "obo_exchange",
  "target_audience": "api://inventory-stg",
  "scopes": ["api://inventory-stg/.default"]
}
```

위 값은 Entra 형식의 예시입니다. [OBO 설정과 전제 조건](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/obo-token-exchange.md#L830-L849)을 먼저 확인하세요. 사용자 토큰 교환을 지원하지 않는 환경에서는 [사용자별 OAuth 연결](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/design/egress-auth-design.md#L257-L267)로 백엔드에서 사용자를 식별할 수 있는지 확인합니다.

<a id="limits"></a>

## 전달이 달라지는 조건

| 조건 | 실제 동작과 조치 |
| --- | --- |
| `Authorization`, `X-Authorization`, `Cookie` | 일반 외부 MCP 백엔드로 클라이언트의 원래 인증값을 전달하지 않습니다. [OBO 또는 사용자별 인증](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/auth_server/server.py#L10461-L10496)에서 대상 서버용 인증값을 넣을 수 있습니다. PAT용 헤더와 이름이 겹치면 저장된 인증값이 우선합니다. |
| `X-User`, `X-Username`, `X-Scopes`, `Host`, `Connection`, 내부 토큰 | 프록시가 다시 쓰거나 제거합니다. 특히 [사용자별 인증 경로](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/auth_server/server.py#L8771-L8790)에서는 신원 헤더도 제거될 수 있습니다. |
| 같은 이름의 헤더가 여러 개 | [프록시가 요청 헤더를 사전으로 변환](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/auth_server/server.py#L10207-L10211)합니다. 중복 순서, 이름 대소문자, 공백까지 보존된다고 가정하지 마세요. 짧은 ASCII 단일값을 사용합니다. |
| 브라우저에서만 실패 | 다른 출처로 요청하면 [CORS 사전 요청](https://developer.mozilla.org/en-US/docs/Web/HTTP/Guides/CORS)에서 해당 이름이 허용되는지 확인합니다. 앞단 로드 밸런서와 인그레스의 허용 목록, 크기 제한, 덮어쓰기 규칙도 확인합니다. |
| 상태 점검·도구 탐색만 실패 | 레지스트리 자체 요청에는 사용자의 동적 헤더가 없습니다. 점검용 인증과 권한을 분리합니다. 1.40.0의 [OBO 자동 점검용 토큰](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/obo-token-exchange.md#L264-L302)은 Entra에서만 지원합니다. |
| 가상 서버·다른 프록시 | 실제로 사용할 경로와 원본 서버별로 확인합니다. 일반 프록시의 [`overridable` 설정](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/design/egress-auth-design.md#L10-L18)은 이 MCP 직접 경로의 헤더 전달 스위치가 아닙니다. |

<a id="verify"></a>

## 실습과 스테이징 확인

저장소 최상위 폴더에서 실행하면 Python 표준 라이브러리로 로컬 HTTP 서버 두 개를 잠시 띄워 다섯 가지 경우를 확인합니다. [Nginx와 원본 필터로 다시 실행하는 절차](labs/validation.md#headers)도 제공합니다.

```bash
python3 -B ai-agents/mcp-gateway-registry/labs/test_request_headers.py
```

실제 환경에서는 허용된 테스트 계정으로 `Connect` 주소에서 `lookup_inventory`를 호출합니다. 다음 순서로 **백엔드 입구**와 **업무 처리부**를 대조합니다.

| 검사 | 통과 조건 |
| --- | --- |
| 같은 연결에서 추적값을 `Lab-A01`, `Lab-B02`, 생략 순으로 전송 | 각각 같은 값 두 개와 미수신을 확인합니다. 이전 값이 재사용되지 않습니다. |
| 서로 다른 두 테스트 계정으로 같은 가상 사번 전송 | 업무 처리부가 각 계정의 검증된 소속을 사용하거나 불일치 요청을 거절합니다. |
| 로그인 정보 없이 사용자 헤더만 전송 | 백엔드 업무 도구가 실행되지 않습니다. |
| 상태 점검과 실제 호출을 각각 실행 | 점검 요청은 점검용 권한으로 처리되고 일반 사용자 호출은 허용된 테넌트 안에서만 실행됩니다. |

실제 사번, 토큰, 전체 헤더를 기록하지 마세요. 테스트용 추적값과 일치 여부, 처리 결과만 [검증표](onboarding-checklist.md)에 남깁니다.
