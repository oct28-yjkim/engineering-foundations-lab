# MCP Gateway & Registry 용어 사전

[과정 안내](README.md) · [MCP 기본 용어](../mcp/glossary.md)

## 서버와 도구

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 레지스트리 | registry | 어떤 서버가 어떤 도구를 제공하는지 등록하고 관리하는 곳입니다. | [00](lessons/00-virtual-tools.md) |
| 게이트웨이 | gateway | 앱의 요청을 받아 접근 권한을 확인하고 해당 서버로 전달합니다. | [00](lessons/00-virtual-tools.md) |
| 가상 MCP 서버 | virtual MCP server | 여러 서버에서 고른 도구를 앱이 한 주소로 이용하게 합니다. | [00](lessons/00-virtual-tools.md) |
| 백엔드 서버 | backend server | 선택한 도구를 실제로 실행하는 서버입니다. | [00](lessons/00-virtual-tools.md) |
| 별칭 | alias | 가상 서버에서 원래 도구 이름 대신 앱에 보여 주는 이름입니다. | [00](lessons/00-virtual-tools.md) |

## 등록과 권한

| 용어 | 영문 | 쉬운 말 | 사용 예 |
| --- | --- | --- | --- |
| 백엔드 주소 | `proxy_pass_url` | 게이트웨이가 원본 서버에 요청할 때 쓰는 실제 URL입니다. | [원본 서버 주소](backend-onboarding.md#prepare) |
| 등록 경로 | `path` | 레지스트리에서 서버를 식별하는 값입니다. 예를 들어 서울은 `/seoul`입니다. | [등록 항목](backend-onboarding.md#register) |
| 접속 주소 | Connect URL | 사용자가 앱에 입력하는 게이트웨이 주소입니다. | [게이트웨이 연결](backend-onboarding.md#access) |
| 도구 탐색 | `tools/list` | 클라이언트가 도구 이름과 입력 형식을 가져옵니다. | [목록 대조](backend-onboarding.md#test) |
| 도구 호출 | `tools/call` | 클라이언트가 사용할 도구 이름과 인자를 보냅니다. | [재고 조회](backend-onboarding.md#test) |
| 화면 표시 권한 | Can see | 레지스트리 화면에서 도구를 찾을 수 있는 그룹을 확인합니다. | [그룹 설정](backend-onboarding.md#access) |
| 실행 권한 | Can call | 게이트웨이를 통해 해당 도구를 호출할 수 있는 그룹을 확인합니다. | [허용·거부 검사](backend-onboarding.md#test) |

**헷갈리기 쉬운 이름** · 서울 창고에 직접 연결할 때는 `lookup_inventory`를 부릅니다. 이 예제의 가상 서버에 연결할 때는 `seoul_stock`을 부릅니다. [두 요청의 경로 비교](lessons/00-virtual-tools.md#2-구조)
