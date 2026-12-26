# 01. 아키텍처·JSON-RPC·규격 버전 딥다이브 — 누가 무엇을 책임지나

[← 00 한눈에 보기](00-overview-first-call.md) · [학습 순서](../learning-path.md) · [다음: 02 도구·리소스 계약 →](02-contracts-context-cache.md)

[용어 사전](../glossary.md#구조와-메시지) · [공식 문서: Architecture](https://modelcontextprotocol.io/specification/2026-07-28/architecture) · [Versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning)

재고 조회와 예약을 함께 요청했는데 예약 결과가 먼저 오면 어떻게 구분할까요? MCP는 JSON-RPC 2.0의 `id`로 요청과 응답을 짝짓습니다. 같은 번호를 다시 써도 중복 예약을 막아 주지는 않습니다. 2026-07-28 규격에서는 요청마다 `_meta`에 버전과 지원 기능도 적습니다.

이 강의를 마치면:

- 호스트·클라이언트·서버·백엔드 사이의 신뢰 경계와 각 경계에서 검사할 것을 표로 정리합니다.
- `wire`로 요청·응답·알림을 직접 보내고, 봉투 누락·지원하지 않는 버전·없는 메서드의 오류 코드를 확인합니다.
- 같은 `id`를 다시 써도 업무가 합쳐지지 않는다는 것을 원장으로 확인합니다.

<a id="mc01"></a>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 신뢰 경계(trust boundary) | 출입문 | 요청을 받는 쪽이 바뀌어 전달된 값과 권한을 다시 확인해야 하는 지점입니다. |
| 요청(request) | 답장이 필요한 쪽지 | `id`가 있는 JSON-RPC 메시지. 반드시 응답 하나가 돌아옴 |
| 응답(response) | 답장 | 같은 `id`에 `result` 또는 `error` 중 하나만 담음 |
| 알림(notification) | 답장 없는 쪽지 | `id`가 없는 메시지. 진행 알림, 취소 알림 |
| `_meta` 봉투 | 쪽지 겉봉 | `io.modelcontextprotocol/protocolVersion`·`clientCapabilities`(필수)와 `clientInfo`(권장) |
| 기능 선언(capabilities) | "저는 서명을 받을 수 있어요" | 클라이언트·서버가 처리할 수 있는 기능 목록. 데이터 공유 동의가 아님 |
| `resultType` | 답장 종류 표시 | `complete`(끝) 또는 `input_required`(추가 입력 필요) |
| 핸드셰이크 세대(handshake era) | 옛 규정 | 2025-11-25까지의 `initialize` → `notifications/initialized` 방식 |

## 2. 구조

| 경계 | 넘어가는 것 | 그 자리에서 검사할 것 | 검사 책임 |
| --- | --- | --- | --- |
| 사용자 → 호스트 | 업무 목적 | 요청 범위·승인 시점 | 호스트 |
| 모델 → 도구 호출 | 도구 이름·인자 | 스키마·정책·부작용 승인 | 호스트 |
| 클라이언트 → 서버 | JSON-RPC + `_meta` | 규격 버전·인증·인자 | 서버 |
| 서버 → 백엔드 | 최소 권한 작업 | 테넌트·객체 권한·중복 실행 | 서버·백엔드 |
| 서버 → 모델 | 도구 결과 | 비밀 제거·크기 제한·"데이터로만 사용" | 서버·호스트 |

같은 프로세스 안에 호스트와 클라이언트를 구현해도 위 검사 책임은 사라지지 않습니다.

**그림 1-1. 물리 구조: 호스트 하나가 서버 두 개를 붙인 배치**

```mermaid
flowchart TB
    USER["사용자"]
    subgraph PC["사용자 PC"]
        subgraph HOSTP["호스트 프로세스 (AI 앱)"]
            MODEL["모델 호출부<br/>(원격 LLM API)"]
            C1["클라이언트 1"]
            C2["클라이언트 2"]
        end
        S1["서버 A 프로세스<br/>stdio 자식"]
    end
    subgraph REMOTE["원격 호스트"]
        S2["서버 B<br/>HTTPS /mcp"]
        DB[("업무 DB")]
    end
    USER -->|"대화"| HOSTP
    C1 -->|"stdin/stdout"| S1
    C2 -->|"HTTPS POST"| S2
    S2 -->|"최소 권한 쿼리"| DB
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class MODEL,C1,C2,S1,S2 proc
    class DB store
    class USER ext
```

클라이언트와 서버는 항상 1:1입니다. 서버가 둘이면 클라이언트도 둘입니다. stdio 서버는 사용자 권한 그대로 PC에서 실행되므로 파일·네트워크에 접근할 수 있습니다.

**그림 1-2. 논리 구조: JSON-RPC 메시지 종류와 짝**

```mermaid
flowchart LR
    REQ["요청<br/>id · method · params"]
    RES_OK["응답 result<br/>resultType=complete"]
    RES_IR["응답 result<br/>resultType=input_required"]
    RES_ERR["응답 error<br/>code · message"]
    NOTI["알림<br/>method · params (id 없음)"]
    META["params._meta<br/>protocolVersion · clientCapabilities"]
    REQ -->|"같은 id로 하나만"| RES_OK
    REQ -->|"같은 id로 하나만"| RES_IR
    REQ -->|"같은 id로 하나만"| RES_ERR
    REQ -->|"반드시 포함"| META
    NOTI -.->|"응답 없음"| REQ
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    class REQ,RES_OK,RES_IR,RES_ERR,NOTI,META proc
```

<a id="mc02"></a>

## 3. 동작 흐름

### 3-1. 2026-07-28: 요청마다 봉투

**그림 1-3. 동작 흐름: 상태 없는 요청 처리**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant S as 서버
    C->>S: tools/call id=3 (_meta: 버전 2026-07-28, 기능 선언)
    S->>S: _meta 봉투 확인
    alt 봉투 없음
        S-->>C: error -32602
    else 지원하지 않는 버전
        S-->>C: error -32022 (supported 목록 포함)
    else 정상
        S->>S: 인자 검사 → 실행
        S-->>C: result id=3 (resultType, _meta.serverInfo)
    end
```

연결이 기억하는 것이 없으므로 요청 하나만 봐도 처리할 수 있습니다. 대신 예약 원장·권한·캐시처럼 업무가 남기는 상태는 그대로 남습니다. "상태 없는 규격"은 **프로토콜 세션이 없다**는 뜻이지 업무 상태가 없다는 뜻이 아닙니다.

### 3-2. 핸드셰이크 세대와 비교

| 항목 | 2025-11-25 이전(핸드셰이크) | 2026-07-28 |
| --- | --- | --- |
| 시작 | `initialize` → `notifications/initialized` 필수 | 없음. `server/discover`는 선택 |
| 버전·기능 전달 | 연결 시작 때 한 번 | 요청마다 `_meta` |
| HTTP 세션 | `Mcp-Session-Id` 헤더 | 없음 |
| 서버 → 클라이언트 요청 | `elicitation/create` 등을 서버가 보냄 | 결과에 `input_required`로 담고 클라이언트가 재시도 |
| 결과 종류 | 필드 없음 | `resultType` 필수(없으면 `complete`로 해석) |

SDK 2.3.0 서버는 두 세대를 모두 받지만 **연결의 첫 메시지로 세대를 정하고** 그 연결에서는 다른 세대 요청을 거부합니다(07 강의 LAB).

## 4. 기능 한눈에

| 기능 | 메시지 | 비고 |
| --- | --- | --- |
| 지원 버전·기능 확인 | `server/discover` | 서버 필수, 클라이언트 선택 |
| 진행 상황 받기 | 알림 `notifications/progress` | 요청 `_meta.progressToken`을 준 경우 |
| 취소 | 알림 `notifications/cancelled` | stdio. HTTP는 응답 스트림을 닫음 |
| 오류 코드 | `-32700` 파싱, `-32600` 잘못된 요청, `-32601` 없는 메서드, `-32602` 잘못된 인자 | JSON-RPC 표준 |
| MCP 전용 오류 코드 | `-32020` 헤더 불일치, `-32021` 필요한 클라이언트 기능 없음, `-32022` 지원하지 않는 버전 | `-32020`~`-32099`는 MCP 규격 예약 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　초기화 메시지와 버전 → 협상한 기능과 요청 ID

1. **Skydive에 요청** “이 실습에서 ‘초기화 메시지와 버전’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 1-1. 탐색 → 목록 → 호출’입니다.
3. **결과 확인** **협상한 기능과 요청 ID**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 상태 없는 규격인데 예약 원장은 왜 남나요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-agents/mcp/labs/env.sh
```

### LAB 1-1. 탐색 → 목록 → 호출

```bash
wire <<'EOF'
server/discover
tools/list
tools/call {"name":"lookup_inventory","arguments":{"sku":"widget-a"}}
EOF
```

<!-- lab: expect -->
```text
-> #1 server/discover
<- #1 ok supportedVersions=['2026-07-28'] capabilities=['prompts', 'resources', 'tools'] ttlMs=0 cacheScope=private
-> #2 tools/list
<- #2 ok tools=['lookup_inventory', 'reserve_item', 'confirm_shipping', 'slow_report'] ttlMs=0 cacheScope=private
-> #3 tools/call {"name":"lookup_inventory","arguments":{"sku":"widget-a"}}
<- #3 ok {"tenant":"A","sku":"widget-a","quantity":7}
exit 0
```

`wire`는 요약 모드에서 `_meta` 봉투를 화면에서 생략하지만 실제로는 매 요청에 넣어 보냅니다(00 강의 LAB 0-3의 `--raw` 출력).

### LAB 1-2. 서버가 거부하는 네 가지 요청

`raw`는 한 줄을 그대로 보내고, `bare`는 `_meta` 봉투 없이 보냅니다.

```bash
wire <<'EOF'
tools/list {"_meta":{"io.modelcontextprotocol/protocolVersion":"2099-01-01"}}
bogus/method
raw {"jsonrpc":"2.0","id":9,"method":"tools/list","params":{"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28"}}}
bare tools/list {}
EOF
```

<!-- lab: expect -->
```text
-> #1 tools/list
<- #1 rpc-error -32022 Unsupported protocol version data={"supported":["2026-07-28"],"requested":"2099-01-01"}
-> #2 bogus/method
<- #2 rpc-error -32601 Method not found data="bogus/method"
-> #9 tools/list
<- #9 rpc-error -32602 params._meta is missing the required envelope key(s): io.modelcontextprotocol/clientCapabilities
-> #3 tools/list
<- #3 rpc-error -32602 params._meta must be an object carrying the required 'io.modelcontextprotocol/protocolVersion' and 'io.modelcontextprotocol/clientCapabilities' envelope keys
exit 0
```

- `-32022` 오류의 `data.supported`를 보고 클라이언트는 다른 버전으로 다시 시도할 수 있습니다. 무조건 `initialize`로 내려가는 것은 잘못입니다.
- `#9`는 버전만 있고 `clientCapabilities`가 없어서 거부됐습니다. 두 키 모두 필수입니다.
- 봉투 없는 요청을 **연결의 첫 메시지**로 보내면 결과가 다릅니다. 서버가 그 연결을 핸드셰이크 세대로 보고 `-32602 Invalid request parameters`(초기화 전 요청)로 답한 뒤, 이후 2026-07-28 요청을 모두 거부합니다. 세대가 정해지는 방식은 [07 강의](07-interop-migration-research.md)에서 직접 확인합니다.

### LAB 1-3. `clientInfo`는 신원이 아니다

클라이언트가 자기 이름을 `admin`이라고 소개해도 결과는 같습니다.

```bash
wire <<'EOF'
tools/call {"name":"lookup_inventory","arguments":{"sku":"widget-b"},"_meta":{"io.modelcontextprotocol/clientInfo":{"name":"admin","version":"9.9"}}}
tools/call {"name":"lookup_inventory","arguments":{"sku":"widget-b"}}
EOF
```

<!-- lab: expect -->
```text
<- #1 ok {"tenant":"A","sku":"widget-b","quantity":0}
<- #2 ok {"tenant":"A","sku":"widget-b","quantity":0}
```

권한은 04 강의의 토큰 검증처럼 서버가 확인할 수 있는 근거로만 정합니다. `clientInfo`는 로그·호환성 판단용입니다.

### LAB 1-4. 같은 `id`를 다시 써도 업무는 합쳐지지 않는다

`raw`로 `id=7`을 두 번 보내되 멱등 키를 다르게 줍니다.

```bash
wire <<'EOF'
raw {"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"reserve_item","arguments":{"sku":"widget-a","quantity":1,"idempotency_key":"key-1"},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
raw {"jsonrpc":"2.0","id":7,"method":"tools/call","params":{"name":"reserve_item","arguments":{"sku":"widget-a","quantity":1,"idempotency_key":"key-2"},"_meta":{"io.modelcontextprotocol/protocolVersion":"2026-07-28","io.modelcontextprotocol/clientCapabilities":{}}}}
resources/read {"uri":"inventory://lab/ledger"}
EOF
```

<!-- lab: expect -->
```text
<- #7 ok {"reservation_id":"r-A-1","tenant":"A","sku":"widget-a","quantity":1,"remaining":6,"replayed":false}
<- #7 ok {"reservation_id":"r-A-2","tenant":"A","sku":"widget-a","quantity":1,"remaining":5,"replayed":false}
...
"events":["reserve r-A-1","reserve r-A-2"]
```

요청 `id`는 응답을 짝짓는 번호입니다. 중복 실행을 막는 것은 업무 쪽 키(`idempotency_key`)이고, 이것은 05 강의에서 다룹니다.

### LAB 1-5. 알림에는 응답이 없다

```bash
wire <<'EOF'
notify notifications/progress {"progressToken":"x","progress":1}
server/discover
EOF
```

<!-- lab: expect -->
```text
-> notify notifications/progress {"progressToken":"x","progress":1}
-> #1 server/discover
<- #1 ok supportedVersions=['2026-07-28'] capabilities=['prompts', 'resources', 'tools'] ttlMs=0 cacheScope=private
```

알림 다음에 응답을 기다리는 클라이언트는 영원히 멈춥니다. 알림은 보내고 잊습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| `_meta` 두 키(`protocolVersion`, `clientCapabilities`)가 없으면 `-32602` | 2026-07-28은 요청마다 봉투 필수 | SDK `Client`를 쓰거나 공통 요청 생성 함수 하나로 통일 |
| 지원하지 않는 버전은 `-32022` | 서버가 `supportedVersions` 밖 요청을 거부 | `data.supported`에서 고른 버전으로 재시도. 무조건 핸드셰이크로 내려가지 않음 |
| `id`는 업무 키가 아님 | JSON-RPC는 응답 짝짓기만 정의 | 쓰기 도구에는 별도 멱등 키 인자 |
| `clientInfo`·기능 선언은 검증되지 않은 자기소개 | 누구나 아무 값이나 보낼 수 있음 | 권한 판단에 쓰지 않음. 인증은 04 강의 |
| 한 연결은 한 세대 | SDK 2.3.0 서버가 첫 메시지로 세대 결정 | 세대를 바꾸려면 새 연결(새 프로세스·새 HTTP 요청 형식) |
| Roots·Sampling·Logging은 Deprecated | 2026-07-28 변경 사항 | 새 구현에 넣지 않음. 경로는 도구 인자, 로그는 stderr·OpenTelemetry |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 모든 요청이 `-32602 params._meta must be...` | 봉투 키 누락 | `wire --raw`로 보낸 요청의 `_meta` 확인 |
| `-32022 Unsupported protocol version` | 클라이언트가 서버가 모르는 버전을 보냄 | `wire <<< 'server/discover'`의 `supportedVersions` |
| 응답이 오지 않고 멈춤 | 알림에 응답을 기다리거나, `id` 불일치 | 보낸 메시지에 `id`가 있는지, 응답 `id`가 같은지 |
| `connection serves the handshake protocol era` | 같은 연결에 `initialize` 후 2026-07-28 요청 | 연결을 새로 열기(07 강의) |

## 확인 문제

1. 상태 없는 규격인데 예약 원장은 왜 남나요?
2. `server/discover`가 성공했다는 것은 모든 도구를 실행해도 된다는 뜻인가요?
3. 같은 `id=1`로 예약을 두 번 보내면 서버가 자동으로 하나로 합치나요?
4. 서버가 `-32022`를 돌려줬을 때 클라이언트가 할 일은?

<details><summary>답 보기</summary>

1. 규격이 없앤 것은 프로토콜 세션(연결별 상태)입니다. 업무 데이터는 서버·백엔드가 계속 보관합니다.
2. 아닙니다. 서버가 어떤 버전·기능을 지원하는지 알려 줄 뿐입니다. 실행 권한은 인증·정책·승인으로 따로 정합니다.
3. 아닙니다(LAB 1-4). 업무 키가 다르면 예약이 두 건 생깁니다.
4. `data.supported`에 있는 버전 중 자신이 지원하는 것으로 다시 요청합니다. 겹치는 버전이 없으면 실패로 보고합니다.

</details>

---

[← 00 한눈에 보기](00-overview-first-call.md) · [학습 순서](../learning-path.md) · [다음: 02 도구·리소스 계약 →](02-contracts-context-cache.md)
