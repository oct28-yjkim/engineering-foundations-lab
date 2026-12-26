# 03. 전송 딥다이브 — stdio 파이프와 Streamable HTTP

[← 02 도구·리소스 계약](02-contracts-context-cache.md) · [학습 순서](../learning-path.md) · [다음: 04 인가·신뢰 경계 →](04-authorization-trust.md)

[용어 사전](../glossary.md#전송) · [공식 문서: stdio](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/stdio) · [Streamable HTTP](https://modelcontextprotocol.io/specification/2026-07-28/basic/transports/streamable-http)

서버가 출력한 로그 한 줄이 왜 도구 호출을 망칠까요? stdio에서는 표준 출력의 각 줄을 JSON 메시지로 읽으므로 로그는 표준 오류로 보냅니다. Streamable HTTP에서는 POST 한 건에 요청 하나를 담고, 헤더와 본문이 일치하는지 확인합니다.

이 강의를 마치면:

- 메시지 하나가 여러 조각으로 오거나, JSON이 아닌 줄이 섞일 때 서버·SDK가 어떻게 하는지 확인합니다.
- curl로 HTTP 요청을 직접 만들어 헤더 누락·불일치·Origin·Accept가 각각 어떤 상태 코드가 되는지 봅니다.
- SSE로 진행 알림을 받고, 응답 스트림을 끊으면 서버 작업도 취소되는 것을 원장으로 확인합니다.

<a id="mc05"></a>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| stdio | 두 사람 사이의 전용 관 | 클라이언트가 실행한 서버의 표준 입력과 표준 출력으로 메시지를 주고받는 방식입니다. |
| 프레이밍(framing) | 편지 봉투 경계 | 바이트 흐름에서 메시지 하나의 끝을 찾는 규칙. stdio는 줄바꿈(`\n`) |
| stdout 오염 | 관에 다른 물건이 섞임 | 서버가 stdout에 JSON-RPC가 아닌 글을 씀 |
| EOF | 관이 닫힘 | 클라이언트가 stdin을 닫음. stdio 서버의 종료 신호 |
| Streamable HTTP | 창구 하나짜리 우체국 | 단일 엔드포인트(`/mcp`)에 POST, 응답은 JSON 또는 SSE |
| SSE(Server-Sent Events) | 진행 상황을 계속 알려 주는 방송 | `text/event-stream` 응답. 진행 알림 뒤에 최종 결과 |
| MCP 헤더 | 봉투 겉면 표기 | `MCP-Protocol-Version`, `Mcp-Method`, `Mcp-Name`(도구·리소스·프롬프트 이름) |
| Origin 검사 | 방문객 출신 확인 | 브라우저가 붙이는 `Origin`이 허용 목록에 있는지. DNS 리바인딩 방어 |

## 2. 구조

| 구성 | stdio | Streamable HTTP |
| --- | --- | --- |
| 서버 수명 | 클라이언트가 띄우고, stdin을 닫으면 끝 | 따로 떠 있는 프로세스 |
| 연결 단위 | 프로세스 하나 = 연결 하나 | 요청 하나 = POST 하나(2026-07-28) |
| 메시지 경계 | 줄바꿈 | HTTP 본문 하나(JSON) 또는 SSE 이벤트 |
| 로그 출력 | stderr만 | 서버 로그 파일·표준 출력 자유 |
| 인증 | 프로세스를 띄운 사용자 권한(OAuth 아님) | `Authorization: Bearer`(04 강의) |
| 취소 | `notifications/cancelled` 알림 | 응답 스트림 닫기 |

**그림 3-1. 물리 구조: stdio 파이프 세 개**

```mermaid
flowchart TB
    subgraph HOSTM["호스트 한 대 · 같은 사용자 권한"]
        CLIP["클라이언트 프로세스<br/>mcpwire.py · SDK Client"]
        SRVP["서버 자식 프로세스<br/>course_server.py --stdio"]
        ERR[("stderr<br/>로그 · 경고")]
    end
    CLIP -->|"stdin: JSON 한 줄씩"| SRVP
    SRVP -->|"stdout: JSON 한 줄씩 (프로토콜 전용)"| CLIP
    SRVP -->|"일반 로그"| ERR
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CLIP,SRVP proc
    class ERR store
```

**그림 3-2. 물리 구조: Streamable HTTP 서버와 보안 검사 위치**

```mermaid
flowchart TB
    CURL["curl · SDK Client<br/>(같은 호스트)"]
    BROWSER["브라우저 페이지<br/>Origin: http://evil.example"]
    subgraph HOSTM["호스트 127.0.0.1"]
        subgraph PROC["course_server.py --http 18765 (uvicorn)"]
            SEC["전송 보안 검사<br/>Host · Origin"]
            ROUTE["MCP-Protocol-Version 확인<br/>2026-07-28 경로 / 옛 세션 경로"]
            HDR["헤더-본문 일치 검사<br/>Mcp-Method · Mcp-Name"]
            DISP["디스패처 · 도구 핸들러"]
        end
    end
    CURL -->|"POST /mcp"| SEC
    BROWSER -->|"POST /mcp"| SEC
    SEC -->|"통과"| ROUTE
    ROUTE -->|"2026-07-28"| HDR
    HDR -->|"일치"| DISP
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class DISP proc
    class SEC,ROUTE,HDR ctrl
    class CURL,BROWSER ext
```

<a id="mc06"></a>

**그림 3-3. 논리 구조: HTTP 요청이 거절되는 층**

```mermaid
flowchart LR
    REQ["POST /mcp"]
    L1["전송 보안<br/>403 Invalid Origin"]
    L2["Accept 협상<br/>406 Not Acceptable"]
    L3["버전 헤더 없음<br/>옛 세션 경로 → 400 Missing session ID"]
    L4["헤더-본문 불일치<br/>400 + -32020"]
    L5["JSON-RPC 처리<br/>200 + result 또는 error"]
    REQ -->|"1"| L1
    L1 -->|"2"| L2
    L2 -->|"3"| L3
    L3 -->|"4"| L4
    L4 -->|"5"| L5
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class L1,L2,L3,L4 ctrl
    class REQ,L5 proc
```

## 3. 동작 흐름

### 3-1. stdio 수명

**그림 3-4. 동작 흐름: stdio 서버의 시작과 끝**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant S as 서버 (자식 프로세스)
    C->>S: 프로세스 실행 (고정 경로 · 최소 환경 변수)
    C->>S: stdin: {"id":1,...}\n
    S-->>C: stdout: {"id":1,"result":...}\n
    C->>S: stdin: {"id":2,...}\n (처리 중)
    C->>S: stdin 닫기 (EOF)
    Note over S: 처리 중이던 #2는 응답 없이 끝날 수 있음
    S-->>C: 프로세스 종료 (exit 0)
```

### 3-2. HTTP 요청 하나

**그림 3-5. 동작 흐름: JSON 응답과 SSE 응답**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant S as HTTP 서버
    participant H as 핸들러
    C->>S: POST /mcp (MCP 헤더 3개 + Accept: json, event-stream)
    S->>H: 실행
    alt 알림 없이 바로 끝남
        H-->>S: 결과
        S-->>C: 200 application/json
    else 진행 알림을 보냄
        H-->>S: notifications/progress
        S-->>C: 200 text/event-stream (event: message)
        H-->>S: 결과
        S-->>C: 마지막 이벤트 = 응답, 스트림 닫힘
    end
    Note over C,S: 클라이언트가 스트림을 닫으면 핸들러 취소
```

2026-07-28에는 GET 스트림·세션·SSE 재개(`Last-Event-ID`)가 없습니다. 스트림이 끊기면 그 요청은 잃은 것이고, 다시 보내려면 **새 id로 새 요청**을 보냅니다. 부작용이 있는 도구라면 05 강의의 멱등 키가 필요합니다.

## 4. 기능 한눈에

| 기능 | 방법 | LAB |
| --- | --- | --- |
| stdio 서버 실행 | 절대 경로·고정 인자·필요한 환경 변수만 | `wire`(기본 서버), `sdkdemo` |
| HTTP 서버 실행 | `MCPServer.run(transport="streamable-http", host="127.0.0.1")` | `mcp_http_up` |
| 요청 본문 만들기 | JSON-RPC + `_meta` | `mbody tools/list` |
| HTTP 요청 | curl + MCP 헤더 | `mpost METHOD PARAMS` |
| 진행 알림 | `_meta.progressToken` + `Accept: text/event-stream` | LAB 3-6 |
| 도구 인자를 헤더로 | 스키마의 `x-mcp-header` → `Mcp-Param-*` 헤더 | 프록시 라우팅용, 이 LAB 서버는 쓰지 않음 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　전송 방식과 세션 상태 → 요청과 응답이 연결되는 경로

1. **Skydive에 요청** “이 실습에서 ‘전송 방식과 세션 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 3-1. 줄바꿈이 메시지 경계다’입니다.
3. **결과 확인** **요청과 응답이 연결되는 경로**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** stdio에서 read()로 받은 바이트 덩어리를 바로 json.loads() 하면 어떤 문제가 생기나요?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-agents/mcp/labs/env.sh
```

### LAB 3-1. 줄바꿈이 메시지 경계다

`bytes`는 줄바꿈 없이 바이트를 그대로 씁니다. 한 메시지를 두 번에 나눠 보내고, JSON이 아닌 줄과 한 줄에 두 메시지를 붙인 것도 보냅니다.

```bash
wire <<'EOF'
bytes {"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"lookup_
sleep 1
bytes inventory","arguments":{"sku":"widget-a"},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}\n
wait 1
bytes not json at all\n
bytes {"jsonrpc":"2.0","id":4,"method":"tools/list"}{"jsonrpc":"2.0","id":5,"method":"tools/list"}\n
wait 4 2
server/discover
EOF
```

<!-- lab: expect -->
```text
<- #1 ok {"tenant":"A","sku":"widget-a","quantity":7}
-> bytes not json at all\n
-> bytes {"jsonrpc":"2.0","id":4,"method":"tools/list"}{"jsonrpc":"2.0","id":5,"method":"tools/list"}\n
<- (#4 2초 동안 응답 없음)
-> #1 server/discover
<- #1 ok supportedVersions=['2026-07-28'] capabilities=['prompts', 'resources', 'tools'] ttlMs=0 cacheScope=private
exit 0
```

- 1초 간격으로 나눠 보낸 조각도 줄바꿈이 올 때까지 모아서 메시지 하나로 처리했습니다. `read()` 한 번 = 메시지 하나가 아닙니다.
- JSON이 아닌 줄과 한 줄에 붙은 두 메시지는 **오류 응답 없이 버려졌습니다**(SDK 2.3.0). 클라이언트는 타임아웃으로만 알 수 있습니다. 연결 자체는 살아 있어 다음 요청은 성공합니다.

### LAB 3-2. stdout을 더럽히는 서버

`--noisy` 서버는 시작할 때 stdout에 일반 글 한 줄을 씁니다.

```bash
wire --with=--noisy <<< 'tools/call {"name":"lookup_inventory","arguments":{"sku":"widget-b"}}'
sdkdemo noisy
```

<!-- lab: expect -->
```text
<- (JSON 아님) course_server starting (이 줄은 stdout을 오염시킵니다)
<- #1 ok {"tenant":"A","sku":"widget-b","quantity":0}
exit 0
결과: {"tenant":"A","sku":"widget-a","quantity":7}
SDK 로그(ERROR): Failed to parse JSONRPC message from server | Invalid JSON: expected value at line 1 column 1
```

SDK 2.3.0 `Client`는 그 줄을 오류로 기록하고 건너뛰어 호출은 성공했습니다. 다른 클라이언트는 연결을 끊을 수 있고, 로그 줄이 JSON처럼 생겼다면 엉뚱한 응답으로 해석될 수도 있습니다. 서버 로그는 반드시 stderr로 보냅니다.

### LAB 3-3. EOF는 종료 신호다

3초 걸리는 작업을 보낸 뒤 기다리지 않고 스크립트를 끝냅니다(= stdin을 닫음).

```bash
time wire <<< 'nowait tools/call {"name":"slow_report","arguments":{"seconds":3}}'
```

<!-- lab: expect -->
```text
-> #1 tools/call {"name":"slow_report","arguments":{"seconds":3}}
exit 0
```

응답이 오지 않았고 서버는 3초를 채우지 않고 바로 끝났습니다(`time`의 `real`이 3초보다 짧음). 클라이언트가 종료하면 처리 중인 요청도 사라집니다. 반대로 서버가 EOF를 무시하면 고아 프로세스가 남습니다(06 강의에서 남은 프로세스 확인).

### LAB 3-4. HTTP 서버와 요청 한 번

```bash
mcp_http_up
curl --noproxy '*' -s -i "$MCP_URL" \
  -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' \
  -H 'MCP-Protocol-Version: 2026-07-28' \
  -H 'Mcp-Method: tools/call' \
  -H 'Mcp-Name: lookup_inventory' \
  -d "$(mbody tools/call '{"name":"lookup_inventory","arguments":{"sku":"widget-a"}}')" | sed -n '1p;/^content-type/p;$p'
```

<!-- lab: expect -->
```text
HTTP 서버 준비: http://127.0.0.1:18765/mcp
HTTP/1.1 200 OK
content-type: application/json
"structuredContent":{"tenant":"A","sku":"widget-a","quantity":7}
```

이후에는 같은 요청을 `mpost`로 짧게 씁니다. `mpost`는 `Mcp-Method`·`Mcp-Name` 헤더를 본문에서 꺼내 붙이고, 상태 줄과 본문(JSON 또는 SSE `data:` 줄)을 보여 줍니다.

```bash
mpost tools/call '{"name":"lookup_inventory","arguments":{"sku":"widget-b"}}'
```

<!-- lab: expect -->
```text
HTTP/1.1 200 OK | application/json
{"jsonrpc":"2.0","id":1,"result":{"isError":false,"resultType":"complete","structuredContent":{"tenant":"A","sku":"widget-b","quantity":0}}}
```

### LAB 3-5. 헤더가 틀리면

```bash
mpost -v none tools/list                       # 버전 헤더 없음
mpost -n reserve_item tools/call '{"name":"lookup_inventory","arguments":{"sku":"widget-a"}}'   # 이름 불일치
mpost -a 'application/json' tools/list         # SSE를 받을 수 없다고 선언
mpost -o 'http://evil.example' tools/list      # 다른 사이트에서 온 브라우저 요청
mpost -o 'http://127.0.0.1:18765' tools/list | head -1
```

<!-- lab: expect -->
```text
HTTP/1.1 400 Bad Request | application/json
{"jsonrpc":"2.0","id":null,"error":{"code":-32600,"message":"Bad Request: Missing session ID"}}
HTTP/1.1 400 Bad Request | application/json
{"jsonrpc":"2.0","id":1,"error":{"code":-32020,"message":"mcp-name header does not match the request body's 'name' parameter"}}
HTTP/1.1 406 Not Acceptable
...
HTTP/1.1 403 Forbidden
Invalid Origin header
HTTP/1.1 200 OK | application/json
```

| 요청 | 결과 | 뜻 |
| --- | --- | --- |
| 버전 헤더 없음 | 400 `Missing session ID` | 서버가 옛 세션 방식(2025-11-25) 경로로 보냄. 헤더가 세대를 가르는 열쇠 |
| `Mcp-Name` 불일치 | 400 + `-32020` | 프록시가 헤더로 허용한 이름과 서버가 실행할 이름이 달라지는 것을 막음 |
| `Accept`에 SSE 없음 | 406 | 2026-07-28 클라이언트는 JSON과 SSE를 모두 받을 수 있어야 함 |
| 다른 Origin | 403 | 127.0.0.1에 띄운 서버는 기본으로 로컬 Origin만 허용(DNS 리바인딩 방어) |

Origin 검사는 인증이 아닙니다. curl처럼 Origin을 안 붙이는 클라이언트는 그대로 통과합니다.

### LAB 3-6. SSE 진행 알림과 스트림 끊기

```bash
mpost tools/call '{"name":"slow_report","arguments":{"seconds":2},"_meta":{"progressToken":"p1"}}'
# 3초 작업을 1.5초 만에 끊기
curl --noproxy '*' -s -N --max-time 1.5 "$MCP_URL" -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' -H 'MCP-Protocol-Version: 2026-07-28' \
  -H 'Mcp-Method: tools/call' -H 'Mcp-Name: slow_report' \
  -d "$(mbody tools/call '{"name":"slow_report","arguments":{"seconds":3}}')" > /dev/null
echo "curl 종료 코드 $?"
sleep 3
mpost resources/read '{"uri":"inventory://lab/ledger"}' | tail -n 1 | jq -r '.result.contents[0].text'
```

<!-- lab: expect -->
```text
HTTP/1.1 200 OK | text/event-stream
{"jsonrpc":"2.0","method":"notifications/progress","params":{"progressToken":"p1","progress":0,"total":2,"message":"0/2"}}
{"jsonrpc":"2.0","method":"notifications/progress","params":{"progressToken":"p1","progress":1,"total":2,"message":"1/2"}}
{"jsonrpc":"2.0","id":1,"result":{"isError":false,"resultType":"complete","structuredContent":{"seconds":2,"done":true}}}
curl 종료 코드 28
{"tenant":"A","reservations":[],"events":["report 2s done"]}
```

- 진행 알림은 같은 요청의 응답 스트림으로 오고, 마지막 이벤트가 결과입니다.
- 1.5초에 끊은 3초 작업은 원장에 `report 3s done`이 없습니다. HTTP에서는 **스트림을 닫는 것이 취소**입니다.

```bash
mcp_http_down
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| stdout은 프로토콜 전용 | 줄 단위 JSON 프레이밍 | 로그는 stderr. 서버 시작 배너·print 금지 |
| 잘못된 줄은 응답 없이 버려짐(SDK 2.3.0) | 파싱 실패 처리 방식 | 클라이언트에 요청별 타임아웃 |
| stdio는 샌드박스가 아님 | 사용자 권한으로 실행되는 일반 프로세스 | 신뢰한 패키지만, 절대 경로·고정 인자·최소 환경 변수 |
| EOF면 처리 중 요청이 사라짐 | stdio 서버의 종료 신호 | 부작용 도구는 원장으로 결과 확인 후 재시도 |
| 2026-07-28 HTTP는 버전 헤더가 필수 | 헤더가 없으면 옛 세션 경로로 처리 | `MCP-Protocol-Version` 항상 전송 |
| 헤더와 본문이 같아야 함 | 프록시 라우팅·정책과 실행 대상이 달라지는 것 방지 | 헤더를 본문에서 자동 생성(SDK·`mpost`) |
| SSE 재개 없음 | 2026-07-28에서 `Last-Event-ID` 제거 | 끊기면 새 id로 다시 요청, 멱등 키로 중복 방지 |
| 요청 본문 크기 제한 | SDK 기본 `max_request_body_size` | 큰 입력은 리소스·외부 저장소 핸들로 |
| 127.0.0.1 서버도 브라우저가 접근 가능 | 사용자가 연 웹 페이지가 로컬로 요청 | Origin·Host 검사 유지, 인증 추가 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| stdio 클라이언트가 파싱 오류를 냄 | 서버가 stdout에 로그 출력 | `wire --raw`에서 `(JSON 아님)` 줄 |
| 요청 하나만 응답이 없음 | 한 줄에 메시지 두 개, 또는 줄바꿈 누락 | 보낸 바이트를 `wire --raw`로 확인 |
| HTTP 400 `Missing session ID` | `MCP-Protocol-Version` 헤더 없음 | `curl -v`로 보낸 헤더 확인 |
| HTTP 400 + `-32020` | 헤더와 본문의 method·name 불일치 | `mbody`로 본문을 만들고 헤더를 거기서 생성 |
| HTTP 403 `Invalid Origin header` | 허용 목록 밖 Origin | 서버 `transport_security` 설정 |
| HTTP 406 | `Accept`에 `text/event-stream` 없음 | 요청 `Accept` 헤더 |
| 프록시 뒤에서 긴 요청이 끊김 | 프록시 유휴 타임아웃·버퍼링 | SSE `x-accel-buffering: no`, 프록시 타임아웃 |

## 확인 문제

1. stdio에서 `read()`로 받은 바이트 덩어리를 바로 `json.loads()` 하면 어떤 문제가 생기나요?
2. HTTP 요청에 `MCP-Protocol-Version`을 빼먹으면 왜 "세션 ID 없음"이라는 엉뚱한 오류가 나나요?
3. 프록시가 `Mcp-Name: lookup_inventory`만 허용하는데 본문의 이름이 `reserve_item`이면 무슨 일이 생겨야 하나요?
4. SSE 스트림이 끊긴 예약 요청을 같은 요청 id로 다시 보내면 되나요?

<details><summary>답 보기</summary>

1. 메시지가 여러 조각으로 오거나 여러 메시지가 한 번에 오면 깨집니다. 줄바꿈까지 모아서 한 줄씩 파싱해야 합니다(LAB 3-1).
2. 서버가 그 요청을 2026-07-28이 아닌 옛 세션 방식으로 처리하고, 옛 방식은 `initialize` 뒤에 받은 세션 ID를 요구하기 때문입니다.
3. 서버가 `-32020`으로 거부해야 합니다(LAB 3-5). 그렇지 않으면 프록시 정책을 우회해 다른 도구가 실행됩니다.
4. 아닙니다. 2026-07-28은 새 id로 새 요청을 보내라고 합니다. 이미 실행됐을 수 있으니 같은 멱등 키를 넣거나 원장을 먼저 확인합니다.

</details>

---

[← 02 도구·리소스 계약](02-contracts-context-cache.md) · [학습 순서](../learning-path.md) · [다음: 04 인가·신뢰 경계 →](04-authorization-trust.md)
