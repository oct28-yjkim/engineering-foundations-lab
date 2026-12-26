# Bedrock 04a. 첫 글자와 마지막 글자 사이에는 어떤 일이 있을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**응답 스트리밍** · 상담 창에 ‘3’이 먼저 나오고 ‘일’이 나중에 도착했습니다. 첫 네트워크 이벤트를 첫 답변 시각으로 기록하면 체감 속도를 잘못 계산합니다.

## 1. 쉬운 말로 먼저

- **델타** — 한 번에 추가되는 내용 조각
- **첫 텍스트 지연** — 전송부터 첫 비어 있지 않은 글자까지 걸린 시간

## 2. 구조

**그림 04a-1. 물리 구조: 웹 상담 창에서 이벤트 소비자까지**

```mermaid
flowchart TB
    A["웹 상담 창"] --> B["ConverseStream"]
    B --> C["이벤트 소비자"]
```

**그림 04a-2. 논리 구조: 정상 종료 이벤트가 있었나?**

```mermaid
flowchart LR
    R{"정상 종료 이벤트가 있었나?"} -->|예| Y["답변 확정"]
    R -->|아니요| N["부분 응답 표시"]
```

## 3. 동작 흐름

**그림 04a-3. 동작 흐름: 시각 기록 · 조각 조립 · 완료 판정**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as ConverseStream
    A->>A: 시각 기록
    A->>B: 조각 조립
    B-->>A: 처리 결과
    A->>A: 완료 판정
```

1. **시각 기록** — 요청 직전 단조 시계를 읽습니다. Boto3의 ConverseStream 응답에서 `stream`을 순회합니다. 시작 이벤트에는 아직 본문이 없을 수 있습니다.
2. **조각 조립** — `contentBlockDelta.delta.text`만 화면에 더합니다. 도구 인자 조각은 블록별로 분리합니다. InvokeModelWithResponseStream은 `body`의 `chunk.bytes`를 모델별 규격으로 해석합니다.
3. **완료 판정** — `messageStop.stopReason`을 확인하고 metadata의 사용량과 스트림 종료 시각을 기록합니다. 연결 오류가 나면 이전 부분을 확정하지 않습니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `ConverseStream` · `InvokeModelWithResponseStream` |
| 판단 기준 | 정상 종료 이벤트가 있었나? |
| 조건을 충족하면 | 답변 확정 |
| 조건을 충족하지 않으면 | 부분 응답 표시 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　스트림 이벤트 순서 → 첫 응답과 완료를 구별하는 신호

1. **Skydive에 요청** “이 실습에서 ‘스트림 이벤트 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 04a-1. 완료 판정’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `120 310 3일`인지 확인하세요. “**첫 응답과 완료를 구별하는 신호**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 첫 글자만 빨라지면 총시간도 줄까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 04a-1. 완료 판정

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
events = [(30, ""), (120, "3"), (260, "일"), (310, "")]
first = next(t for t, part in events if part)
print(first, events[-1][0], "".join(p for t, p in events))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
120 310 3일
```

전송을 0ms로 놓은 예시입니다. 첫 이벤트 30ms와 글자가 보이는 120ms가 다릅니다. 310ms는 마지막 이벤트 시각입니다.

</details>

### LAB 04a-2. 요청과 설정 읽기

첫 요청의 messages와 두 번째 요청의 body를 비교하세요. 수신할 이벤트를 읽는 방식도 달라집니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 04a
```

<details markdown="1">
<summary>예시 펼치기 · ConverseStream, InvokeModelWithResponseStream</summary>

**1. bedrock-runtime · ConverseStream**

```json
{
  "modelId": "REPLACE_MODEL_ID",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "text": "행사 도서 반품 기한을 확인해 주세요."
        }
      ]
    }
  ]
}
```

**2. bedrock-runtime · InvokeModelWithResponseStream**

```json
{
  "modelId": "REPLACE_MODEL_ID",
  "contentType": "application/json",
  "body": "{\"anthropic_version\":\"bedrock-2023-05-31\",\"max_tokens\":128,\"messages\":[{\"role\":\"user\",\"content\":\"행사 도서 반품 기한은?\"}]}"
}
```

</details>

## 6. 제약사항과 주의점

임의의 바이트 조각을 즉시 문자로 바꾸면 경계에서 깨질 수 있습니다. SDK가 해석하는 이벤트와 모델 고유 단위를 구분하세요.

## 7. 문제 해결

**화면에는 끝까지 나왔지만 완료 표시가 없습니다.** 종료 사유와 스트림 예외, 앱의 응답 버퍼링을 확인합니다.

## 확인 문제

<details markdown="1">
<summary>첫 글자만 빨라지면 총시간도 줄까요?</summary>

생성 속도와 뒷부분 처리가 느리면 총시간은 그대로일 수 있습니다.

</details>

[AWS 공식 문서 · 응답 스트리밍](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) · [전체 지도](../README.md)

이전 글 [03c Bedrock API 키](03c-api-keys.md) · 다음 글 [04b 모델 추론 설정](04b-reasoning.md)
