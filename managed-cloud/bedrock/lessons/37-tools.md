# Bedrock 37. 브라우저로 조회한 주문을 모델에 어디까지 돌려줄까요?

[25강](./25-cache.md) ← [서점 상담 실습](../README.md#practice) → [전체 지도](../README.md)

모델이 ‘B-102의 반품 기한을 알려 달라’는 질문을 받고 주문 조회를 요청했습니다. 서점 화면에는 결제액과 고객 메모도 나옵니다. 모델이 답변을 만드는 데 필요한 값은 무엇이고, 다른 주문을 조회해 달라고 하면 어디서 막아야 할까요?

**로컬 실습** · [결과 바로 보기](#result) · [기본 문제](../labs/basics.md#local-37) · [실습 환경](../environment.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 이번 주문에서 확인할 것 |
| --- | --- | --- |
| 도구 명세 | 모델에 보여 줄 신청서 | lookup_order와 order_id만 소개 |
| 도구 사용 요청 | 작성된 신청서 | 실행 전에 주문 접근 권한 대조 |
| 도구 결과 | 접수 번호가 붙은 회신 | 요청 번호와 필요한 세 값만 전달 |

## 2. 구조

**그림 37-1. 물리 구조: 클라이언트가 브라우저를 제어하는 구성**

```mermaid
flowchart TB
    M["Bedrock · Converse"] <-->|도구 요청과 결과| A["서점 앱 · 권한 확인"]
    A -->|허용된 조회만| B["Playwright"]
    B --> C["로컬 Chrome 또는 AgentCore Browser"]
    C --> D["가상 서점"]
```

**그림 37-2. 논리 구조: 권한과 결과를 분리해 확인하기**

```mermaid
flowchart LR
    A["도구 이름과 주문 번호"] --> B{"담당 주문 조회인가?"}
    B -->|아니요| X["실행 거절"]
    B -->|예| C["주문 조회 및 응답 대조"]
    C --> D["주문, 규정, 기한만 반환"]
```

이 실습에서는 상담원에게 B-102 한 건만 배정했습니다. 운영 환경에서는 로그인한 사람과 주문 간 관계를 서버가 확인합니다. 모델이 보낸 주문 번호와 브라우저에 보이는 메모를 권한 부여의 근거로 쓰면 다른 고객의 주문을 읽을 수 있습니다.

## 3. 동작 흐름

**그림 37-3. 동작 흐름: 도구 사용이 한 번인 경우**

```mermaid
sequenceDiagram
    autonumber
    participant M as Bedrock
    participant A as 서점 앱
    participant B as 브라우저
    A->>M: 질문과 도구 명세
    M-->>A: tool_use 및 요청 ID
    A->>A: 도구와 주문 접근 권한 확인
    A->>B: B-102 읽기
    B-->>A: 화면에서 읽은 주문
    A->>M: 원래 대화와 같은 ID의 toolResult
    M-->>A: 응답 후보
```

`stopReason`이 `tool_use`이면 앱이 응답 메시지에서 `toolUse` 블록을 읽습니다. 허용 목록과 입력 형식, 담당 주문을 먼저 확인합니다. 조회 뒤에는 응답의 주문과 적용 규정을 대조합니다. 로컬 실습에서는 앞서 읽어 둔 결과로 마지막 단계를 재생하므로 거절 사례가 브라우저를 다시 열지 않습니다.

## 4. 기능 한눈에

| 확인할 대상 | 필드 또는 함수 | 해석 |
| --- | --- | --- |
| 명세 | `toolConfig.tools[].toolSpec` | 앱이 소개한 도구와 인자 |
| 요청 | `toolUse.name`, `toolUse.input` | 읽기 전용 도구와 담당 주문인지 확인 |
| 응답 | `toolUseId`, `toolResult.content` | 요청에 맞춰 주문 번호·규정 ID·기한만 회신 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　도구 요청의 종류 → 모델에 돌려주는 주문 정보의 범위

1. **Skydive에 요청** “이 실습에서 ‘도구 요청의 종류’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 로컬 주문 예제를 먼저 실행하세요. 브라우저 단계는 Playwright 준비를 마친 후 가상 주문만 사용해 조회와 변경 요청을 비교하세요. 첫 실습은 ‘LAB 37-1. 주문 조회 두 번과 환불 한 번을 비교하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `tool=lookup_order order=B-102 id=turn7 days=3`인지 확인하세요. “**모델에 돌려주는 주문 정보의 범위**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** B-101도 문자열인데 왜 거절하나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 37-1. 주문 조회 두 번과 환불 한 번을 비교하기

고정된 화면 결과로 먼저 실행합니다. 세 줄 중 ID를 돌려받은 요청을 찾아보세요.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 37
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Python 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
tool=lookup_order order=B-102 id=turn7 days=3
tool=lookup_order order=B-101 denied
tool=refund order=B-102 denied
```

첫 요청은 허용한 B-102 조회입니다. 두 번째는 담당하지 않는 주문이고 세 번째는 금액을 바꾸는 도구입니다. 둘 다 거절합니다. turn7은 사례별로 재사용한 예시 ID입니다. 운영에서는 응답에서 받은 각 ID를 그대로 연결합니다.

</details>

### LAB 37-2. Converse 요청 읽기

`lookup_order` 하나만 소개합니다. 스키마의 `string` 조건만으로는 B-101과 B-102가 모두 통과합니다. 앱이 담당 주문을 대조하는 이유입니다.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 37 --request
```

### LAB 37-3. Browser 02강의 실제 로컬 출력으로 교체하기

[Browser 환경](../../../ai-agents/agentcore-browser/environment.md)을 준비한 뒤 저장소 루트에서 Bash로 실행하세요. 기본값은 로컬 Chromium입니다. 설치된 Chrome을 쓰려면 첫 Python 명령의 `2` 뒤에 `--channel chrome`을 붙입니다.

<!-- lab: skip reason="Playwright와 로컬 브라우저 설치 후 직접 실행" -->
```bash
result=$(mktemp)
python3 -B ai-agents/agentcore-browser/labs/run.py 2 > "$result" &&
python3 -B managed-cloud/bedrock/labs/shop.py 37 --from-browser "$result"
```

[Browser 02강](../../../ai-agents/agentcore-browser/lessons/02-remote-session.md)의 실습 화면에는 16,000원도 표시됩니다. `browser_order`는 화면에서 읽은 두 줄의 형식, 주문, 판본과 기한을 대조하고 금액은 제외합니다. 임시 파일은 실습 후 지워도 됩니다. 파일을 조작할 수 있으므로 이 절차는 권한이나 출처를 증명하지 않습니다.

### 응답 후보를 다시 요청할 때

아래는 도구가 하나이고 이미 조회를 허용한 경우의 대화 조립 예입니다. [shop.py](../labs/shop.py)와 같은 폴더에서 불러옵니다. `response`는 첫 Converse 응답이고 `observed`는 검사를 마친 조회 결과입니다. 조립한 목록을 같은 도구 설정과 함께 다음 Converse 요청의 `messages`에 넣습니다.

```python
from shop import tool_result

def next_turn(messages, response, observed):
    if response["stopReason"] != "tool_use":
        raise ValueError("expected tool_use")
    assistant = response["output"]["message"]
    calls = [p["toolUse"] for p in assistant["content"] if "toolUse" in p]
    if len(calls) != 1:
        raise ValueError("expected one tool request")
    result = tool_result(calls[0], observed)
    return [*messages, assistant, {"role": "user", "content": [{"toolResult": result}]}]
```

여러 요청을 허용한다면 각 요청을 따로 검사하고 ID별로 결과를 돌려줍니다. 호출 횟수와 전체 대기 시간에도 상한을 둡니다. 생성한 안내는 [인용 대조](11-citations.md)와 [근거 확인](21-grounding.md)을 거칩니다.

도구 수가 늘면 [Registry](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/registry.html)에서 도구를 찾고, [Gateway](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/gateway.html)로 기존 API를 연결할 수 있습니다. [Identity](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/identity.html)는 자격과 접근을 관리하고 [Policy](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html)는 Gateway의 도구 호출 허용 여부를 판단합니다. 이 예제는 앱 안에서 검사합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 고정 주문 | 실제 인증 정보 없음 | 운영 서버에서 사용자별 접근 권한을 확인 |
| 읽기 전용 | 환불은 금액을 바꾸는 작업 | 별도 승인과 중복 방지 절차 적용 |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
| --- | --- | --- |
| 이전 주문이 섞임 | 화면 조회가 끝나기 전에 읽음 | 조회 완료 신호와 주문 번호 대조 |
| 결과 연결 실패 | 요청 ID 교체 또는 원래 메시지 누락 | assistant 메시지와 toolUseId 원형 보존 |

## 확인 문제

<details>
<summary>B-101도 문자열인데 왜 거절하나요?</summary>
<p>현재 상담원에게 허용된 주문은 B-102입니다.</p>
</details>

<details>
<summary>모델이 금액을 받나요?</summary>
<p>이 예제는 주문 번호, 규정 ID와 기한만 반환합니다.</p>
</details>

<details>
<summary>도구 이름이 refund라면요?</summary>
<p>읽기 전용 도구 목록에 없으므로 실행하지 않습니다.</p>
</details>

[Browser 08강](../../../ai-agents/agentcore-browser/lessons/08-return-draft.md)에서 조회 후 금액이 바뀌었을 때 사람의 승인을 다시 받는 이유를 확인하세요.

[Amazon Connect 03강](../../connect/lessons/03-lookup.md)에서는 같은 B-102를 전화로 물어본 고객에게 언제 기한을 안내하고 언제 상담원에게 넘길지 정합니다.

[Enclaves 11강](../../nitro-enclaves/lessons/11-bedrock.md)에서는 주문을 처리하는 부모 EC2에도 원문을 숨기는 설계를 살펴보고 이 강의의 도구 결과와 대조합니다.

[용어 사전](../glossary.md) · [실습 코드](../labs/shop.py) · [검증 범위](../labs/validation.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock/latest/userguide/tool-use-client-side.html) · [전체 지도](../README.md) · [AgentCore 도구 등록부터 권한까지](37a-registry.md)
