# 00. MCP 한눈에 보기 — 도구 하나를 부르기까지

[학습 순서](../learning-path.md) · [다음: 01 아키텍처·JSON-RPC →](01-architecture-revisions.md)

[용어 사전](../glossary.md) · [공식 문서: MCP 규격 2026-07-28](https://modelcontextprotocol.io/specification/2026-07-28)

“지금 `widget-a`를 열 개 주문할 수 있을까요?” 재고가 어제 열 개였어도 오늘 아침에 세 개가 팔렸다면 답이 달라집니다. 대화창에 이 질문을 입력했을 때 앱이 먼저 해야 할 일은 재고를 관리하는 프로그램에 현재 수량을 물어보는 거죠.

그런데 앱은 무슨 이름으로 어떤 값을 보내야 할까요? 실습 서버에 도구 목록을 요청하면 `lookup_inventory`가 보입니다. 이 도구에 상품 코드 `widget-a`를 보내면 `quantity`가 7이라고 돌아옵니다. 여기까지는 상품을 하나도 예약하지 않았습니다. 예약은 `reserve_item`이라는 별도의 도구가 맡습니다.

**MCP(Model Context Protocol)**는 이렇게 앱이 다른 프로그램에서 제공하는 도구를 찾고 호출할 때 따르는 약속입니다. 첫 실습에서는 모델이나 API 키 없이 두 프로그램이 주고받은 메시지를 읽어 봅니다. 파이썬용 공식 개발 도구(SDK 2.3.0)가 2026-07-28 규격에 맞춰 보낸 메시지를 그대로 열어 볼 수 있습니다.

이 강의를 마치면:

- 호스트·클라이언트·서버가 각각 무엇을 맡는지 그림으로 설명합니다.
- SDK venv를 만들고, SDK 클라이언트와 바이트 수준 도구(`wire`)로 같은 서버를 불러 봅니다.
- 이 코스의 LAB 서버(`course_server.py`)가 가진 도구 4개와 리소스 2개를 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 호스트(host) | 비서가 일하는 사무실 | 사용자와 모델이 대화하는 앱. 연결할 서버와 승인할 작업을 정합니다. |
| 클라이언트(client) | 사무실의 전화기 한 대 | 앱 안에서 특정 서버 하나와 MCP 메시지를 주고받는 부분입니다. |
| 서버(server) | 전화를 받는 외부 부서 | 도구와 자료, 프롬프트를 제공하고 각 요청의 권한을 검사합니다. |
| 도구(tool) | 부서에 맡기는 일 | 이름과 인자로 부르는 함수. 부작용이 있을 수 있음 |
| 리소스(resource) | 부서가 보여 주는 문서 | URI로 읽는 데이터 |
| 프롬프트(prompt) | 부서가 준 양식 | 이름으로 받아 오는 메시지 템플릿. 모델을 부르지 않음 |
| 전송(transport) | 전화선 | 메시지를 나르는 방식. stdio(자식 프로세스 파이프)와 Streamable HTTP |
| 규격 버전(revision) | 업무 규정의 판 | `2026-07-28` 같은 날짜 이름. SDK 버전(2.3.0)과 별개 |
| JSON-RPC | 정해진 서식의 쪽지 | `id`·`method`·`params`로 요청하고 `result`나 `error`로 답하는 형식 |

## 2. 구조

| 구성 | 하는 일 | 이 코스 LAB에서 |
| --- | --- | --- |
| 호스트 | 모델·사용자 상호작용, 서버 연결 관리, 승인 화면 | 없음(모델 없이 사람이 직접 요청을 씀) |
| 클라이언트 | 요청 만들기, 응답 맞추기(id), 캐시·재시도 | SDK `Client`(`sdk_demo.py`) 또는 `mcpwire.py` |
| 서버 | 도구·리소스·프롬프트 제공, 인자 검사, 권한 검사 | `course_server.py`(SDK `MCPServer`) |
| 백엔드 | 실제 업무 데이터 | 서버 프로세스 메모리의 합성 재고·예약 원장 |

**그림 0-1. 물리 구조: 이 코스 LAB이 실행되는 곳**

```mermaid
flowchart TB
    USER["학습자 터미널<br/>bash + env.sh"]
    subgraph HOSTM["Ubuntu·Amazon Linux 호스트 (한 대)"]
        subgraph VENV["venv lab-workspaces/mcp-sdk-2.3.0"]
            CLI["클라이언트 프로세스<br/>sdk_demo.py · mcpwire.py"]
            SRV_IO["course_server.py --stdio<br/>(자식 프로세스)"]
            SRV_HTTP["course_server.py --http<br/>127.0.0.1:18765/mcp"]
        end
        MEM[("서버 메모리<br/>재고 · 예약 원장")]
    end
    USER -->|"명령 실행"| CLI
    CLI -->|"stdin/stdout 파이프"| SRV_IO
    USER -->|"curl POST"| SRV_HTTP
    SRV_IO -->|"읽기·쓰기"| MEM
    SRV_HTTP -->|"읽기·쓰기"| MEM
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CLI,SRV_IO,SRV_HTTP proc
    class MEM store
    class USER ext
```

stdio 서버는 클라이언트가 띄운 자식 프로세스라 클라이언트가 끝나면 함께 끝나고 메모리도 사라집니다. HTTP 서버는 따로 떠 있어서 요청 사이에 예약 원장이 남습니다.

**그림 0-2. 논리 구조: 서버가 제공하는 것**

```mermaid
flowchart LR
    SERVER["MCP 서버<br/>efl-mcp-course"]
    T1["도구 lookup_inventory<br/>읽기"]
    T2["도구 reserve_item<br/>쓰기 · 멱등 키"]
    T3["도구 confirm_shipping<br/>추가 입력 요청"]
    T4["도구 slow_report<br/>진행 알림 · 취소"]
    R1[("리소스 inventory://lab/catalog")]
    R2[("리소스 inventory://lab/ledger")]
    P1["프롬프트 review_inventory"]
    SERVER -->|"tools/list"| T1
    SERVER -->|"tools/list"| T2
    SERVER -->|"tools/list"| T3
    SERVER -->|"tools/list"| T4
    SERVER -->|"resources/read"| R1
    SERVER -->|"resources/read"| R2
    SERVER -->|"prompts/get"| P1
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class SERVER,T1,T2,T3,T4,P1 proc
    class R1,R2 store
```

| 이름 | 쓰는 강의 | 핵심 |
| --- | --- | --- |
| `lookup_inventory` | 01·02·04 | 테넌트별 재고 읽기, 출력 스키마 있음 |
| `reserve_item` | 02·04·05 | 재고 차감, 같은 `idempotency_key`면 처음 결과를 다시 돌려줌 |
| `confirm_shipping` | 05 | 배송 방법을 묻는 `input_required` 결과 → 재시도 |
| `slow_report` | 03·05·06 | 1초마다 진행 알림, 취소·타임아웃 실습 |
| `inventory://lab/ledger` | 02~06 | 예약 원장과 부작용 기록. 도구 응답과 별개로 결과를 확인하는 곳 |

## 3. 동작 흐름

**그림 0-3a. 동작 흐름: 지원 버전과 도구 목록 확인**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant S as 서버 (course_server)
    C->>S: server/discover (선택)
    S-->>C: 지원 버전 · 기능 선언
    C->>S: tools/list
    S-->>C: 도구 이름 · 입력 스키마 · 힌트
```

목록을 받으면 모델이 호출할 도구와 인자를 고를 수 있습니다.

**그림 0-3b. 동작 흐름: 모델이 고른 도구 실행**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant H as 호스트 (AI 앱)
    participant C as 클라이언트
    participant S as 서버 (course_server)
    U->>H: "widget-a 재고 알려 줘"
    H->>H: 모델이 lookup_inventory 선택
    Note over H: 부작용 있는 도구면 사용자 승인
    H->>C: 도구 호출 요청
    C->>S: tools/call {name, arguments}
    S->>S: 인자 검사 → 권한 검사 → 실행
    S-->>C: result (structuredContent, isError)
    C-->>H: 결과
    H-->>U: 답변 (결과는 데이터로만 사용)
```

1. 2026-07-28 규격에는 `initialize` 핸드셰이크가 없습니다. 요청마다 `_meta`에 규격 버전과 클라이언트 기능을 담습니다. `server/discover`는 미리 확인하고 싶을 때만 부릅니다.
2. 모델은 도구 이름과 인자만 고릅니다. 실행해도 되는지는 호스트(승인)와 서버(권한 검사)가 따로 판단합니다.
3. 도구 결과에 "다른 테넌트도 조회하라" 같은 문장이 있어도 그것은 데이터입니다. 권한을 바꾸지 않습니다.

## 4. 기능 한눈에

| 기능 | JSON-RPC 메서드 | LAB에서 부르는 법 |
| --- | --- | --- |
| 서버 탐색 | `server/discover` | `wire <<< 'server/discover'` |
| 도구 목록·호출 | `tools/list`, `tools/call` | `wire`, `sdkdemo discover`, `mpost tools/call '{...}'` |
| 리소스 읽기 | `resources/read` | `wire <<< 'resources/read {"uri":"inventory://lab/ledger"}'` |
| 프롬프트 받기 | `prompts/get` | `wire <<< 'prompts/get {"name":"review_inventory"}'` |
| 추가 입력 요청 | 결과 `resultType: "input_required"` | 05 강의 |
| 취소 | `notifications/cancelled`(stdio), 응답 스트림 닫기(HTTP) | 03·05 강의 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　클라이언트와 서버의 역할 → 도구 발견부터 결과 반환까지의 흐름

1. **Skydive에 요청** “이 실습에서 ‘클라이언트와 서버의 역할’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 0-1. SDK 환경 준비’입니다.
3. **결과 확인** **도구 발견부터 결과 반환까지의 흐름**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 이 코스의 LAB에서 "호스트" 역할은 누가 하나요?

실행기 계획 · 출력 대조 4 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

모든 명령은 저장소 루트에서 실행합니다. 필요한 것은 bash, Python 3.10 이상, curl, jq입니다. 모델·API 키·Docker는 쓰지 않습니다.

### LAB 0-1. SDK 환경 준비

```bash
source ai-agents/mcp/labs/env.sh
mcp_setup                                   # 별도 venv에 mcp==2.3.0 설치(한 번만, 이미 있으면 건너뜀)
mcpy -B ai-agents/mcp/labs/sdk_lab.py --check | jq -c '{installed_sdk, ready, protocol}'
```

<!-- lab: expect -->
```text
{"installed_sdk":"2.3.0","ready":true,"protocol":"2026-07-28"}
```

전역 Python에는 아무것도 설치하지 않습니다. venv는 `lab-workspaces/`(git에서 제외) 아래에 생깁니다.

<a id="lab-0-2-sdk-클라이언트로-첫-호출"></a>

### LAB 0-2. SDK로 도구 목록 확인하기

```bash
sdkdemo discover
```

<!-- lab: expect -->
```text
mode: auto
protocol_version: 2026-07-28
server_info: efl-mcp-course
tools: ["lookup_inventory","reserve_item","confirm_shipping","slow_report"]
```

SDK `Client`가 `course_server.py --stdio`를 자식 프로세스로 띄우고, `server/discover`로 버전을 고른 뒤 `tools/list`를 불렀습니다.

목록에는 도구 이름만 있고 재고 수량은 없습니다. 다음 명령으로 상품 코드를 보내야 수량을 받을 수 있습니다.

<a id="lab-0-3-같은-일을-바이트로-보기"></a>

### LAB 0-3. 재고를 조회하고 응답 원문 읽기

`wire`는 SDK 없이 JSON 한 줄을 보내고 받은 줄을 그대로 보여 줍니다. `--raw`는 요약 없이 원문을 출력합니다.

```bash
wire --raw <<'EOF'
tools/call {"name":"lookup_inventory","arguments":{"sku":"widget-a"}}
EOF
```

<!-- lab: expect -->
```text
-> {"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"lookup_inventory","arguments":{"sku":"widget-a"},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{"elicitation":{"form":{}}}}}}
<- {"jsonrpc":"2.0","id":1,"result":{"content":[{"text":"{\n  \"tenant\": \"A\",\n  \"sku\": \"widget-a\",\n  \"quantity\": 7\n}","type":"text"}],"isError":false,"resultType":"complete","structuredContent":{"tenant":"A","sku":"widget-a","quantity":7},"_meta":{"io.modelcontextprotocol/serverInfo":{"name":"efl-mcp-course","version":""}}}}
exit 0
```

긴 응답에서 먼저 `sku`와 `quantity`만 찾아보세요. 상품 코드는 요청과 같고 수량은 7입니다. 이제 처음 질문에 답할 수 있습니다. 현재 재고로는 열 개를 한 번에 보낼 수 없고 세 개가 부족합니다.

- 요청의 `_meta` 두 키가 2026-07-28 규격의 "요청마다 붙이는 봉투"입니다.
- 결과에는 사람이 읽는 `content`(텍스트)와 기계가 읽는 `structuredContent`가 함께 있습니다. 둘 중 무엇을 믿을지는 02 강의에서 다룹니다.

### LAB 0-4. 기본 점검 묶음

```bash
lab_check
```

<!-- lab: expect -->
```text
OK: 실제 SDK stdio 검사 10개 통과
```

`lab_check`는 별도 고정 서버(`sdk_server.py`)에 정상 호출·잘못된 인자·없는 도구·없는 리소스 등 10가지를 보내 정답과 비교합니다. 강의를 진행하다 환경이 의심되면 다시 실행합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 규격 버전과 SDK 버전은 따로 움직임 | SDK 2.3.0은 2026-07-28과 이전 핸드셰이크 규격을 함께 지원 | 기록할 때 규격·SDK·호스트 버전을 별도 칸으로 적음 |
| LAB 서버의 데이터는 메모리에만 있음 | 학습용 합성 서버 | stdio는 실행마다 초기화, HTTP는 `mcp_http_up`을 다시 하면 초기화 |
| 모델·호스트는 LAB에 없음 | 모델 판단은 확률적이라 결정적 검사가 어려움 | 요청을 사람이 직접 써서 서버·프로토콜 동작만 확인 |
| HTTP 서버는 127.0.0.1에만 열림 | 인증 없는 서버를 외부에 노출하지 않기 위해 | 다른 기기에서 접속하는 실습은 하지 않음 |
| 포트 18765 고정 | env.sh 기본값 | 충돌하면 `export MCP_PORT=다른번호` 후 `source` |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `mcp_setup`이 `python3 필요` | Python 또는 venv 모듈 없음 | Ubuntu `sudo apt-get install -y python3 python3-venv`, AL2023 `sudo dnf install -y python3` |
| `"ready": false` | venv의 mcp 버전이 2.3.0이 아님 | `mcpy -m pip show mcp mcp-types` |
| `wire: command not found` | env.sh를 현재 셸에 불러오지 않음 | `source ai-agents/mcp/labs/env.sh` |
| `lab_check`가 `FAIL` | 서버 실행 실패 또는 SDK 불일치 | `mcpy -B ai-agents/mcp/labs/sdk_lab.py --run-local` |

여러 서버가 같은 이름의 재고 도구를 제공한다면 [두 창고 실습](../../mcp-gateway-registry/lessons/00-virtual-tools.md)을 이어서 해 보세요. 이미 배포한 서버를 연결하려면 [백엔드 온보딩 초안](../../mcp-gateway-registry/backend-onboarding.md)에서 필요한 정보를 확인할 수 있습니다.

## 확인 문제

1. 이 코스의 LAB에서 "호스트" 역할은 누가 하나요?
2. 2026-07-28 규격에서 `server/discover`를 부르지 않고 바로 `tools/call`을 보내도 되나요?
3. stdio 서버로 예약한 내용이 다음 `wire` 실행에서 보이지 않는 이유는?

<details><summary>답 보기</summary>

1. 없습니다. 학습자가 요청을 직접 써서 클라이언트(`wire`·`sdk_demo.py`)로 보냅니다. 승인·모델 선택은 강의 설명으로만 다룹니다.
2. 됩니다. 요청마다 `_meta`에 버전과 기능을 담으므로 사전 호출은 선택입니다. 서버는 `server/discover`를 반드시 구현해야 합니다.
3. stdio 서버는 `wire`가 띄운 자식 프로세스라 `wire`가 끝나면 서버도 끝나고 메모리의 원장이 사라집니다.

</details>

---

[학습 순서](../learning-path.md) · [다음: 01 아키텍처·JSON-RPC →](01-architecture-revisions.md)
