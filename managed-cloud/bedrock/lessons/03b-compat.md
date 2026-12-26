# Bedrock 03b. 다른 SDK에서 이전 주문을 기억하려면요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**OpenAI 및 Anthropic 호환 API** · 첫 요청에 B-102를 보냈습니다. 다음 요청은 ‘그 책은요?’ 한 문장입니다. 상담 앱을 옮길 때 직전 질문을 어느 쪽에서 복원할지 먼저 정합니다.

## 1. 쉬운 말로 먼저

- **Responses** — 입력과 응답을 연결해 대화할 수 있는 인터페이스
- **Messages** — 역할별 대화를 전달하는 Anthropic 규격

## 2. 구조

**그림 03b-1. 물리 구조: 기존 SDK에서 대화 응답까지**

```mermaid
flowchart TB
    A["기존 SDK"] --> B["모델별 지원 엔드포인트"]
    B --> C["대화 응답"]
```

**그림 03b-2. 논리 구조: 이전 맥락이 연결됐나?**

```mermaid
flowchart LR
    R{"이전 맥락이 연결됐나?"} -->|예| Y["후속 질문 처리"]
    R -->|아니요| N["주문 다시 확인"]
```

## 3. 동작 흐름

**그림 03b-3. 동작 흐름: 지원 경로 선택 · 이력 전달 · 응답 추출**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 모델별 지원 엔드포인트
    A->>A: 지원 경로 선택
    A->>B: 이력 전달
    B-->>A: 처리 결과
    A->>A: 응답 추출
```

1. **지원 경로 선택** — 모델의 API 지원표를 확인합니다. Responses와 Chat Completions는 지원되는 OpenAI 호환 경로를, Anthropic Messages는 지원하는 네이티브 경로를 고릅니다. SDK 기본 주소가 기존 제공사를 향하지 않는지 확인합니다.
2. **이력 전달** — Responses에서 상태 저장을 지원하고 허용한 구성은 이전 응답 ID로 연결할 수 있습니다. Chat Completions와 Messages는 필요한 사용자·도우미 메시지를 앱이 순서대로 다시 보냅니다.
3. **응답 추출** — Responses의 출력 항목, Chat의 `choices[0].message`, Messages의 `content`를 각각 읽습니다. 텍스트가 아닌 도구 요청을 별도로 처리합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `Responses` · `ChatCompletions` · `Messages` |
| 판단 기준 | 이전 맥락이 연결됐나? |
| 조건을 충족하면 | 후속 질문 처리 |
| 조건을 충족하지 않으면 | 주문 다시 확인 |

예제는 SDK 메서드에 전달할 본문만 보여 줍니다. `bedrock-mantle`의 Messages와 [InvokeModel에서 쓰는 Claude 본문](03a-invoke.md)은 버전과 모델 정보를 넣는 위치가 다릅니다. 지원하지 않는 API는 모델 ID를 바꾸기 전에 경로부터 확인하세요.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　SDK에 넘긴 대화 이력 → 이전 주문 정보가 남는 조건

1. **Skydive에 요청** “이 실습에서 ‘SDK에 넘긴 대화 이력’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 03b-1. 응답 추출’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `1 False`인지 확인하세요. “**이전 주문 정보가 남는 조건**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** Messages에서 답변은 한 문자열인가요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 03b-1. 응답 추출

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
history = ["B-102", "행사 도서입니다."]
for turns in [[], history]:
    request = turns + ["그 책은요?"]
    print(len(request), "B-102" in request)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
1 False
3 True
```

후속 질문만 보낸 경우 주문 단서가 없습니다. 이력 재전송 방식을 택하면 필요한 문장만 남기고 고객 변경 시 이력을 비웁니다.

</details>

### LAB 03b-2. 요청과 설정 읽기

Responses 예시에서만 이전 응답 ID를 넘깁니다. 두 messages 예시에 후속 질문을 이어 붙이려면 어떤 대화가 더 필요한지 적어 보세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 03b
```

<details markdown="1">
<summary>예시 펼치기 · Responses, ChatCompletions, Messages</summary>

**1. 예시 · Responses**

```json
{
  "model": "REPLACE_MODEL_ID",
  "input": "그 책은요?",
  "previous_response_id": "EXAMPLE_RESPONSE_ID"
}
```

**2. 예시 · ChatCompletions**

```json
{
  "model": "REPLACE_MODEL_ID",
  "messages": [
    {
      "role": "user",
      "content": "행사 도서 반품 기한은?"
    }
  ]
}
```

**3. 예시 · Messages**

```json
{
  "model": "REPLACE_MODEL_ID",
  "messages": [
    {
      "role": "user",
      "content": "행사 도서 반품 기한은?"
    }
  ],
  "max_tokens": 128
}
```

</details>

## 6. 제약사항과 주의점

서버 상태 저장과 보존 정책은 엔드포인트마다 다릅니다. 응답 ID를 주문 열람 권한으로 사용하지 않습니다.

## 7. 문제 해결

**같은 질문이 두 번 들어갑니다.** 저장된 응답 연결과 전체 이력 재전송을 동시에 하고 있는지 살펴봅니다.

## 확인 문제

<details markdown="1">
<summary>Messages에서 답변은 한 문자열인가요?</summary>

여러 유형의 블록을 담을 수 있으므로 텍스트 유형을 골라야 합니다.

</details>

[AWS 공식 문서 · OpenAI 및 Anthropic 호환 API](https://docs.aws.amazon.com/bedrock/latest/userguide/apis.html) · [전체 지도](../README.md)

이전 글 [03a InvokeModel 직접 호출](03a-invoke.md) · 다음 글 [03c Bedrock API 키](03c-api-keys.md)
