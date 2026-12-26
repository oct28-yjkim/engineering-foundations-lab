# Bedrock 04b. 더 오래 생각하면 반품 예외를 더 잘 찾을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**모델 추론 설정** · 일반 주문은 기한 한 줄이면 됩니다. 행사와 파손 조건이 겹치는 주문에서는 어떤 규정이 우선하는지 따져야 합니다.

## 1. 쉬운 말로 먼저

- **추론 예산** — 복잡한 문제 해결에 할당하는 처리량
- **지연** — 요청부터 응답까지의 시간

## 2. 구조

**그림 04b-1. 물리 구조: 평가 앱에서 답변 채점표까지**

```mermaid
flowchart TB
    A["평가 앱"] --> B["추론 지원 모델"]
    B --> C["답변 채점표"]
```

**그림 04b-2. 논리 구조: 시간 안에 예외를 맞혔나?**

```mermaid
flowchart LR
    R{"시간 안에 예외를 맞혔나?"} -->|예| Y["후보 유지"]
    R -->|아니요| N["설정 재검토"]
```

## 3. 동작 흐름

**그림 04b-3. 동작 흐름: 사례 분리 · 요청 비교 · 결과 대조**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 추론 지원 모델
    A->>A: 사례 분리
    A->>B: 요청 비교
    B-->>A: 처리 결과
    A->>A: 결과 대조
```

1. **사례 분리** — 단순 기한과 복합 예외를 같은 수로 준비합니다. 판본과 기대 답을 고정합니다.
2. **요청 비교** — 지원 모델의 설정을 확인합니다. 예시는 수동 thinking 예산을 지원하는 Claude용입니다. Converse에서 `additionalModelRequestFields`를 쓰고 출력 한도를 예산보다 크게 잡습니다.
3. **결과 대조** — 문제별 정답, 사용량, 지연을 기록합니다. 예외 정답이 늘어도 상담 시간 한도를 넘는 비율을 함께 봅니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `Converse` |
| 판단 기준 | 시간 안에 예외를 맞혔나? |
| 조건을 충족하면 | 후보 유지 |
| 조건을 충족하지 않으면 | 설정 재검토 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　추론 설정 → 예외 처리 정확도와 추가 비용

1. **Skydive에 요청** “이 실습에서 ‘추론 설정’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 04b-1. 결과 대조’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `basic 0.75 True`인지 확인하세요. “**예외 처리 정확도와 추가 비용**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 짧은 주문만으로 비교해도 될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 04b-1. 결과 대조

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for mode, hits, ms in [("basic", 3, 500), ("deep", 4, 1300)]:
    print(mode, hits / 4, ms <= 1000)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
basic 0.75 True
deep 1.0 False
```

가상 한도 1초에서는 두 번째 설정의 정확도 이득과 지연 손실이 동시에 보입니다. 복합 주문만 별도 경로에 넣어 다시 시험합니다.

</details>

### LAB 04b-2. 요청과 설정 읽기

budget_tokens를 maxTokens와 비교합니다. 예시에서 전체 한도와 추론 예산의 차이는 1,024입니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 04b
```

<details markdown="1">
<summary>예시 펼치기 · Converse</summary>

**1. bedrock-runtime · Converse**

```json
{
  "modelId": "REPLACE_CLAUDE_MODEL_ID",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "text": "행사 도서 반품 기한을 확인해 주세요."
        }
      ]
    }
  ],
  "inferenceConfig": {
    "maxTokens": 2048
  },
  "additionalModelRequestFields": {
    "thinking": {
      "type": "enabled",
      "budget_tokens": 1024
    }
  }
}
```

</details>

## 6. 제약사항과 주의점

모델에 따라 자동 추론만 지원하거나 설정 가능한 범위가 달라집니다. 예시 수치를 모든 모델에 적용하지 마세요.

## 7. 문제 해결

**추론 설정이 거절됩니다.** 모델 버전이 수동 예산을 받는지, 샘플링 설정이 충돌하는지 확인합니다.

## 확인 문제

<details markdown="1">
<summary>짧은 주문만으로 비교해도 될까요?</summary>

추론 이득이 나타날 수 있는 예외 주문을 분리해야 합니다.

</details>

[AWS 공식 문서 · 모델 추론 설정](https://docs.aws.amazon.com/bedrock/latest/userguide/inference-reasoning.html) · [전체 지도](../README.md)

이전 글 [04a 응답 스트리밍](04a-stream.md) · 다음 글 [05a Prompt Management](05a-prompt-version.md)
