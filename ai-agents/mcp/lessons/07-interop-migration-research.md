# 07. 상호 운용·이전 딥다이브 — 두 세대가 한 서버에 붙을 때

[← 06 SDK·관측·운영](06-sdk-observability-operations.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)

[용어 사전](../glossary.md#상호-운용과-이전) · [공식 문서: Versioning](https://modelcontextprotocol.io/specification/2026-07-28/basic/versioning) · [Key Changes](https://modelcontextprotocol.io/specification/2026-07-28/changelog) · [Extensions 지원 표](https://modelcontextprotocol.io/extensions/client-matrix)

같은 MCP 서버에 연결해도 클라이언트에 따라 첫 메시지가 다릅니다. SDK 2.3.0 서버가 stdio의 첫 메시지나 HTTP의 버전 헤더로 2025-11-25와 2026-07-28 규격을 구별하는 과정을 살펴봅니다.

이 강의를 마치면:

- SDK `Client`의 `auto`·`legacy` 모드가 같은 서버와 어떤 버전으로 이야기하는지 확인합니다.
- stdio와 HTTP에서 두 세대의 메시지를 직접 보내고, 세대가 섞이면 어디서 거부되는지 봅니다.
- 옛 기능을 새 계약에 대응시키는 표와, 하나의 결론을 반증 가능한 실험으로 만드는 2주 연구 계획을 씁니다.

<a id="mc13"></a>

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 상호 운용(interoperability) | 다른 회사 제품끼리 플러그가 맞음 | 다른 구현·세대의 클라이언트와 서버가 함께 동작 |
| 이중 세대 서버(dual-era) | 구형·신형 플러그 둘 다 있는 콘센트 | 2026-07-28과 핸드셰이크 세대를 모두 받는 서버 |
| 탐색(probe) | 콘센트 모양 먼저 보기 | 클라이언트가 `server/discover`로 서버 세대를 알아봄. 실패하면 `initialize`로 대체 |
| 대체(fallback) | 신형이 안 맞으면 구형 어댑터 | 서버가 신형을 모를 때만 옛 방식으로 내려감 |
| 세션 ID | 창구 번호표 | 옛 HTTP의 `Mcp-Session-Id`. 2026-07-28에서 제거 |
| 기능 행렬(feature matrix) | 호환표 | 구현·버전별 지원 여부 표. 빈칸은 "미검증" |
| 반증 가능한 가설 | 틀렸음을 보일 수 있는 주장 | 실패 조건과 독립 판정 기준을 먼저 정한 실험 |

## 2. 구조

| 비교 축 | 기준 | 비교 대상 | 판정 증거 |
| --- | --- | --- | --- |
| 규격 세대 | 2026-07-28 | 2025-11-25 핸드셰이크 | `server/discover`·`initialize` 기록, `resultType` 유무 |
| SDK | 공식 Python 2.3.0 | 다른 언어 SDK 1개(고정 버전) | 오류 표현(`error`/`isError`), 취소 정리 |
| 전송 | stdio | Streamable HTTP | 프레이밍·헤더·JSON/SSE·종료 |
| 호스트 | 모델 없는 테스트 클라이언트 | 실제 AI 앱 1개 | 승인 화면·스키마 처리·결과 표시 |
| 기능 | 도구·리소스·프롬프트 | MRTR 또는 확장 1개 | 기능 선언·결과 모양·미지원 시 대체 |
| 인증 | 자격 증명 없는 로컬 | HTTP 인가 | 발급자·대상·범위·테넌트 거부 |

**그림 7-1. 물리 구조: 한 서버에 두 세대 클라이언트**

```mermaid
flowchart TB
    NEW["새 클라이언트<br/>SDK 2.3.0 auto"]
    OLD["옛 클라이언트<br/>2025-11-25 고정"]
    subgraph HOSTM["호스트 127.0.0.1"]
        subgraph SRV["course_server.py (SDK 2.3.0 이중 세대)"]
            MODERN["2026-07-28 경로<br/>요청별 봉투 · 세션 없음"]
            LEGACY["핸드셰이크 경로<br/>initialize · Mcp-Session-Id"]
            CORE["같은 도구 핸들러"]
        end
    end
    NEW -->|"MCP-Protocol-Version: 2026-07-28"| MODERN
    OLD -->|"헤더 없이 initialize"| LEGACY
    MODERN -->|"호출"| CORE
    LEGACY -->|"호출"| CORE
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CORE proc
    class MODERN,LEGACY ctrl
    class NEW,OLD ext
```

**그림 7-2. 논리 구조: 옛 기능 → 새 계약**

```mermaid
flowchart LR
    O1["initialize 핸드셰이크"] -->|"대체"| N1["요청별 _meta 봉투<br/>+ server/discover"]
    O2["Mcp-Session-Id"] -->|"대체"| N2["세션 없음<br/>서버가 만든 핸들을 도구 인자로"]
    O3["서버발 요청<br/>elicitation/create 등"] -->|"대체"| N3["input_required 결과<br/>+ 재시도"]
    O4["SSE 재개<br/>Last-Event-ID"] -->|"대체"| N4["새 id로 새 요청<br/>+ 멱등 키"]
    O5["GET 스트림 · resources/subscribe"] -->|"대체"| N5["subscriptions/listen"]
    O6["core tasks/result"] -->|"대체"| N6["tasks 확장<br/>tasks/get · tasks/update"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class O1,O2,O3,O4,O5,O6 ctrl
    class N1,N2,N3,N4,N5,N6 proc
```

이름만 바꿔서는 옮겨지지 않는 것이 있습니다. 세션에 쌓던 상태는 어디에 둘지(봉인된 `requestState`·서버 핸들·DB), 끊긴 스트림의 작업은 어떻게 확인할지(원장·멱등 키)를 다시 설계해야 합니다.

## 3. 동작 흐름

**그림 7-3. 동작 흐름: SDK auto 모드의 탐색과 대체**

```mermaid
sequenceDiagram
    autonumber
    participant C as Client (mode=auto)
    participant S as 서버
    C->>S: server/discover (_meta: 2026-07-28)
    alt 이중 세대·새 서버
        S-->>C: supportedVersions=[2026-07-28]
        Note over C: 2026-07-28로 확정, 이후 요청마다 봉투
    else 옛 서버 (모르는 메서드)
        S-->>C: error -32601 또는 초기화 전 오류
        C->>S: initialize (2025-11-25)
        S-->>C: protocolVersion=2025-11-25
        C->>S: notifications/initialized
        Note over C: 핸드셰이크 세대로 대체
    end
```

`-32022`(지원하지 않는 버전)처럼 서버가 **새 규격으로 답한** 오류는 대체 신호가 아닙니다. 그때 `initialize`로 내려가면 권한·버전 문제를 옛 방식으로 덮게 됩니다. 인증 실패(401·403)도 세대 문제가 아니므로 대체하지 않습니다.

<a id="mc14"></a>

## 4. 기능 한눈에

| 작업 | 방법 | LAB |
| --- | --- | --- |
| SDK 세대 고정 | `Client(mode="legacy")`, `Client(mode="2026-07-28")` | LAB 7-1 |
| stdio 세대 결정 | 연결의 첫 메시지(`initialize` 또는 봉투가 있는 요청) | LAB 7-2·7-3 |
| HTTP 세대 결정 | `MCP-Protocol-Version` 헤더 유무·값 | LAB 7-4 |
| 확장 지원 확인 | `capabilities.extensions`의 식별자, 공식 지원 표 | 확장별 문서 |
| 결과 종류 해석 | `resultType` 없음 = `complete`(옛 서버) | LAB 7-2 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　버전과 지원 기능 → 두 구현이 함께 처리할 수 있는 요청

1. **Skydive에 요청** “이 실습에서 ‘버전과 지원 기능’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요.
3. **결과 확인** **두 구현이 함께 처리할 수 있는 요청**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** SDK Client(mode="auto")가 -32022를 받으면 initialize로 내려가야 하나요?

실행기 계획 · 출력 대조 5 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source ai-agents/mcp/labs/env.sh
```

### LAB 7-1. SDK `auto`와 `legacy`

```bash
sdkdemo discover | grep -E "^(mode|protocol_version)"
sdkdemo legacy
```

<!-- lab: expect -->
```text
mode: auto
protocol_version: 2026-07-28
mode: legacy
protocol_version: 2025-11-25
call: {"tenant":"A","sku":"widget-a","quantity":7}
```

같은 서버·같은 도구인데 클라이언트 설정에 따라 다른 세대로 이야기합니다. 호환성 기록에는 SDK 버전과 함께 **협상된 규격 버전**을 적습니다.

### LAB 7-2. stdio 핸드셰이크 세대 연결

첫 메시지를 `initialize`로 보내면 이 연결은 핸드셰이크 세대가 됩니다.

```bash
wire <<'EOF'
raw {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"old","version":"1"}}}
notify notifications/initialized
bare tools/call {"name":"lookup_inventory","arguments":{"sku":"widget-a"}}
server/discover
EOF
wire --json <<'EOF' | jq -c '{id, result_keys: (.result | keys)}'
raw {"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"old","version":"1"}}}
notify notifications/initialized
bare tools/call {"name":"lookup_inventory","arguments":{"sku":"widget-a"}}
EOF
```

<!-- lab: expect -->
```text
<- #1 ok protocolVersion=2025-11-25 (handshake)
<- #1 ok {"tenant":"A","sku":"widget-a","quantity":7}
<- #2 rpc-error -32600 this connection serves the handshake protocol era; requests carrying the 2026-07-28 envelope are not accepted on it
{"id":1,"result_keys":["capabilities","protocolVersion","serverInfo"]}
{"id":1,"result_keys":["content","isError","structuredContent"]}
```

- 핸드셰이크 세대의 도구 결과에는 `resultType`이 없습니다. 새 클라이언트는 없는 것을 `complete`로 해석해야 합니다.
- 같은 연결에서 봉투가 있는 2026-07-28 요청(`server/discover`)은 거부됩니다.

### LAB 7-3. 반대 순서: 새 세대로 시작한 연결

```bash
wire <<'EOF'
server/discover
raw {"jsonrpc":"2.0","id":9,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"old","version":"1"}}}
EOF
```

<!-- lab: expect -->
```text
<- #1 ok supportedVersions=['2026-07-28'] capabilities=['prompts', 'resources', 'tools'] ttlMs=0 cacheScope=private
<- #9 rpc-error -32022 connection is serving the 2026-07-28 protocol; the initialize handshake is not accepted data={"supported":["2026-07-28"],"requested":"2025-11-25"}
```

한 stdio 연결은 한 세대입니다. 세대를 바꾸려면 서버 프로세스를 새로 띄웁니다.

### LAB 7-4. HTTP 옛 세션 방식

버전 헤더 없이 `initialize`를 보내면 서버가 옛 Streamable HTTP(세션) 경로로 처리합니다.

```bash
mcp_http_up > /dev/null
INIT='{"jsonrpc":"2.0","id":1,"method":"initialize","params":{"protocolVersion":"2025-11-25","capabilities":{},"clientInfo":{"name":"old","version":"1"}}}'
SID=$(curl --noproxy '*' -s -D - -o /dev/null "$MCP_URL" -H 'Content-Type: application/json' \
  -H 'Accept: application/json, text/event-stream' -d "$INIT" | tr -d '\r' | awk -F': ' 'tolower($1)=="mcp-session-id"{print $2}')
echo "세션 ID 길이: ${#SID}"
OLD=(-H 'Content-Type: application/json' -H 'Accept: application/json, text/event-stream' -H "Mcp-Session-Id: $SID" -H 'MCP-Protocol-Version: 2025-11-25')
curl --noproxy '*' -s -o /dev/null -w 'initialized 알림: %{http_code}\n' "$MCP_URL" "${OLD[@]}" -d '{"jsonrpc":"2.0","method":"notifications/initialized"}'
curl --noproxy '*' -s "$MCP_URL" "${OLD[@]}" -d '{"jsonrpc":"2.0","id":2,"method":"tools/call","params":{"name":"lookup_inventory","arguments":{"sku":"widget-a"}}}' \
  | sed -n 's/^data: //p' | jq -c '.result | {structuredContent, resultType}'
mpost tools/call '{"name":"lookup_inventory","arguments":{"sku":"widget-a"}}' | tail -n 1 | jq -c '.result | {structuredContent, resultType}'
mcp_http_down > /dev/null
```

<!-- lab: expect -->
```text
세션 ID 길이: 32
initialized 알림: 202
{"structuredContent":{"tenant":"A","sku":"widget-a","quantity":7},"resultType":null}
{"structuredContent":{"tenant":"A","sku":"widget-a","quantity":7},"resultType":"complete"}
```

| | 옛 세션 방식 | 2026-07-28 |
| --- | --- | --- |
| 시작 | `initialize` → `Mcp-Session-Id` 발급 → `initialized` 알림 | 없음 |
| 이후 요청 | 세션 ID 헤더 필수 | MCP 헤더 3개, 요청마다 봉투 |
| 로드 밸런서 | 같은 세션을 같은 인스턴스로(고정 세션) | 아무 인스턴스로 |
| 결과 | `resultType` 없음 | `resultType` 필수 |

### LAB 7-5. 호환성 기록표 채우기

위 LAB 결과로 아래 표를 채우고, 실행하지 않은 칸은 비워 두지 말고 `미검증`이라고 적습니다.

```bash
cat <<'EOF'
| 클라이언트 | 전송 | 협상된 세대 | tools/call | 세대 섞기 | 근거 |
| --- | --- | --- | --- | --- | --- |
| SDK 2.3.0 auto | stdio | 2026-07-28 | 성공 | - | LAB 7-1 |
| SDK 2.3.0 legacy | stdio | 2025-11-25 | 성공 | - | LAB 7-1 |
| 원시 initialize | stdio | 2025-11-25 | 성공(resultType 없음) | 봉투 요청 -32600 | LAB 7-2 |
| 원시 discover | stdio | 2026-07-28 | 성공 | initialize -32022 | LAB 7-3 |
| 원시 initialize | HTTP | 2025-11-25 (세션) | 성공 | - | LAB 7-4 |
| 다른 언어 SDK | HTTP | 미검증 | 미검증 | 미검증 | - |
EOF
```

<!-- lab: expect -->
```text
| 다른 언어 SDK | HTTP | 미검증 | 미검증 | 미검증 | - |
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 한 연결은 한 세대(SDK 2.3.0) | 첫 메시지·헤더로 세대 결정 | 세대 전환은 새 프로세스·새 요청 형식으로 |
| `-32022`·401·403은 대체 신호가 아님 | 새 서버가 새 규격으로 거부한 것 | 무조건 `initialize`로 내려가지 않음 |
| 옛 결과에는 `resultType`이 없음 | 이전 규격에 없던 필드 | 없으면 `complete`로 해석 |
| 옛 HTTP는 고정 세션 필요 | 세션 상태가 인스턴스 메모리에 있음 | 이전 기간에는 두 경로의 로드 밸런서 규칙을 따로 |
| 서버발 요청을 그대로 옮길 수 없음 | 2026-07-28은 MRTR | 콜백 흐름을 `input_required`·재시도로 재설계 |
| Roots·Sampling·Logging은 Deprecated, DCR도 Deprecated | 최소 12개월 유예 뒤 제거 예정 | 새 구현에 넣지 않고, 이전 계획에 대체 수단 명시 |
| 확장은 양쪽이 선언할 때만 | 공식 확장도 모든 클라이언트가 구현하지 않음 | 지원 표·실제 기능 선언 확인, 미지원 시 대체 경로 |
| SDK 버전 올리기 ≠ 규격 세대 바꾸기 | 별개의 축 | 의존성 갱신 배포와 세대 전환 배포를 나눠 롤백 가능하게 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 새 클라이언트가 옛 서버에 붙지 못함 | 클라이언트가 2026-07-28 고정, 대체 없음 | 클라이언트 `mode`, 서버의 `server/discover` 응답 |
| `this connection serves the handshake protocol era` | 같은 연결에서 세대 섞음 | 첫 메시지 확인(LAB 7-2) |
| 옛 HTTP 클라이언트가 400 `Missing session ID` | `initialize` 없이 요청하거나 세션 ID를 안 보냄 | 응답 헤더의 `mcp-session-id` |
| 로드 밸런서 뒤 옛 클라이언트가 간헐적으로 실패 | 세션이 다른 인스턴스로 감 | 세션 고정 설정 |
| 결과 처리 코드가 `KeyError: resultType` | 옛 서버 결과 | 기본값 `complete` 처리 |

## 2주 미니 연구

앞 강의의 LAB 서버와 도구만으로, 결론 하나를 반증 가능한 실험으로 만듭니다(약 24시간). 결과를 보기 전에 성공·실패 기준을 적습니다.

| 후보 | 가설 | 실패 조건 둘 | 독립 판정 기준 |
| --- | --- | --- | --- |
| 상태 재사용 | 원장에 처리 완료를 기록하면 같은 `requestState` 재사용을 막는다 | 같은 상태 두 번(05 LAB 5-3 `#6`), 동시 재시도 | 원장 `events`의 확정 건수 |
| 입력 엄격화 | strict 인자 모델이 `"2"`·`true`를 거부한다 | 문자열 숫자, 불리언 | 02 LAB 2-2 표, 원장 예약 수 |
| 캐시 범위 | 테넌트별 리소스를 `private`으로 두면 공유 캐시에서 새지 않는다 | `--public-cache`, `share_public=True` | 테넌트별로 받은 결과 집합 |
| 재시도 | 같은 멱등 키 재시도는 응답 유실·동시 재전송에서도 한 건만 만든다 | 응답 유실, 동시 두 요청 | 원장 예약 수와 영수증 내용 |
| stdio 종료 | 클라이언트 종료 뒤 서버 프로세스가 남지 않는다 | 처리 중 EOF, 클라이언트 강제 종료 | `pgrep` 결과 |

진행: 1~2일 범위·실패 기준 확정 → 3~5일 기준선과 최소 재현 → 6~8일 수정 하나만 적용해 반복 → 9~10일 음성 대조군·다른 실행 순서 → 마지막 날 한계와 후속 실험 정리. 판정은 구현과 같은 함수를 다시 부르지 않고 원장·프로세스 목록 같은 독립 기록으로 합니다. 더 큰 통합(실제 인가 서버·다중 테넌트·프록시·영구 저장소)은 [8주 MCP 경계·복구 캡스톤](../../../capstones/mcp-tool-boundary-recovery.md)에서 합니다.

## 확인 문제

1. SDK `Client(mode="auto")`가 `-32022`를 받으면 `initialize`로 내려가야 하나요?
2. 2025-11-25 서버의 도구 결과에 `resultType`이 없습니다. 새 클라이언트는 어떻게 해석하나요?
3. 옛 HTTP 서버를 2026-07-28로 바꾸면 로드 밸런서 설정에서 무엇이 달라지나요?
4. 서버발 `elicitation/create` 요청을 쓰던 도구를 2026-07-28로 옮길 때 핵심 변경은?

<details><summary>답 보기</summary>

1. 아닙니다. 서버가 2026-07-28 형식으로 지원 버전 목록을 준 것이므로, 목록에서 고를 버전이 없으면 실패로 보고합니다. 대체는 서버가 새 메서드 자체를 모를 때만입니다.
2. `complete`로 해석합니다(규격 요구).
3. 세션이 없어지므로 고정 세션이 필요 없고 요청 단위로 분산할 수 있습니다. 대신 MRTR 상태 키와 멱등 원장을 인스턴스 사이에 공유해야 합니다.
4. 핸들러가 질문을 `input_required` 결과로 돌려주고, 클라이언트가 답과 `requestState`를 넣어 재시도하는 흐름으로 바꿉니다. 왕복 사이의 상태는 서버 메모리가 아니라 봉인된 `requestState`나 원장에 둡니다.

</details>

---

[← 06 SDK·관측·운영](06-sdk-observability-operations.md) · [학습 순서](../learning-path.md) · [평가·완료 확인 →](../assessment.md)
