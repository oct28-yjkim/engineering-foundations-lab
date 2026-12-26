# Bedrock 37b. 기존 주문 API를 모델에 어떻게 보여 줄까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Gateway** · 서점에는 이미 주문을 읽는 함수가 있습니다. 외부 상담 프로그램에는 조회 기능 하나만 열고 싶습니다. Gateway에서 보이는 이름과 뒤쪽 함수의 이름을 차례로 확인합니다.

## 1. 쉬운 말로 먼저

- **Gateway** — 서로 다른 도구를 공통 주소로 연결하는 창구
- **Target** — 요청이 도착할 Lambda 함수나 기존 API 등 실제 대상

## 2. 구조

**그림 37b-1. 물리 구조: MCP 클라이언트에서 주문 Lambda까지**

```mermaid
flowchart TB
    A["MCP 클라이언트"] --> B["AgentCore Gateway"]
    B --> C["주문 Lambda"]
```

**그림 37b-2. 논리 구조: 명세와 인자가 일치하나?**

```mermaid
flowchart LR
    R{"명세와 인자가 일치하나?"} -->|예| Y["주문 한 건 조회"]
    R -->|아니요| N["호출 전 거절"]
```

## 3. 동작 흐름

**그림 37b-3. 동작 흐름: 대상 정의 · 목록 대조 · 최소 호출**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as AgentCore Gateway
    A->>A: 대상 정의
    A->>B: 목록 대조
    B-->>A: 처리 결과
    A->>A: 최소 호출
```

1. **대상 정의** — Gateway에 Lambda 대상을 추가하고 도구 설명과 입력 스키마에 `order_id`를 필수 문자열로 지정합니다. 실행 역할이 그 함수만 호출할 수 있는지 확인합니다.
2. **목록 대조** — `GetGateway`로 상태와 주소를 확인하고 `ListGatewayTargets`에서 대상을 찾습니다. 인증한 MCP 클라이언트로 `tools/list`를 호출하고 실제 노출된 이름과 인자 형식을 기록합니다.
3. **최소 호출** — `tools/call`에 목록에서 얻은 이름과 `arguments`를 넣습니다. 함수에서 사용자와 주문의 관계를 검사한 뒤 주문 번호와 기한만 반환합니다. 도구의 오류 표시도 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GetGateway` · `ListGatewayTargets` · `MCP` |
| 판단 기준 | 명세와 인자가 일치하나? |
| 조건을 충족하면 | 주문 한 건 조회 |
| 조건을 충족하지 않으면 | 호출 전 거절 |

주문 API가 제공되면 초안을 저장하지 않고도 기한을 확인할 수 있습니다. 화면에서만 제공하는 항목은 [Browser 03강](../../../ai-agents/agentcore-browser/lessons/03-stale-order.md)의 조회 완료 조건까지 검사하세요.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　도구에 노출한 API 범위 → 모델이 요청할 수 있는 최소 작업

1. **Skydive에 요청** “이 실습에서 ‘도구에 노출한 API 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 37b-1. 최소 호출’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `lookup False`인지 확인하세요. “**모델이 요청할 수 있는 최소 작업**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** Gateway의 주소만 알면 호출할 수 있나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 37b-1. 최소 호출

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
tools = {"orders___lookup": {"order_id"}}
for name, args in [("lookup", {"order_id": "B-102"}),
                   ("orders___lookup", {"order_id": "B-102"}),
                   ("orders___lookup", {"order_id": "B-102", "amount": 0})]:
    print(name, tools.get(name) == set(args))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
lookup False
orders___lookup True
orders___lookup False
```

로컬 목록에 들어 있는 전체 이름과 인자 집합이 맞는 두 번째 요청만 통과합니다. 실제 이름은 서버가 반환한 값을 사용합니다. 다음 단계에서 값의 유형과 소유권도 검사해야 합니다.

</details>

### LAB 37b-2. 요청과 설정 읽기

관리 API에서 얻는 대상 목록과 MCP 클라이언트가 실제로 호출하는 도구 이름을 나란히 놓고 확인합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 37b
```

<details markdown="1">
<summary>예시 펼치기 · GetGateway, ListGatewayTargets, MCP</summary>

**1. bedrock-agentcore-control · GetGateway**

```json
{
  "gatewayIdentifier": "shop-0123456789"
}
```

**2. bedrock-agentcore-control · ListGatewayTargets**

```json
{
  "gatewayIdentifier": "shop-0123456789",
  "maxResults": 10
}
```

**3. 예시 · MCP**

```json
{
  "jsonrpc": "2.0",
  "id": 1,
  "method": "tools/call",
  "params": {
    "name": "orders___lookup",
    "arguments": {
      "order_id": "B-102"
    }
  }
}
```

</details>

## 6. 제약사항과 주의점

대상 목록은 관리용 정보입니다. 실제 사용자가 보는 도구 목록은 인증과 정책 설정에 따라 달라질 수 있습니다.

## 7. 문제 해결

**함수를 등록했지만 도구 호출이 실패합니다.** 도구 이름과 입력을 먼저 맞춥니다. 이어 Gateway 실행 역할의 Lambda 호출 권한과 함수 로그를 대조합니다.

## 확인 문제

<details markdown="1">
<summary>Gateway의 주소만 알면 호출할 수 있나요?</summary>

들어오는 호출의 인증과 대상에 연결할 권한을 각각 준비해야 합니다.

</details>

[AWS 공식 문서 · Gateway](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway.html) · [전체 지도](../README.md)

이전 글 [37a Registry](37a-registry.md) · 다음 글 [37c Identity와 Policy](37c-identity-policy.md)
