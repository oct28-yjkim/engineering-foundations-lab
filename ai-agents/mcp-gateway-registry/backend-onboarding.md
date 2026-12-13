# MCP 백엔드 온보딩 가이드 초안

[과정 안내](README.md) · [신청·검증 양식](onboarding-checklist.md) · [용어 사전](glossary.md)

서울 창고의 재고를 상담 앱에서 조회하려고 합니다. 상담원은 `widget-a`가 몇 개 남았는지 볼 수 있고, 주문을 예약할 권한은 없습니다. 이 문서에서는 서버 하나를 연결하고 **누가 어떤 도구를 호출할 수 있는지** 확인합니다.

MCP Gateway & Registry **1.40.0**의 게이트웨이 모드를 기준으로 합니다. 아래 주소, 그룹, 수량은 스테이징 예시입니다. 실제 조직의 검증 결과는 [별도 양식](onboarding-checklist.md)에 기록하세요.

| 담당 | 수행할 일 | 다음 담당자에게 전달할 결과 |
| --- | --- | --- |
| 백엔드 개발팀 | [사전 점검](#prepare) | 서버 주소, 도구 스키마, 직접 조회한 수량 |
| 플랫폼 담당자 | [등록](#register)과 [권한 설정](#access) | 등록 경로, 실제 호출 가능 그룹, 연결 주소 |
| 서비스·플랫폼 담당자 | [허용·거부 확인](#test) | 사용자별 결과와 백엔드 실행 기록 |
| 운영 담당자 | [운영 전환과 롤백](#release) | 공개 대상, 관찰 기준, 중단·복구 담당자 |

<a id="prepare"></a>

## 1. 등록할 서버와 주소 확인하기

| 현재 상태 | 진행 방법 |
| --- | --- |
| 이미 Streamable HTTP로 MCP 요청을 받는 서버 | 아래 세 주소를 확인하고 등록을 준비합니다. |
| REST API와 OpenAPI 3.x 명세만 있음 | [OpenAPI MCP 서버 기능](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/openapi-mcp-servers.md)을 사용할 수 있는지 확인합니다. 명세의 각 작업이 도구가 되므로 공개할 작업을 먼저 선별합니다. |
| 로컬에서 명령으로 실행하는 stdio 서버 | 팀 공용으로 게이트웨이를 거치려면 HTTP로 접근할 수 있게 별도 배포합니다. 로컬 실행 설정을 등록해도 레지스트리가 프로세스를 실행해 주지는 않습니다. |

[원격 MCP 서버](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/faq/deploying-and-registering-servers-agents.md)는 백엔드 팀이 먼저 배포합니다. 등록 전에는 첫 두 값을 확정하고, 앱에 넣을 주소는 활성화한 뒤 확인합니다.

| 구분 | 서울 창고 예시 | 누가 사용하는가 |
| --- | --- | --- |
| 백엔드 URL · `proxy_pass_url` | `https://inventory-stg.example.com/mcp` | 게이트웨이가 원본 서버에 요청을 보냅니다. |
| 등록 경로 · `path` | `/seoul` | 레지스트리와 권한 정책이 이 서버를 식별합니다. |
| 앱의 접속 URL · `Connect` | `https://gateway-stg.example.com/seoul/mcp` | 상담 앱이 게이트웨이에 연결합니다. 끝의 `/mcp`는 서버에 따라 달라집니다. |

### 백엔드에서 직접 확인할 것

- [ ] 스테이징용 MCP 클라이언트에서 서버에 연결해 `tools/list`로 실제 도구 이름과 `inputSchema`를 확인했습니다.
- [ ] `lookup_inventory`에 `{"sku":"widget-a"}`를 보내 고정한 서울 창고 재고 7개를 확인했습니다. 결과에 요청 범위 밖의 고객 정보나 다른 창고 데이터가 없습니다.
- [ ] 백엔드가 공유 서비스 계정을 사용한다면 해당 계정의 데이터 접근 범위를 확인했습니다. 사용자별 권한이 필요하면 [사용자별 인증 연동](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/design/egress-auth-design.md)을 먼저 결정합니다.

### 플랫폼에서 확인할 것

- [ ] 레지스트리의 상태 점검과 게이트웨이의 실제 호출 경로에서 백엔드까지 DNS, 네트워크, TLS 인증서, 인증 방식을 확인했습니다.
- [ ] 같은 경로로 이미 등록된 서버가 없는지 확인했습니다. 기존 서버 변경이라면 이전 URL, 활성 상태, 권한과 버전을 기록해 둡니다.
- [ ] 등록·활성화 담당자와 실제 호출에 쓸 일반 사용자 계정을 구분했습니다. 허용 그룹에 속하지 않는 검증 계정도 준비했습니다.

<a id="register"></a>

## 2. 레지스트리에 서버 등록하기

1. Registry 대시보드에서 **MCP Servers → Register**를 엽니다.
2. `Remote`와 `Streamable HTTP`를 선택하고 [신청서](onboarding-checklist.md)의 서비스명, 설명, 고유 경로와 백엔드 URL을 입력합니다. 설명에는 도구가 조회하는 창고와 반환하는 정보를 적습니다.
3. [백엔드 인증 방식](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/faq/registering-auth-protected-servers.md)을 설정합니다. 서비스용 Bearer나 API 키를 사용하면 승인된 저장소에서 받아 등록합니다. 레지스트리 관리용 토큰과 백엔드 접속용 자격 증명은 따로 관리합니다.
4. 표시 범위를 `group-restricted`로 두고 허용 그룹을 지정합니다. 저장 후 등록 경로와 초기 비활성 상태를 확인합니다. 환경에서 등록 심사나 보안 검사를 사용하면 보류·차단 사유를 해소한 후 진행합니다.

### API로 등록하는 경우

화면과 API 중 한 방법으로 한 번만 등록하세요. [외부 등록 API](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/registry/api/server_routes.py#L4533-L4628)를 사용한다면 `POST /api/servers/register`에 아래 값을 **폼 필드**로 보냅니다. 신규 등록 시 경로 중복을 먼저 확인하고, 기존 서버를 덮어쓰지 않도록 `overwrite=false`를 명시합니다.

| 폼 필드 | 예시 값 |
| --- | --- |
| `name` / `description` | `Seoul Inventory` / `서울 창고의 품목별 재고 수량 조회` |
| `deployment` / `supported_transports` | `remote` / `streamable-http` |
| `path` / `proxy_pass_url` | `/seoul` / `https://inventory-stg.example.com/mcp` |
| `auth_scheme` / `auth_credential` | `bearer` / 실행 시 비밀 저장소에서 주입 |
| `visibility` / `allowed_groups` | `group-restricted` / `inventory-readers` |
| `overwrite` | `false` |

등록 응답 `201`은 서버 정보가 저장됐다는 뜻입니다. 신규 등록의 기본 상태는 [비활성](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/registry/api/server_routes.py#L4580-L4586)입니다. 검색에 보이지 않아도 같은 경로를 다시 만들기 전에 등록 결과부터 확인하세요.

<a id="access"></a>

## 3. 조회 권한을 부여하고 활성화하기

[Settings → IAM → Groups](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/iam-settings-ui.md)에서 실제 로그인 그룹과 연결된 `inventory-readers`를 선택합니다. **Server Access**에 `/seoul`을 추가하고 다음과 같이 설정합니다.

| 설정 | 값 |
| --- | --- |
| 메서드 | `tools/list`, `tools/call`. 구형 연결 절차를 쓰는 클라이언트에는 `initialize`, `notifications/initialized`, `ping`도 포함합니다. |
| 허용 도구 | `lookup_inventory` 하나만 지정합니다. `*`를 지정하면 나중에 추가되는 도구까지 허용됩니다. |
| 화면 표시 | 대시보드에서 해당 서버를 찾아야 하면 `UI Permissions → list_service`에 `/seoul`을 추가합니다. |

관리자는 [Tool access](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/faq/which-groups-can-call-a-tool.md)에서 **Can see**와 **Can call**을 각각 확인합니다. 비활성 서버는 조회 옵션에 포함합니다. 다른 그룹의 전체 실행 권한이나 여러 그룹의 조합으로 예약 도구가 허용되는지도 확인합니다.

### 게이트웨이 URL로 연결하기

대시보드에서 `/seoul`을 켠 뒤 상태를 새로 고칩니다. [활성화 API](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/registry/api/server_routes.py#L5797-L5827)를 사용하면 `POST /api/servers/toggle`에 폼 필드 `path=/seoul`, `new_state=true`를 보냅니다. 활성화 응답에서 `new_enabled_state`와 상태 점검 결과인 `status`를 모두 확인합니다.

서버 카드의 **Connect**에서 게이트웨이 URL을 확인한 뒤 스테이징용 MCP 클라이언트에 입력합니다. 일반 사용자 계정으로 로그인하고 다음 검사를 수행합니다. 연결 설정에 포함된 인증 헤더는 티켓과 로그에서 제외합니다.

### 요청별 헤더가 필요할 때

- 추적값은 [클라이언트의 HTTP 요청](request-headers.md#forward)에 넣습니다. 같은 이름으로 고정값을 등록할 필요가 없습니다.
- 사번·부서·테넌트가 접근 범위를 결정한다면 [사용자별 백엔드 인증과 신원 확인](request-headers.md#identity)을 구성합니다. 클라이언트가 적은 사번은 검증된 신원으로 취급하지 않습니다.

<a id="test"></a>

## 4. 조회 성공과 권한 거부 확인하기

같은 상품을 백엔드와 게이트웨이 양쪽에서 조회해 수량과 창고 경로를 비교합니다. 아래 값은 `tools/call` 요청의 `params` 부분입니다.

```json
{
  "name": "lookup_inventory",
  "arguments": {
    "sku": "widget-a"
  }
}
```

| 검사 | 수행 방법 | 통과 기준 |
| --- | --- | --- |
| 도구 탐색 | 허용 계정으로 `tools/list` 실행 | `lookup_inventory`의 이름과 인자 형식이 원본과 일치합니다. 기본 목록 필터를 쓰면 예약 도구는 보이지 않습니다. |
| 조회 성공 | `tools/call`로 위 예시 실행 | 도구 오류가 없고 서울 창고의 고정 수량 7개를 반환합니다. 백엔드 기록에서도 서울 창고를 확인합니다. |
| 요청별 헤더 사용 시 | [추적값 변경·생략과 두 계정 비교](request-headers.md#verify) | 백엔드가 요청별 값을 받고 업무 처리부는 검증한 사용자 정보만 사용합니다. |
| 미허용 사용자 | 권한이 없는 일반 계정으로 같은 조회 시도 | 재고를 받지 못하고 백엔드 조회도 실행되지 않습니다. |
| 미허용 작업 | 허용 계정으로 스테이징에서 실제 예약을 만들지 않는 모의 도구 `reserve_item` 호출 | 권한 거부가 확인되고 예약 실행 건수와 재고 변동이 모두 0입니다. 실제 주문이나 예약을 만들지 않습니다. |
| 운영 추적 | 같은 시각의 게이트웨이와 백엔드 로그 대조 | 호출 주체, 대상 경로, 도구, 성공·거부와 소요 시간을 확인할 수 있습니다. 토큰과 원문 개인정보가 남지 않습니다. |

도구 목록에 예약이 보이지 않아도 [실제 호출 권한](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/faq/tool-level-access-control.md)은 따로 확인합니다. 입력 오류나 연결 실패는 권한 거부의 증거가 되지 않습니다.

### 결과가 예상과 다르면

| 증상 | 먼저 확인할 것 |
| --- | --- |
| 등록은 됐는데 앱이 연결되지 않습니다. | 등록한 경로의 활성 상태와 상태 점검 결과를 확인한 뒤 `Connect` 주소를 대조합니다. |
| 서버가 보이지만 호출이 거부됩니다. | 대상 계정의 실제 그룹, `tools/call` 메서드와 `lookup_inventory` 도구 권한을 각각 확인합니다. |
| 조회는 되지만 부산 수량 2개가 나옵니다. | 게이트웨이가 선택한 경로가 `/seoul`인지, 연결된 백엔드가 서울인지 확인합니다. |
| 예약 요청이 성공합니다. | 운영 전환을 중단하고 추가 그룹의 권한과 도구 전체 허용 설정을 확인합니다. 수정 후 허용·거부 검사를 모두 반복합니다. |

<a id="release"></a>

## 5. 운영 전환과 롤백

1. **운영 전환** · 운영 전용 주소·인증 정보·그룹을 다시 확인하고 소수 사용자에게 먼저 엽니다. 운영에서는 승인된 읽기 전용 데이터로 조회 결과를 확인합니다.
2. **중단 조건** · 다른 창고의 수량이 반환되거나, 미허용 호출이 성공하거나, 기존 서비스의 오류율·응답 시간 기준을 벗어나면 확대를 중단합니다.
3. **롤백** · 신규 서버는 `/seoul`을 끄고 신규 권한을 회수합니다. API는 같은 토글 경로에 `new_state=false`를 보냅니다. 기존 서버 변경은 이전 설정과 권한으로 되돌립니다. 신규 경로가 차단되고 기존 경로가 정상인지 다시 확인합니다.
4. **인계** · 등록 경로, 서비스 담당자, 검증 시각, 허용·거부 결과, 비밀값을 가린 로그 링크와 롤백 담당자를 기록합니다.

### 두 번째 창고를 추가할 때

부산 서버도 `/busan`으로 따로 등록하고 같은 검사를 마칩니다. 앱에서 두 창고를 한 주소로 쓰려면 그때 [가상 MCP 서버](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/design/virtual-mcp-server.md)를 만들고 `seoul_stock`과 `busan_stock`으로 구분합니다. 가상 서버와 원본 서버의 호출 권한을 모두 확인합니다.

[신청·검증 양식 작성하기](onboarding-checklist.md) · [두 창고의 별칭으로 실습하기](lessons/00-virtual-tools.md) · [MCP 권한 강의](../mcp/lessons/04-authorization-trust.md)
