# Bedrock 03a. 같은 질문인데 모델을 바꾸니 왜 요청이 거절될까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**InvokeModel 직접 호출** · 서점 앱은 질문을 그대로 두고 모델만 교체했습니다. 이전 모델의 출력 길이 필드가 새 모델에서 거절됩니다. 모델 선택과 메시지 형식 중 어느 쪽을 먼저 확인할까요?

## 1. 쉬운 말로 먼저

- **InvokeModel** — 모델별 고유 본문을 전달하는 호출
- **body** — SDK가 전송하거나 응답으로 돌려주는 본문

## 2. 구조

**그림 03a-1. 물리 구조: 상담 앱에서 선택한 기반 모델까지**

```mermaid
flowchart TB
    A["상담 앱"] --> B["Bedrock Runtime"]
    B --> C["선택한 기반 모델"]
```

**그림 03a-2. 논리 구조: 모델과 본문 규격이 맞나?**

```mermaid
flowchart LR
    R{"모델과 본문 규격이 맞나?"} -->|예| Y["본문 전송"]
    R -->|아니요| N["요청 형식 수정"]
```

## 3. 동작 흐름

**그림 03a-3. 동작 흐름: 모델 확인 · 본문 직렬화 · 응답 분리**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock Runtime
    A->>A: 모델 확인
    A->>B: 본문 직렬화
    B-->>A: 처리 결과
    A->>A: 응답 분리
```

1. **모델 확인** — 지원 리전과 모델 ID를 정하고 해당 제공사의 Bedrock 요청 예시를 엽니다. 여기서는 Claude Messages 형식을 사용합니다.
2. **본문 직렬화** — `anthropic_version`, `max_tokens`, `messages`를 한 객체로 만들고 JSON 문자열로 바꿉니다. 모델 ID와 콘텐츠 유형은 바깥 인자에 둡니다.
3. **응답 분리** — Boto3 응답의 `body.read()`를 한 번 읽어 JSON으로 해석합니다. `content`에서 텍스트 블록을 고르고 `stop_reason`으로 잘림 여부를 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `InvokeModel` |
| 판단 기준 | 모델과 본문 규격이 맞나? |
| 조건을 충족하면 | 본문 전송 |
| 조건을 충족하지 않으면 | 요청 형식 수정 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　모델별 요청과 응답 형식 → 답변을 꺼내는 필드

1. **Skydive에 요청** “이 실습에서 ‘모델별 요청과 응답 형식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 03a-1. 응답 분리’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `3d False`인지 확인하세요. “**답변을 꺼내는 필드**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** Converse의 maxTokens를 그대로 넣어도 될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 03a-1. 응답 분리

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
import json
reply = b'{"content":[{"type":"text","text":"3d"}],"stop_reason":"max_tokens"}'
data = json.loads(reply)
print(data["content"][0]["text"], data["stop_reason"] == "end_turn")
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
3d False
```

3일이 보이지만 출력 한도에서 멈췄습니다. 예외 조건이 뒤에 잘렸을 수 있으므로 안내를 보류합니다.

</details>

### LAB 03a-2. 요청과 설정 읽기

본문을 JSON으로 한 번 풀어 보세요. max_tokens는 안에 있고 modelId는 바깥에 있습니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 03a
```

<details markdown="1">
<summary>예시 펼치기 · InvokeModel</summary>

**1. bedrock-runtime · InvokeModel**

```json
{
  "modelId": "REPLACE_CLAUDE_MODEL_ID",
  "contentType": "application/json",
  "accept": "application/json",
  "body": "{\"anthropic_version\":\"bedrock-2023-05-31\",\"max_tokens\":128,\"messages\":[{\"role\":\"user\",\"content\":\"행사 도서 반품 기한은?\"}]}"
}
```

</details>

## 6. 제약사항과 주의점

모델마다 매개변수와 응답 필드가 다릅니다. 바깥쪽 SDK 형식 검사는 문자열 안의 필수 필드까지 보장하지 않습니다.

## 7. 문제 해결

**ValidationException이 발생합니다.** 모델 문서의 필드명, 역할 순서, JSON을 두 번 직렬화했는지 확인하세요.

## 확인 문제

<details markdown="1">
<summary>Converse의 maxTokens를 그대로 넣어도 될까요?</summary>

이 본문은 Claude의 max_tokens를 사용합니다.

</details>

[AWS 공식 문서 · InvokeModel 직접 호출](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-api.html) · [전체 지도](../README.md)

이전 글 [학습 지도](../README.md) · 다음 글 [03b OpenAI 및 Anthropic 호환 API](03b-compat.md)
