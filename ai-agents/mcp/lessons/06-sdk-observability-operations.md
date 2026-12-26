# 06. SDK 내부·관측·운영 딥다이브 — 데코레이터 뒤의 실제 경로

[← 05 추가 입력·취소·재시도](05-mrtr-recovery-extensions.md) · [학습 순서](../learning-path.md) · [다음: 07 상호 운용·이전 →](07-interop-migration-research.md)

[용어 사전](../glossary.md#sdk와-운영) · [공식 문서: Python SDK](https://py.sdk.modelcontextprotocol.io/) · [SDK v2.3.0 릴리스](https://github.com/modelcontextprotocol/python-sdk/releases/tag/v2.3.0) · [OpenTelemetry 전파 규칙(변경 사항)](https://modelcontextprotocol.io/specification/2026-07-28/changelog)

`@server.tool()`을 붙인 함수는 어떻게 앱에서 호출할 수 있는 도구가 될까요? SDK가 함수의 인자에서 입력 규칙을 만들고, 요청을 검사해 함수를 실행한 뒤 결과를 응답으로 바꾸는 과정을 따라갑니다.

이 강의를 마치면:

- SDK 2.3.0 소스에서 디스패처 대기표·인자 검증·`Unknown tool`·`requestState` 오류 위치를 직접 찾습니다.
- 같은 "실패"가 예외·`isError` 결과·정상 결과 중 어디로 나타나는지 표로 만듭니다.
- 요청별 왕복 시간을 재고, 서버 프로세스가 남지 않는지, 회귀 검사 묶음이 통과하는지 확인합니다.

<a id="mc11"></a>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 디스패처(dispatcher) | 우체국 분류 담당 | 들어온 메시지를 요청·응답·알림으로 나누고 응답을 기다리는 요청과 짝지음 |
| 대기표(pending map) | 번호표 목록 | 보낸 요청의 번호와 그 답을 기다리는 대상을 짝지은 목록입니다. 시간이 초과되거나 취소되면 해당 항목을 지웁니다. |
| 미들웨어(middleware) | 검문소 | 핸들러 앞뒤에서 공통 처리. 상태 봉인, 인증 컨텍스트 |
| 인자 모델 | 신청서 검사표 | 함수 시그니처로 만든 pydantic 모델. `inputSchema`도 여기서 생성 |
| 규격 준수 검사(conformance) | 공인 시험 | 규격의 모든 요구를 시험 묶음으로 확인. 스모크 테스트와 다름 |
| 관측(observability) | 계기판 | 지연·오류율·대기열 길이·자원 사용을 구간별로 보는 것 |
| 카디널리티(cardinality) | 라벨 값 가짓수 | 메트릭 라벨에 사용자 입력·토큰을 넣으면 폭증하고 비밀이 샘 |
| 정상 종료(graceful shutdown) | 영업 마감 | 새 요청을 막고 처리 중인 요청을 기한 안에 끝낸 뒤 종료 |

## 2. 구조

| 계층 | 클라이언트 쪽(SDK 2.3.0) | 서버 쪽(SDK 2.3.0) |
| --- | --- | --- |
| 공개 API | `mcp.Client` (`client/client.py`) | `mcp.server.MCPServer` (`server/mcpserver/server.py`) |
| 세션·기능 | `ClientSession` (`client/session.py`): 캐시·MRTR 루프·헤더 불일치 시 재조회 | 저수준 `Server` (`server/lowlevel/server.py`) |
| 디스패치 | `JSONRPCDispatcher._pending` (`shared/jsonrpc_dispatcher.py`) | `serve_one` (`server/runner.py`) |
| 미들웨어 | — | `RequestStateBoundary` (`server/request_state.py`), 인증 컨텍스트 (`server/auth/middleware/`) |
| 도구 실행 | — | `ToolManager` (`server/mcpserver/tools/tool_manager.py`), 인자 모델 (`server/mcpserver/utilities/func_metadata.py`) |
| 전송 | `stdio_client`, `streamable_http_client` | `stdio`, `_streamable_http_modern.py`(2026-07-28 HTTP) |

**그림 6-1a. 물리 구조: 요청을 어느 서버가 처리하나**

```mermaid
flowchart TB
    C["MCP 클라이언트"] -->|"HTTPS POST"| LB["로드 밸런서 · 프록시"]
    LB -->|"요청 분산"| A["컨테이너 1<br/>MCPServer + uvicorn"]
    LB -->|"요청 분산"| B["컨테이너 2<br/>MCPServer + uvicorn"]
    A -->|"트랜잭션"| DB[("업무 DB")]
    B -->|"트랜잭션"| DB
```

프록시는 유휴 시간과 본문 크기를 제한합니다. 서버는 `/mcp`로 요청을 받고 `/healthz`로 상태를 알립니다. 같은 요청이 두 서버에 도착해도 DB의 멱등 키 제약이 중복 기록을 막습니다.

**그림 6-1b. 물리 구조: 두 서버가 공유하는 키와 관측 경로**

```mermaid
flowchart TB
    K["상태 봉인 키<br/>새 키와 이전 키"] -.->|"같은 키 목록"| S["서버 1 · 서버 2"]
    S -.->|"OTLP"| O[("트레이스 · 메트릭 저장소")]
```

키를 교체할 때는 두 서버 모두 `keys=[new, old]`를 사용합니다.

2026-07-28은 세션이 없어 요청마다 아무 인스턴스로 보내도 됩니다(고정 세션 불필요). 대신 MRTR 재시도가 다른 인스턴스로 가도 풀리도록 **상태 봉인 키를 모든 인스턴스가 공유**하고, 멱등 키 확인은 공유 DB에서 해야 합니다.

**그림 6-2. 논리 구조: 서버 안에서 요청이 지나는 계층**

```mermaid
flowchart LR
    IN["전송<br/>줄 · HTTP 본문"]
    DISP["디스패처<br/>요청·알림 분류"]
    ENV["봉투 확인<br/>_meta · 버전"]
    MW["미들웨어<br/>requestState 검증 · 인증"]
    TM["ToolManager<br/>이름 조회"]
    ARG["인자 모델<br/>pydantic 검증"]
    FN["도구 함수"]
    CONV["결과 변환<br/>structuredContent · content"]
    IN -->|"JSON 파싱"| DISP
    DISP -->|"요청"| ENV
    ENV -->|"통과"| MW
    MW -->|"평문 상태"| TM
    TM -->|"도구 찾음"| ARG
    ARG -->|"검증된 인자"| FN
    FN -->|"반환값"| CONV
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class IN,DISP,TM,FN,CONV proc
    class ENV,MW,ARG ctrl
```

<a id="mc12"></a>

## 3. 동작 흐름

**그림 6-3. 동작 흐름: 응답 시간을 구간으로 나누기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 앱 코드
    participant C as SDK Client
    participant T as 전송
    participant S as 서버 디스패처
    participant H as 핸들러
    participant B as 업무 백엔드
    A->>C: call_tool()
    Note over C: 캐시 확인 · 요청 인코딩 · 대기표 등록
    C->>T: 쓰기
    T->>S: 읽기 (프록시 버퍼링 구간)
    Note over S: 봉투 · 인증 · 상태 검증 · 인자 검증
    S->>H: 실행
    H->>B: 쿼리
    B-->>H: 결과
    H-->>S: 반환
    Note over S: 결과 직렬화
    S-->>C: 응답
    Note over C: 대기표에서 id로 짝짓기 · 결과 검증
    C-->>A: CallToolResult
```

평균 하나로는 어느 구간이 느린지 알 수 없습니다. 대기열·검증·핸들러·백엔드·직렬화를 나눠 p50·p95·p99를 보고, 성공만이 아니라 거부·`isError`·결과 불명 건수를 같이 셉니다. 2026-07-28은 `_meta`의 `traceparent`·`tracestate`·`baggage`로 OpenTelemetry 트레이스를 이어 붙이는 규칙을 정했습니다. 트레이스에 토큰·전체 인자·민감한 리소스 내용을 넣지 않습니다.

## 4. 기능 한눈에

| 운영 항목 | 볼 것 | 이 LAB에서 |
| --- | --- | --- |
| 오류 층 | JSON-RPC `error` 코드, `isError` 결과, 예외 종류 | `sdkdemo errors` |
| 지연 | 요청별 왕복 시간, 구간별 시간 | `wire --time` |
| 프로세스 정리 | 클라이언트 종료 후 남은 서버 프로세스 | `pgrep -fc course_server.py` |
| 회귀 검사 | 고정 정답과 비교하는 실제 SDK 검사, 원리 모형 단위 테스트 | `sdk_lab.py --run-local`, `unittest` |
| 자원 상한 | 본문 크기, 동시 실행 수, 대기열, 응답 크기 | `max_request_body_size`, 프록시 설정 |
| 준비 상태 | 의존성·키·권한까지 확인한 준비 신호 | `MCPServer.custom_route("/healthz")`로 직접 구현 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　SDK 내부의 처리 단계 → 실패한 호출을 식별하는 기록

1. **Skydive에 요청** “이 실습에서 ‘SDK 내부의 처리 단계’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 6-1. SDK 소스에서 경로 찾기’입니다.
3. **결과 확인** **실패한 호출을 식별하는 기록**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** sdk&#95;lab.py --run-local이 통과했다면 이 서버가 MCP 규격을 준수한다고 말할 수 있나요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-agents/mcp/labs/env.sh
SDK_DIR=$(mcpy -c "import mcp, os; print(os.path.dirname(mcp.__file__))")
```

### LAB 6-1. SDK 소스에서 경로 찾기

```bash
cd "$SDK_DIR"
grep -n "self._pending: dict" shared/jsonrpc_dispatcher.py
grep -n 'raise ToolError(f"Unknown tool' server/mcpserver/tools/tool_manager.py | head -1
grep -n 'message="Invalid or expired requestState"' server/request_state.py
grep -n "async def _relist_tool" client/client.py
cd - > /dev/null
```

<!-- lab: expect -->
```text
312:        self._pending: dict[RequestId, _Pending] = {}
72:            raise ToolError(f"Unknown tool: {name}")
266:        message="Invalid or expired requestState",
973:    async def _relist_tool(self, name: str) -> None:
```

| 찾은 곳 | 강의에서 본 동작 |
| --- | --- |
| `_pending` 대기표 | 응답을 id로 짝짓는 곳. 타임아웃이면 여기서 지우고 취소 알림을 보냄(05 LAB 5-6) |
| `ToolManager`의 `Unknown tool` | 없는 도구가 JSON-RPC `error`가 아니라 `isError` 결과가 되는 이유(02 LAB 2-3) |
| `RequestStateBoundary` | 위조·다른 주체 상태가 핸들러 전에 막히는 곳(04 LAB 4-5, 05 LAB 5-3) |
| `_relist_tool` | HTTP `-32020` 헤더 불일치를 받으면 도구 목록을 다시 받아 한 번 재시도 |

소스를 읽었다는 것과 그 경로가 실행됐다는 것은 다릅니다. 위 표의 오른쪽 칸처럼 실제 LAB 출력과 연결해 둡니다.

### LAB 6-2. 같은 실패, 다른 층

```bash
sdkdemo errors
```

<!-- lab: expect -->
```text
정상: 정상 결과 | {"tenant": "A", "sku": "widget-a", "quantity": 7}
enum 밖 값: isError=true 결과 | Error executing tool lookup_inventory: 1 validation error for lookup_i
없는 도구: isError=true 결과 | Unknown tool: no_such_tool
업무 규칙 위반(재고 부족): isError=true 결과 | Error executing tool reserve_item: insufficient stock: widget-b has 0
없는 리소스: MCPError 예외 code=-32602 | Unknown resource: inventory://lab/missing
```

SDK `Client`는 JSON-RPC `error`는 `MCPError` 예외로, 도구 실패는 `is_error=True` 결과로 돌려줍니다. 앱 코드가 예외만 잡으면 재고 부족·잘못된 인자를 성공으로 처리합니다. 메트릭도 "호출 성공률" 하나로 합치지 말고 층별로 셉니다.

### LAB 6-3. 요청별 왕복 시간

```bash
wire --time <<'EOF'
tools/call {"name":"lookup_inventory","arguments":{"sku":"widget-a"}}
tools/call {"name":"slow_report","arguments":{"seconds":1}}
tools/call {"name":"lookup_inventory","arguments":{"sku":"widget-z"}}
tools/call {"name":"lookup_inventory","arguments":{"sku":"widget-b"}}
EOF
```

<!-- lab: expect -->
```text
<- #1 ok {"tenant":"A","sku":"widget-a","quantity":7}
<- #2 ok {"seconds":1,"done":true}
<- #3 tool-error Error executing tool lookup_inventory: 1 validation error for lookup_inventoryArguments
<- #4 ok {"tenant":"A","sku":"widget-b","quantity":0}
```

줄 끝 괄호의 ms 값이 왕복 시간입니다. 실측(클라우드 컨테이너)에서 `#1`은 약 540ms, `#2`는 약 1003ms, `#3`·`#4`는 1~2ms였습니다. `#1`이 긴 것은 첫 요청에 서버의 SDK 모듈 로딩·초기화가 섞였기 때문입니다(콜드 스타트). 인자 검증 실패(`#3`)는 핸들러에 들어가지 않아 가장 빠릅니다. 부하를 잴 때는 첫 요청을 빼고 같은 입력을 여러 번 보내 분포를 봅니다.

### LAB 6-4. 끝나고 남는 프로세스

```bash
wire <<< 'server/discover' > /dev/null
echo "stdio 뒤 남은 서버: $(pgrep -fc 'course_server.py --stdio')"
mcp_http_up > /dev/null
echo "HTTP 실행 중: $(pgrep -fc 'course_server.py --http')"
mcp_http_down > /dev/null
echo "HTTP 중지 뒤: $(pgrep -fc 'course_server.py --http')"
```

<!-- lab: expect -->
```text
stdio 뒤 남은 서버: 0
HTTP 실행 중: 1
HTTP 중지 뒤: 0
```

stdio 서버는 클라이언트가 stdin을 닫으면 함께 끝납니다. 클라이언트가 강제 종료(`kill -9`)되면 이 신호가 없어 서버가 남을 수 있으므로, 호스트는 자식 프로세스를 프로세스 그룹으로 관리합니다.

### LAB 6-5. 회귀 검사 묶음

```bash
mcpy -B ai-agents/mcp/labs/sdk_lab.py --run-local | jq -c '{sdk, protocol, transport, checks: (.checks | length)}'
python3 -B -m unittest discover -s ai-agents/mcp/labs -p 'test_*.py' 2>&1 | tail -1
```

<!-- lab: expect -->
```text
{"sdk":"2.3.0","protocol":"2026-07-28","transport":"stdio","checks":10}
OK
```

- `sdk_lab.py --run-local`은 고정 서버에 10가지 요청을 보내 **정해 둔 정답**(재고 7·0, `-32602` 등)과 비교합니다. 하나라도 다르면 0이 아닌 종료 코드입니다.
- `unittest`는 네트워크 없는 원리 모형([offline.md](../labs/offline.md))과 SDK 실습 코드의 단위 테스트입니다.
- 둘 다 이 서버와 이 SDK 버전의 회귀 검사입니다. 공식 규격 준수 검사(conformance)를 통과했다는 뜻이 아닙니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| SDK 편의 기능이 실패를 가림 | 자동 재시도(헤더 불일치·MRTR)·캐시가 중간 단계를 숨김 | 와이어 기록(`wire --raw`)과 SDK 결과를 함께 비교 |
| 스모크 테스트 통과 ≠ 규격 준수 | 시험 범위가 고정 서버 하나 | 범위를 명시하고, 규격·SDK 구현·앱 정책을 따로 기록 |
| 메트릭 라벨에 사용자 값 금지 | 카디널리티 폭증·비밀 유출 | 메서드·결과 종류처럼 값이 적은 것만 라벨로 |
| 트레이스·로그에 토큰·전체 인자 금지 | 관측 저장소가 새 유출 경로 | 필드별 마스킹과 그 마스킹의 음성 테스트 |
| 다중 인스턴스는 키·원장 공유 필요 | MRTR 상태·멱등 키가 인스턴스를 넘나듦 | 공통 봉인 키, 공유 DB 유니크 제약 |
| 프로세스 PID만으로 준비 상태 판단 금지 | 의존성·키가 준비 안 돼도 프로세스는 살아 있음 | 의존성까지 확인하는 `/healthz`·준비 신호 |
| 배포 중 도구 스키마 변경 | 클라이언트가 옛 목록을 캐시 | 스키마와 핸들러를 함께 배포, `tools/list` `ttlMs` 짧게, 변경 알림 |
| 강제 종료 시 고아 프로세스 | EOF 신호 없음 | 호스트가 프로세스 그룹으로 정리, 주기 점검 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 오류가 났는데 앱은 성공으로 기록 | `is_error`를 확인하지 않음 | LAB 6-2처럼 층별 분기 확인 |
| p99만 느림 | 콜드 스타트·대기열·프록시 버퍼링·백엔드 | 구간별 트레이스, 첫 요청 제외 측정 |
| 배포 뒤 `-32020`이 잠깐 늘어남 | 클라이언트 캐시의 옛 도구 스키마 | 클라이언트 재조회 로그, `tools/list` `ttlMs` |
| 재시작 뒤 MRTR 재시도 전부 실패 | 임시 봉인 키 | `request_state_security=RequestStateSecurity(keys=[...])` |
| 서버 프로세스가 계속 늘어남 | 클라이언트가 강제 종료되며 stdio 자식이 남음 | `pgrep -fa course_server.py`, 호스트의 자식 정리 |

## 확인 문제

1. `sdk_lab.py --run-local`이 통과했다면 이 서버가 MCP 규격을 준수한다고 말할 수 있나요?
2. "도구 호출 성공률 99%"라는 지표가 위험한 이유는?
3. 서버를 두 대로 늘렸더니 추가 입력 재시도가 절반쯤 `Invalid or expired requestState`로 실패합니다. 원인은?
4. 메트릭 라벨에 `tenant_id`와 `sku`를 넣으려고 합니다. 무엇을 확인해야 하나요?

<details><summary>답 보기</summary>

1. 아닙니다. 고정 서버·고정 요청 10가지에 대한 회귀 검사입니다. 규격 준수는 공식 시험 범위로 따로 확인합니다.
2. `isError` 결과·거부·결과 불명이 성공에 섞이거나 빠지기 쉽고, 읽기와 쓰기 성공을 구분하지 못합니다. 층별·결과 종류별로 나눠야 합니다.
3. 각 인스턴스가 서로 다른 임시 키로 봉인하기 때문입니다. 모든 인스턴스에 같은 키 목록을 줍니다.
4. 값의 가짓수(카디널리티)와 민감도입니다. 테넌트 수가 많거나 식별 정보면 라벨 대신 트레이스 속성(마스킹)이나 집계 테이블을 씁니다.

</details>

---

[← 05 추가 입력·취소·재시도](05-mrtr-recovery-extensions.md) · [학습 순서](../learning-path.md) · [다음: 07 상호 운용·이전 →](07-interop-migration-research.md)
