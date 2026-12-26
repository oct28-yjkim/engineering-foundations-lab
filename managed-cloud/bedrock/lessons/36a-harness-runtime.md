# Bedrock 36a. 주문 상담을 누가 다음 단계로 넘길까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Harness와 Runtime** · B-102를 읽고 규정을 찾아 답하는 일은 세 단계입니다. 그중 주문 조회를 한 번만 허용하고 싶습니다. 모델이 다음 행동을 고르는 순간과 서점이 실행을 허용하는 순간을 분리해 봅니다.

## 1. 쉬운 말로 먼저

- **Harness** — 모델 호출과 도구 실행을 반복하는 관리형 실행 루프
- **Runtime** — 직접 만든 에이전트 코드를 세션별로 실행하는 환경

## 2. 구조

**그림 36a-1. 물리 구조: 상담 앱에서 주문 조회 도구까지**

```mermaid
flowchart TB
    A["상담 앱"] --> B["Harness 또는 Runtime"]
    B --> C["주문 조회 도구"]
```

**그림 36a-2. 논리 구조: 조회 예산이 남았나?**

```mermaid
flowchart LR
    R{"조회 예산이 남았나?"} -->|예| Y["첫 조회 허용"]
    R -->|아니요| N["추가 조회 보류"]
```

## 3. 동작 흐름

**그림 36a-3. 동작 흐름: 실행 방식 결정 · 세션으로 호출 · 종료 조건 검사**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Harness 또는 Runtime
    A->>A: 실행 방식 결정
    A->>B: 세션으로 호출
    B-->>A: 처리 결과
    A->>A: 종료 조건 검사
```

1. **실행 방식 결정** — 지침·모델·도구를 설정해 관리형 루프를 사용하려면 Harness를 고릅니다. 자체 프레임워크와 재시도 코드를 유지한다면 Runtime에 코드나 컨테이너를 배포합니다.
2. **세션으로 호출** — 배포한 Harness의 ARN과 `messages`를 `InvokeHarness`에 전달합니다. Runtime이면 런타임 ARN과 앱이 해석할 `payload`를 `InvokeAgentRuntime`에 넣습니다. 같은 상담에서만 세션 ID를 이어 씁니다.
3. **종료 조건 검사** — Harness의 `maxIterations`로 반복을 제한하고 앱에서 별도로 허용할 도구와 호출 횟수를 정합니다. 응답 스트림이 끊겼으면 실행 기록부터 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `InvokeHarness` · `InvokeAgentRuntime` |
| 판단 기준 | 조회 예산이 남았나? |
| 조건을 충족하면 | 첫 조회 허용 |
| 조건을 충족하지 않으면 | 추가 조회 보류 |

입력에 모델 이름을 넣지 않은 첫 예시는 기존 Harness에 모델과 도구가 설정되었다고 가정합니다. 두 번째의 `order_id`는 서점 앱이 정한 필드입니다. [Browser 07강](../../../ai-agents/agentcore-browser/lessons/07-cleanup.md)과 연결하면 반복이 끝났을 때 열려 있는 탭도 정리할 수 있습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　상담의 현재 상태 → 다음 작업의 실행 주체와 종료 조건

1. **Skydive에 요청** “이 실습에서 ‘상담의 현재 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 36a-1. 종료 조건 검사’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 4줄입니다. 첫 줄이 `lookup run`인지 확인하세요. “**다음 작업의 실행 주체와 종료 조건**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 직접 작성한 주문 처리 코드를 유지할 때 먼저 검토할 환경은요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 36a-1. 종료 조건 검사

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
remaining = {"lookup": 1, "policy": 1}
for name in ["lookup", "policy", "lookup", "refund"]:
    allowed = remaining.get(name, 0) > 0
    if allowed:
        remaining[name] -= 1
    print(name, "run" if allowed else "hold")
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
lookup run
policy run
lookup hold
refund hold
```

세 번째 요청은 이미 조회한 주문입니다. 네 번째는 처음부터 허용하지 않은 작업입니다. 같은 보류라도 예산 소진과 권한 부재를 다른 사유로 남기세요.

</details>

### LAB 36a-2. 요청과 설정 읽기

두 요청은 같은 예제 세션 문자열을 쓰지만 실제로는 서로 다른 실행 방식입니다. 비교 시 별도 세션을 사용하세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 36a
```

<details markdown="1">
<summary>예시 펼치기 · InvokeHarness, InvokeAgentRuntime</summary>

**1. bedrock-agentcore · InvokeHarness**

```json
{
  "harnessArn": "arn:aws:bedrock-agentcore:us-west-2:123456789012:harness/shop-0123456789",
  "runtimeSessionId": "11111111-2222-4333-8444-555555555555",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "text": "B-102의 반품 기한을 알려 주세요."
        }
      ]
    }
  ],
  "maxIterations": 3
}
```

**2. bedrock-agentcore · InvokeAgentRuntime**

```json
{
  "agentRuntimeArn": "arn:aws:bedrock-agentcore:us-west-2:123456789012:runtime/shop-0123456789",
  "runtimeSessionId": "11111111-2222-4333-8444-555555555555",
  "contentType": "application/json",
  "payload": "{\"order_id\":\"B-102\"}"
}
```

</details>

## 6. 제약사항과 주의점

한 번의 반복에 여러 도구가 포함될 수 있습니다. 반복 상한만으로 금액 변경이나 중복 실행을 제어할 수 없습니다.

## 7. 문제 해결

**상담이 앞 고객의 대화를 이어갑니다.** 고객을 바꿀 때 새 세션 ID를 발급하고 이전 세션의 메모리 범위를 확인하세요.

## 확인 문제

<details markdown="1">
<summary>직접 작성한 주문 처리 코드를 유지할 때 먼저 검토할 환경은요?</summary>

Runtime에 배포하고 앱의 입력 계약에 맞게 payload를 구성합니다.

</details>

[AWS 공식 문서 · Harness와 Runtime](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/what-is-bedrock-agentcore.html) · [전체 지도](../README.md)

이전 글 [학습 지도](../README.md) · 다음 글 [37a Registry](37a-registry.md)
