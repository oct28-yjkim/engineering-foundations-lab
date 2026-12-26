# 05. 추가 입력·취소·재시도 딥다이브 — 응답이 끊겨도 한 번만 실행되게

[← 04 인가·신뢰 경계](04-authorization-trust.md) · [학습 순서](../learning-path.md) · [다음: 06 SDK·관측·운영 →](06-sdk-observability-operations.md)

[용어 사전](../glossary.md#추가-입력과-복구) · [공식 문서: MRTR](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/mrtr) · [Cancellation](https://modelcontextprotocol.io/specification/2026-07-28/basic/patterns/cancellation) · [Elicitation](https://modelcontextprotocol.io/specification/2026-07-28/client/elicitation) · [Tasks 확장](https://modelcontextprotocol.io/extensions/tasks/overview)

예약 요청을 보낸 직후 연결이 끊기면 처리 결과를 알 수 없습니다. 다시 요청할 때도 같은 예약임을 알아보도록 **멱등 키**를 붙입니다. 서버가 추가 정보를 요청하면 답과 함께 서버가 보낸 상태값(`requestState`)을 새 요청 번호(`id`)로 돌려줍니다.

이 강의를 마치면:

- 추가 입력 왕복을 바이트로 보고, 수락·거절·위조 상태가 각각 업무에 무엇을 남기는지 원장으로 확인합니다.
- `requestState`의 무결성 보호가 막는 것(위조·다른 요청·다른 주체)과 막지 못하는 것(재사용·응답 값 검증)을 구분합니다.
- 취소·타임아웃 뒤 서버 작업이 멈췄는지, 응답 유실 뒤 재시도가 중복 예약을 만드는지 확인합니다.

<a id="mc09"></a>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| MRTR | 창구 직원이 "서명이 빠졌어요" 하고 서류를 돌려줌 | 서버가 부족한 정보를 요청하면 클라이언트가 답을 보태 다시 요청하는 절차입니다. |
| `inputRequests` | 돌려받은 서류의 빈칸 목록 | 키별 질문. `elicitation/create`(사용자에게 묻기) 등 |
| `inputResponses` | 채운 빈칸 | 키별 답. `action`(accept·decline·cancel)과 `content` |
| `requestState` | 창구 직원이 찍은 접수 도장 | 서버가 만든 불투명 문자열. 클라이언트는 해석·수정하지 않고 되돌려 줌 |
| elicitation | 사용자에게 묻는 양식 | form 모드(구조화 입력), URL 모드(브라우저에서 직접 입력) |
| 취소(cancellation) | "그 일 그만해 주세요" | 처리 중 요청을 멈추라는 신호. 이미 일어난 부작용을 되돌리지는 않음 |
| 멱등 키(idempotency key) | 주문 번호 | 같은 업무를 다시 보내도 한 번만 실행되게 하는 업무 쪽 키 |
| 결과 불명(unknown) | 택배를 보냈는데 영수증을 잃음 | 요청은 갔지만 응답을 못 받아 실행 여부를 모르는 상태 |

## 2. 구조

| 구성 | 하는 일 | LAB 서버에서 |
| --- | --- | --- |
| 질문 만들기 | 필요한 입력을 `InputRequiredResult`로 반환 | `confirm_shipping` 첫 번째 호출 |
| 상태 봉인 경계 | 나가는 `requestState`를 봉인, 들어오는 것을 검증 | SDK `RequestStateBoundary`(AES-GCM, 기본 TTL 600초, 임시 키) |
| 클라이언트 재시도 루프 | 질문을 콜백에 넘기고 답을 넣어 재시도 | SDK `Client(elicitation_callback=...)`, 최대 횟수 제한 |
| 취소 처리 | 알림·스트림 닫힘을 받아 핸들러 작업 취소 | `slow_report` |
| 업무 원장 | 멱등 키 → 영수증, 부작용 기록 | `reserve_item`, `inventory://lab/ledger` |

**그림 5-1. 물리 구조: 상태가 머무는 곳**

```mermaid
flowchart TB
    USER["사용자"]
    subgraph CP["클라이언트 프로세스"]
        LOOP["재시도 루프<br/>최대 횟수 제한"]
        UI["elicitation 콜백<br/>(호스트 UI)"]
        HOLD[("requestState 보관<br/>불투명 문자열")]
    end
    subgraph SP["서버 프로세스"]
        BND["상태 봉인 경계<br/>AES-GCM 키"]
        H["핸들러<br/>confirm_shipping"]
        LED[("예약 원장<br/>멱등 키 · 상태")]
    end
    LOOP -->|"tools/call 재시도"| BND
    BND -->|"검증된 평문 상태"| H
    H -->|"상태 변경"| LED
    BND -.->|"봉인된 상태 반환"| HOLD
    LOOP -->|"질문 전달"| UI
    UI -->|"질문 표시"| USER
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class LOOP,UI,H proc
    class HOLD,LED store
    class BND ctrl
    class USER ext
```

서버는 왕복 사이에 아무것도 기억하지 않아도 됩니다. 필요한 것은 봉인된 `requestState`에 넣어 클라이언트가 들고 오게 합니다. 그래서 서버 키가 바뀌거나(임시 키로 재시작) TTL이 지나면 상태가 무효가 됩니다.

**그림 5-2. 논리 구조: 와이어 시도와 업무 작업은 다른 장부**

```mermaid
flowchart LR
    A1["시도 1<br/>id=7 응답 유실"]
    A2["시도 2<br/>id=8 같은 멱등 키"]
    A3["시도 3<br/>id=9 새 멱등 키"]
    OP1[("업무 작업 r-A-1")]
    OP2[("업무 작업 r-A-2<br/>중복 예약")]
    A1 -->|"실행"| OP1
    A2 -->|"replayed=true, 실행 안 함"| OP1
    A3 -->|"새로 실행"| OP2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class A1,A2,A3 proc
    class OP1,OP2 store
```

## 3. 동작 흐름

### 3-1. 추가 입력 왕복

**그림 5-3. 동작 흐름: input_required → 재시도**

```mermaid
sequenceDiagram
    autonumber
    participant U as 사용자
    participant C as 클라이언트
    participant S as 서버
    C->>S: tools/call confirm_shipping (id=2)
    S-->>C: resultType=input_required, inputRequests{shipping}, requestState=봉인
    C->>U: "배송 방법을 고르세요" (standard / express)
    alt 수락
        U-->>C: express
        C->>S: tools/call (id=3) + inputResponses{shipping: accept} + requestState
        S->>S: 상태 검증(위조·만료·요청·주체) → 핸들러
        S-->>C: complete, status=shipping:express
    else 거절·취소
        U-->>C: decline
        C->>S: tools/call (id=3) + inputResponses{shipping: decline} + requestState
        S-->>C: complete, status=unchanged (부작용 없음)
    end
```

- 재시도는 **새 JSON-RPC id**로 보냅니다. 원래 메서드와 인자는 그대로입니다.
- 클라이언트 기능 선언(`elicitation`)은 "이 질문을 처리할 수 있다"는 뜻이지 모든 데이터를 공유한다는 동의가 아닙니다.
- 2026-07-28에서는 서버가 `elicitation/create`·`sampling/createMessage`·`roots/list`를 독립 요청으로 보내지 않고 모두 이 방식으로 담습니다.

<a id="mc10"></a>

### 3-2. 취소와 결과 불명

**그림 5-4. 동작 흐름: 취소가 늦게 도착하면**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant S as 서버
    participant B as 업무 원장
    C->>S: tools/call reserve_item (id=7)
    S->>B: 예약 기록 (커밋)
    C->>S: notifications/cancelled requestId=7
    Note over S,B: 이미 커밋된 예약은 취소 알림으로 되돌아가지 않음
    S--xC: 응답 유실 또는 응답 없음
    Note over C: 결과 불명 → 원장 조회 또는 같은 멱등 키로 재시도
    C->>S: tools/call reserve_item (id=8, 같은 멱등 키)
    S->>B: 키 조회 → 기존 영수증
    S-->>C: replayed=true
```

**그림 5-5. 상태 변화: 클라이언트가 보는 요청의 상태**

```mermaid
stateDiagram-v2
    state "보냄" as SENT
    state "추가 입력 대기" as INPUT
    state "완료" as DONE
    state "실패" as FAILED
    state "결과 불명" as UNKNOWN
    [*] --> SENT: tools/call
    SENT --> INPUT: input_required
    INPUT --> SENT: 답을 넣어 재시도(새 id)
    SENT --> DONE: complete
    SENT --> FAILED: error 또는 isError
    SENT --> UNKNOWN: 타임아웃·스트림 끊김·취소
    UNKNOWN --> SENT: 같은 멱등 키로 재시도
    UNKNOWN --> DONE: 원장에서 확인
    DONE --> [*]
    FAILED --> [*]
```

## 4. 기능 한눈에

| 기능 | 방법 | 비고 |
| --- | --- | --- |
| 질문 돌려주기 | 핸들러가 `InputRequiredResult(input_requests=..., request_state=...)` 반환 | 반환 타입에 `InputRequiredResult` 포함 |
| 답 읽기 | `ctx.input_responses`, `ctx.request_state` | 첫 호출에서는 `None` |
| 자동 재시도 | `Client(elicitation_callback=...)`, `input_required_max_rounds` | 직접 돌리려면 `session.call_tool(..., allow_input_required=True)` |
| 상태 키 고정 | `MCPServer(request_state_security=RequestStateSecurity(keys=[...]))` | 여러 서버·재시작에서 같은 키, 교체는 키 목록 순서로 |
| 취소(stdio) | `notifications/cancelled {requestId, reason}` | 취소된 요청에는 응답하지 않음 |
| 취소(HTTP) | 응답 스트림 닫기 | 03 강의 LAB 3-6 |
| 오래 걸리는 작업 | `io.modelcontextprotocol/tasks` 확장: `tasks/get` 폴링, `tasks/update` 입력 | 핵심 규격이 아닌 선택 확장. 양쪽이 지원을 선언할 때만 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　추가 입력과 취소 시점 → 작업의 종료 상태와 재시도 가능성

1. **Skydive에 요청** “이 실습에서 ‘추가 입력과 취소 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 5-1. 추가 입력 왕복을 바이트로’입니다.
3. **결과 확인** **작업의 종료 상태와 재시도 가능성**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 서버가 requestState에 만료 시각을 넣으면 한 번만 처리되는 것이 보장되나요?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-agents/mcp/labs/env.sh
```

### LAB 5-1. 추가 입력 왕복을 바이트로

`{{state}}`는 직전 응답의 `requestState`로 바뀝니다.

```bash
wire <<'EOF'
tools/call {"name":"reserve_item","arguments":{"sku":"widget-a","quantity":1,"idempotency_key":"m-001"}}
tools/call {"name":"confirm_shipping","arguments":{"reservation_id":"r-A-1"}}
tools/call {"name":"confirm_shipping","arguments":{"reservation_id":"r-A-1"},"inputResponses":{"shipping":{"action":"accept","content":{"method":"express"}}},"requestState":"{{state}}"}
resources/read {"uri":"inventory://lab/ledger"}
EOF
```

<!-- lab: expect -->
```text
<- #1 ok {"reservation_id":"r-A-1","tenant":"A","sku":"widget-a","quantity":1,"remaining":6,"replayed":false}
<- #2 input_required inputRequests={"shipping":{"method":"elicitation/create","params":{"message":"r-A-1 배송 방법을 고르세요","mode":"form","requestedSchema":{"properties":{"method":{"type":"string","enum":["standard","express"]}},"required":["method"],"type":"object"}}}} requestState=v1.
<- #3 ok {"reservation_id":"r-A-1","status":"shipping:express","action":"accept"}
"events":["reserve r-A-1","confirm r-A-1 express"]
```

`requestState`는 `v1.`로 시작하는 약 300자 암호문입니다. 클라이언트는 내용을 읽을 수 없고 그대로 돌려줄 뿐입니다.

### LAB 5-2. 거절하면 부작용이 없다

```bash
wire <<'EOF'
tools/call {"name":"reserve_item","arguments":{"sku":"widget-a","quantity":1,"idempotency_key":"m-002"}}
tools/call {"name":"confirm_shipping","arguments":{"reservation_id":"r-A-1"}}
tools/call {"name":"confirm_shipping","arguments":{"reservation_id":"r-A-1"},"inputResponses":{"shipping":{"action":"decline"}},"requestState":"{{state}}"}
resources/read {"uri":"inventory://lab/ledger"}
EOF
```

<!-- lab: expect -->
```text
<- #3 ok {"reservation_id":"r-A-1","status":"unchanged","action":"decline"}
"status":"reserved"}],"events":["reserve r-A-1","shipping r-A-1 decline"]
```

예약 상태는 `reserved` 그대로입니다. 거절·취소·응답 없음마다 업무가 어떤 상태로 남는지 먼저 정해 두어야 합니다.

### LAB 5-3. 봉인이 막는 것과 못 막는 것

```bash
wire <<'EOF'
tools/call {"name":"reserve_item","arguments":{"sku":"widget-a","quantity":1,"idempotency_key":"m-003"}}
tools/call {"name":"confirm_shipping","arguments":{"reservation_id":"r-A-1"}}
tools/call {"name":"confirm_shipping","arguments":{"reservation_id":"r-A-1"},"inputResponses":{"shipping":{"action":"accept","content":{"method":"express"}}},"requestState":"v1.forged-by-client"}
tools/call {"name":"confirm_shipping","arguments":{"reservation_id":"r-A-2"},"inputResponses":{"shipping":{"action":"accept","content":{"method":"express"}}},"requestState":"{{state}}"}
tools/call {"name":"confirm_shipping","arguments":{"reservation_id":"r-A-1"},"inputResponses":{"shipping":{"action":"accept","content":{"method":"express"}}},"requestState":"{{state}}"}
tools/call {"name":"confirm_shipping","arguments":{"reservation_id":"r-A-1"},"inputResponses":{"shipping":{"action":"accept","content":{"method":"standard"}}},"requestState":"{{state}}"}
tools/call {"name":"confirm_shipping","arguments":{"reservation_id":"r-A-1"},"inputResponses":{"shipping":{"action":"accept","content":{"method":"teleport"}}},"requestState":"{{state}}"}
EOF
```

<!-- lab: expect -->
```text
<- #3 rpc-error -32602 Invalid or expired requestState data={"reason":"invalid_request_state"}
<- #4 rpc-error -32602 Invalid or expired requestState data={"reason":"invalid_request_state"}
<- #5 ok {"reservation_id":"r-A-1","status":"shipping:express","action":"accept"}
<- #6 ok {"reservation_id":"r-A-1","status":"shipping:standard","action":"accept"}
<- #7 ok {"reservation_id":"r-A-1","status":"shipping:teleport","action":"accept"}
```

| 시도 | 결과 | 뜻 |
| --- | --- | --- |
| `#3` 클라이언트가 만든 상태 | 거부 | 무결성(위조 방지) |
| `#4` 다른 인자(`r-A-2`)에 상태 재사용 | 거부 | 요청 묶기(request binding) |
| `#6` 같은 상태를 두 번째 사용 | **통과** | 봉인은 한 번만 쓰기(single-use)를 보장하지 않음 |
| `#7` 질문에 없는 답 `teleport` | **통과** | SDK는 `inputResponses`를 `requestedSchema`로 검사하지 않음 |

이 LAB 서버의 `confirm_shipping`은 일부러 답을 검사하지 않는 **음성 대조군**입니다. 실제 서버는 핸들러에서 답을 다시 검증하고(`enum`), 확정한 작업은 원장에 "처리됨"으로 표시해 같은 상태의 재사용을 거부해야 합니다.

### LAB 5-4. SDK가 대신 돌리는 재시도 루프

```bash
sdkdemo mrtr accept
sdkdemo mrtr decline
```

<!-- lab: expect -->
```text
콜백 호출: message='r-A-1 배송 방법을 고르세요' → accept
최종 결과: {"reservation_id":"r-A-1","status":"shipping:standard","action":"accept"}
콜백 횟수: 1
원장 events: ["reserve r-A-1","confirm r-A-1 standard"]
콜백 호출: message='r-A-1 배송 방법을 고르세요' → decline
최종 결과: {"reservation_id":"r-A-1","status":"unchanged","action":"decline"}
콜백 횟수: 1
원장 events: ["reserve r-A-1","shipping r-A-1 decline"]
```

앱 코드는 `call_tool()`을 한 번 불렀을 뿐인데 SDK가 질문을 콜백에 넘기고 답을 넣어 재시도했습니다. 콜백이 없는 클라이언트는 `elicitation` 기능을 선언하지 않으므로, 서버는 필요한 기능이 없다는 오류(`-32021`)를 돌려줄 수 있습니다.

### LAB 5-5. stdio 취소 알림

```bash
wire <<'EOF'
nowait tools/call {"name":"slow_report","arguments":{"seconds":3},"_meta":{"progressToken":"p1"}}
sleep 1.5
notify notifications/cancelled {"requestId":{{last}},"reason":"user pressed stop"}
wait - 3
resources/read {"uri":"inventory://lab/ledger"}
EOF
```

<!-- lab: expect -->
```text
-> notify notifications/cancelled {"requestId":1,"reason":"user pressed stop"}
<- (#1 3초 동안 응답 없음)
<- #2 ok {"tenant":"A","reservations":[],"events":[]} ttlMs=60000 cacheScope=private
```

취소된 요청에는 응답이 오지 않고(`#1`), 원장에 `report 3s done`이 없으므로 핸들러도 멈췄습니다. 취소 전에 받은 진행 알림 개수는 타이밍에 따라 0~2개입니다.

### LAB 5-6. 타임아웃은 실패가 아니라 "모름"

```bash
sdkdemo timeout
```

<!-- lab: expect -->
```text
타임아웃: MCPError code=-32001 (1초 만에)
3초 뒤 원장 events: []
같은 연결로 다음 호출: {"seconds":1,"done":true}
```

SDK는 1초 타임아웃이 나면 서버에 취소 알림을 보내고 `-32001`(SDK 정의 타임아웃) 예외를 냅니다. 이 서버는 취소를 받아 작업을 멈췄지만, 취소를 무시하거나 이미 커밋한 서버라면 작업은 끝났을 수 있습니다. 타임아웃을 곧바로 "실패"로 기록하지 말고 원장으로 확인합니다.

### LAB 5-7. 응답을 잃은 뒤 재시도

`#1` 응답을 잃었다고 가정하고 다시 보냅니다. 한 번은 같은 멱등 키, 한 번은 새 키입니다.

```bash
wire <<'EOF'
tools/call {"name":"reserve_item","arguments":{"sku":"widget-a","quantity":2,"idempotency_key":"order-77"}}
tools/call {"name":"reserve_item","arguments":{"sku":"widget-a","quantity":2,"idempotency_key":"order-77"}}
tools/call {"name":"reserve_item","arguments":{"sku":"widget-a","quantity":2,"idempotency_key":"order-77-retry"}}
resources/read {"uri":"inventory://lab/ledger"}
EOF
```

<!-- lab: expect -->
```text
<- #1 ok {"reservation_id":"r-A-1","tenant":"A","sku":"widget-a","quantity":2,"remaining":5,"replayed":false}
<- #2 ok {"reservation_id":"r-A-1","tenant":"A","sku":"widget-a","quantity":2,"remaining":5,"replayed":true}
<- #3 ok {"reservation_id":"r-A-2","tenant":"A","sku":"widget-a","quantity":2,"remaining":3,"replayed":false}
"events":["reserve r-A-1","reserve r-A-2"]
```

같은 키(`#2`)는 처음 영수증을 다시 돌려주고 재고를 건드리지 않았습니다. 새 키(`#3`)는 같은 주문인데도 두 번째 예약을 만들었습니다. 재시도할 때는 **처음 보낸 키를 그대로** 씁니다. 이 LAB의 원장은 메모리 딕셔너리라 동시에 들어온 두 재시도가 둘 다 "처음 본 키"로 판단할 수 있습니다. 실제 서비스는 DB 유니크 제약·트랜잭션으로 원자적으로 확인합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| `requestState`는 한 번만 쓰기를 보장하지 않음(LAB 5-3) | 봉인은 무결성·묶기·만료만 확인 | 원장에 처리 완료 표시, 재사용 거부 |
| `inputResponses`는 질문 스키마로 검사되지 않음(SDK 2.3.0) | SDK가 답을 그대로 핸들러에 전달 | 핸들러에서 enum·타입 재검증 |
| 기본 상태 키는 프로세스 임시 키 | `RequestStateSecurity.ephemeral()` 기본값 | 여러 인스턴스·재시작이면 `keys=[...]`로 고정, 순서로 교체 |
| 상태 TTL 기본 600초 | 오래된 질문 재사용 방지 | 사용자 응답이 늦는 흐름이면 TTL과 안내 문구 조정 |
| 클라이언트 재시도 횟수 제한 | 무한 질문 루프 방지 | `input_required_max_rounds` 초과는 오류로 처리 |
| 취소는 부작용을 되돌리지 않음 | 이미 커밋된 작업 | 보상 작업을 별도 설계 |
| 타임아웃 = 결과 불명 | 서버가 끝냈을 수 있음 | 원장 조회 후 같은 멱등 키로 재시도 |
| 메모리 멱등 표는 동시 재시도에 약함 | 확인과 기록이 원자적이지 않음 | DB 유니크 제약·트랜잭션·아웃박스 |
| elicitation form으로 비밀 수집 금지 | 모델·호스트 컨텍스트에 남음 | URL 모드로 브라우저에서 직접 입력 |
| Tasks는 선택 확장 | 핵심 규격 아님(옛 `tasks/result` 제거) | 양쪽 지원 선언을 확인하고 미지원이면 일반 호출로 대체 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 재시도마다 `Invalid or expired requestState` | 키 교체·재시작·TTL 초과·인자 변경·다른 토큰 | 같은 인자·같은 토큰으로 보냈는지, 서버 키 설정 |
| 같은 질문이 계속 반복됨 | 클라이언트가 `inputResponses` 키 이름을 다르게 보냄 | `wire --raw`로 `inputRequests`의 키와 응답 키 비교 |
| 거절했는데 예약이 확정됨 | 핸들러가 `action`을 확인하지 않음 | 원장 조회, 핸들러의 `action != "accept"` 분기 |
| 취소했는데 작업이 끝까지 실행됨 | 핸들러가 취소 지점(await) 없이 동기 작업 | 긴 작업은 비동기로 나누고 취소 지점 마련 |
| 재시도 후 예약이 두 건 | 재시도에 새 멱등 키 사용 | 원장의 `events`, 클라이언트가 키를 저장했다가 재사용하는지 |

## 확인 문제

1. 서버가 `requestState`에 만료 시각을 넣으면 한 번만 처리되는 것이 보장되나요?
2. 2026-07-28이 "상태 없는 규격"인데 MRTR은 상태를 쓰지 않나요? 모순인가요?
3. 취소 알림을 보냈고 서버가 응답하지 않았습니다. 예약은 안 된 것으로 봐도 되나요?
4. 응답을 잃은 예약 요청을 다시 보낼 때 꼭 지켜야 할 것은?

<details><summary>답 보기</summary>

1. 아닙니다. 만료 전에는 몇 번이든 재사용할 수 있습니다(LAB 5-3 `#6`). 처리 완료를 원장에 기록하고 확인해야 합니다.
2. 모순이 아닙니다. 서버가 연결별로 기억하지 않고, 필요한 상태를 봉인해 클라이언트가 들고 오게 합니다. 프로토콜 세션이 없을 뿐 상태 자체는 요청 안에 있습니다.
3. 아닙니다. 취소는 이미 커밋된 작업을 되돌리지 않습니다. 결과 불명으로 두고 원장을 조회합니다.
4. 처음과 같은 멱등 키를 넣고, 요청 id는 새로 씁니다(LAB 5-7).

</details>

---

[← 04 인가·신뢰 경계](04-authorization-trust.md) · [학습 순서](../learning-path.md) · [다음: 06 SDK·관측·운영 →](06-sdk-observability-operations.md)
