# 00. 이름이 같은 재고 조회 도구 두 개를 어떻게 구별할까요?

[← MCP 첫 호출](../../mcp/lessons/00-overview-first-call.md) · [과정 안내](../README.md) · [도구 호출 권한 →](../../mcp/lessons/04-authorization-trust.md)

“오늘 서울에서 `widget-a`를 다섯 개 받을 수 있나요?” 가상의 서울 창고에는 7개, 부산 창고에는 2개가 있습니다. 두 창고 모두 `lookup_inventory`에 상품 코드를 보내면 정확한 수량을 돌려줍니다. 그런데 챗봇이 부산에 물어보면 서울에서 다섯 개를 받을 수 있는데도 재고가 부족하다고 답할 수 있습니다.

두 도구를 한 목록에 넣을 때 서울 도구에는 `seoul_stock`, 부산 도구에는 `busan_stock`이라는 **별칭**을 붙여 봅시다. 앱은 창고를 구별할 수 있고 두 창고는 원래 쓰던 함수 이름을 그대로 유지합니다.

[용어 사전](../glossary.md) · [MCP Gateway & Registry 원본 저장소](https://github.com/agentic-community/mcp-gateway-registry) · [1.40.0 가상 MCP 서버 설계](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/design/virtual-mcp-server.md)

이 강의에서는 Python으로 창고를 선택하는 과정을 실습합니다. 실제 서버를 연결하는 작업은 [백엔드 온보딩 가이드 초안](../backend-onboarding.md)에서 다룹니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 레지스트리 | 창고별 업무 목록 | 어느 서버가 어떤 도구를 제공하는지, 가상 서버에는 어떤 도구를 넣을지 관리합니다. |
| 게이트웨이 | 전화를 연결하는 교환대 | 앱의 요청을 받아 권한을 확인하고 알맞은 서버로 보냅니다. |
| 가상 MCP 서버 | 창고 둘에 연결되는 대표 번호 | 여러 서버에서 고른 도구를 한 주소로 제공합니다. |
| 백엔드 서버 | 재고를 세어 알려 주는 창고 | 도구를 실행해 실제 값을 돌려줍니다. |
| 별칭 | 전화번호부의 ‘서울 재고’ | 가상 서버에서 앱에 보여 줄 도구 이름입니다. |

앱이 처음부터 두 서버에 따로 연결했다면 연결 대상과 도구 이름을 함께 보고 구별할 수 있습니다. 이번 문제는 두 서버의 도구를 **한 주소의 한 목록**으로 합칠 때 생깁니다.

## 2. 구조

**그림 00-1. 물리 구조: 가상 서버를 운영할 때의 구성과 실습 범위**

```mermaid
flowchart TB
    subgraph SYS["프로젝트 구성 · 주요 서비스만 표시"]
        R["레지스트리"] -->|"도구와 경로 설정"| G["게이트웨이"]
        C["앱"] -->|"한 주소로 요청"| G
        G -->|"인증과 전달"| P["인증 서버의 프록시"]
        P --> S["서울 창고 서버"]
        P --> B["부산 창고 서버"]
    end
    subgraph PC["이번 실습 · 내 PC"]
        J["warehouses.json"] -->|"설정 읽기"| L["inventory.py · 메모리에서 재고 조회"]
    end
```

프로젝트에서는 레지스트리가 설정을 만들고 게이트웨이가 그 설정으로 요청을 보냅니다. 이번 실습은 Python 프로세스 하나에서 설정 파일을 읽고 창고를 고르는 부분만 실행합니다.

**그림 00-2. 논리 구조: 두 별칭을 원래 이름과 경로로 풀기**

```mermaid
flowchart LR
    V["/virtual/inventory/mcp"] --> S["seoul_stock"]
    V --> B["busan_stock"]
    S -->|"서울"| A["/seoul · lookup_inventory"]
    B -->|"부산"| D["/busan · lookup_inventory"]
```

[설정 파일](../labs/warehouses.json)의 `tool_mappings`는 아래 표와 같습니다. 앱이 보낸 별칭으로 창고 경로와 원래 도구 이름을 찾습니다.

| 앱이 부르는 이름 `alias` | 서버 경로 `backend_server_path` | 창고가 받는 이름 `tool_name` |
| --- | --- | --- |
| `seoul_stock` | `/seoul` | `lookup_inventory` |
| `busan_stock` | `/busan` | `lookup_inventory` |

## 3. 동작 흐름

**그림 00-3. 동작 흐름: 앱이 서울 재고만 조회할 때**

```mermaid
sequenceDiagram
    autonumber
    participant C as 앱
    participant G as 가상 MCP 서버
    participant S as 서울 창고
    C->>G: tools/list
    G-->>C: seoul_stock, busan_stock
    C->>G: tools/call · seoul_stock(widget-a)
    G->>S: lookup_inventory(widget-a)
    S-->>G: quantity = 7
    G-->>C: quantity = 7
```

1. 두 도구를 모두 볼 수 있는 앱이 `tools/list`로 이름을 확인합니다. 그림은 목록을 준비하는 과정과 인증 단계를 생략했습니다.
2. 앱이 `tools/call`에서 `seoul_stock`을 지정합니다. 게이트웨이는 `/seoul`을 고르고 도구 이름을 `lookup_inventory`로 되돌립니다. 상품 코드는 그대로입니다.
3. 서울 창고가 수량 7을 돌려줍니다. 부산 창고의 수량을 더하거나 다섯 개를 예약하는 동작은 없습니다.

## 4. 기능 한눈에

| 확인할 질문 | 프로젝트 1.40.0에서 읽을 곳 |
| --- | --- |
| 가상 서버를 만들 때 어떤 값을 보낼까요? | [생성 요청 형식](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/registry/schemas/virtual_server_models.py#L301-L343)에서 `path`와 `tool_mappings`를 찾습니다. |
| 등록한 이름이 겹치면 어떻게 될까요? | [서비스의 이름 검사](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/registry/services/virtual_server_service.py#L592-L622)는 별칭이 있으면 별칭을, 없으면 원래 이름을 비교합니다. |
| 앱이 부른 이름은 어디서 바뀔까요? | [가상 서버 라우터](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docker/lua/virtual_router.lua#L2170-L2264)에서 `params.name`을 읽고 `proxied_params.name`에 원래 이름을 넣는 부분을 찾습니다. |

[가상 서버 생성](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/registry/services/virtual_server_service.py#L243-L287)과 호출은 별개입니다. 프로젝트는 등록된 서버에 해당 도구가 있는지 검사하고, 새 가상 서버를 비활성 상태로 만듭니다. 아래 예제는 두 창고가 준비되어 있고 호출이 허용된 상황을 가정합니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　이름이 같은 두 도구의 별칭 → 선택된 창고와 반환된 재고

1. **Skydive에 요청** “이 실습에서 ‘이름이 같은 두 도구의 별칭’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 00-1. 두 별칭을 빼면 어느 창고가 남을까요?’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `duplicate name: lookup_inventory`인지 확인하세요. “**선택된 창고와 반환된 재고**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** 두 창고 모두 별칭을 붙여야 할까요?

실행기 계획 · 출력 대조 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[저장소를 내려받은 뒤](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 실행합니다. Python 3.9 이상이면 됩니다. Windows에서는 `python3` 대신 `py -3`을 사용해도 됩니다. [실습 코드](../labs/inventory.py)의 출력은 경로를 읽기 쉽게 요약한 것입니다.

### LAB 00-1. 두 별칭을 빼면 어느 창고가 남을까요?

먼저 설정 파일을 고치지 않고 메모리에서만 별칭을 지워 봅니다. 이 명령은 이름이 겹쳐 **실패하는 것이 정상**입니다.

<!-- lab: expect-fail -->
```bash
python3 ai-agents/mcp-gateway-registry/labs/inventory.py --without-aliases
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
duplicate name: lookup_inventory
```

두 번째 창고가 첫 번째 창고를 덮어쓰면 설정 순서에 따라 답이 달라집니다. 그래서 이름이 겹치는 순간 표 만들기를 중단합니다.

### LAB 00-2. 앱에 보이는 이름 확인하기

이번에는 두 별칭을 그대로 읽습니다. 연결할 주소와 도구 이름이 각각 몇 개인지 세어 보세요.

```bash
python3 ai-agents/mcp-gateway-registry/labs/inventory.py
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
endpoint=/virtual/inventory/mcp
tools/list: seoul_stock, busan_stock
```

주소는 하나이고 이름은 둘입니다. 목록에는 아직 상품 수도, 어느 창고에 재고가 더 많은지도 나오지 않습니다.

### LAB 00-3. 같은 상품을 두 창고에 물어보기

상품은 `widget-a`로 고정합니다. 두 명령에서 바뀌는 값은 별칭 하나입니다.

```bash
python3 ai-agents/mcp-gateway-registry/labs/inventory.py --call seoul_stock
python3 ai-agents/mcp-gateway-registry/labs/inventory.py --call busan_stock
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
tools/call: seoul_stock -> /seoul lookup_inventory sku=widget-a quantity=7
tools/call: busan_stock -> /busan lookup_inventory sku=widget-a quantity=2
```

서울의 7개는 요청한 5개보다 많고 부산의 2개는 부족합니다. 두 줄에서 `lookup_inventory`와 상품 코드가 같아도 경로가 다르면 수량이 달라집니다. 서울에서 다섯 개를 **지금 예약할 수 있는지**는 예약 요청의 결과까지 봐야 합니다.

**확인해 보기** · 두 창고가 모두 7개를 돌려준다면 수량만 비교해서는 연결이 바뀌었는지 알 수 없습니다. [단위 테스트](../labs/test_inventory.py)에서 별칭별 경로를 따로 검사하는 이유입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 창고 2곳과 상품 1개 | 재고를 메모리에 고정했습니다. | 실시간 재고와 동시 주문은 별도로 검증하세요. |
| 이름과 경로만 확인 | 실제 인증, 통신, 권한 확인을 생략했습니다. | 실제 환경에서는 [가상 서버와 백엔드의 호출 권한](https://github.com/agentic-community/mcp-gateway-registry/blob/1.40.0/docs/design/virtual-mcp-server.md#7-access-control)을 모두 확인하세요. |
| 별칭은 사람이 정함 | `seoul_stock`이라는 문자열만으로 실제 창고를 알 수 없습니다. | 배포 전에 창고별로 알려진 수량과 선택된 경로를 함께 대조하세요. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `duplicate name` | 최종 이름 두 개가 같습니다. | `--without-aliases`를 빼고 설정의 별칭 두 개를 비교합니다. |
| `unknown name: lookup_inventory` | 앱이 원래 이름을 사용했습니다. | 인자 없이 실행해서 나온 별칭을 `--call` 뒤에 씁니다. |
| 서울을 골랐는데 2개로 나옵니다. | 별칭과 창고 경로가 뒤바뀌었을 수 있습니다. | 출력에서 `seoul_stock` 바로 뒤가 `/seoul`인지 확인합니다. |

## 확인 문제

<details>
<summary>두 창고 모두 별칭을 붙여야 할까요?</summary>
<p>한쪽에만 붙여도 최종 이름 두 개가 서로 다르면 됩니다. 여기서는 어느 창고인지 바로 읽을 수 있도록 둘 다 붙였습니다.</p>
</details>

<details>
<summary>한 번의 호출에서 서울과 부산의 재고 합계 9개를 얻을 수 있을까요?</summary>
<p>이 설정에서 별칭 하나는 창고 한 곳만 가리킵니다. 합계를 구하려면 두 곳을 각각 조회해 더하거나 합산 전용 도구를 따로 만들어야 합니다.</p>
</details>

<details>
<summary>서울과 부산의 재고가 모두 7개라면 무엇을 검사해야 할까요?</summary>
<p>수량만 확인하는 테스트는 경로가 바뀌어도 통과합니다. 별칭별로 선택된 서버 경로와 원래 도구 이름도 검사해야 합니다.</p>
</details>

[로컬 검증 기록](../labs/validation.md) · [실제 서버 등록과 권한 확인](../backend-onboarding.md) · [← MCP 첫 호출](../../mcp/lessons/00-overview-first-call.md) · [과정 안내](../README.md) · [도구 호출 권한 →](../../mcp/lessons/04-authorization-trust.md)
