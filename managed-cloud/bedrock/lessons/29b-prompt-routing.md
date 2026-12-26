# Bedrock 29b. 짧은 질문도 큰 모델에 보내야 할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Intelligent Prompt Routing** · 기한을 묻는 단순 질문과 계약 예외를 비교하는 질문이 섞여 있습니다. 작은 모델을 더 많이 쓰면 비용과 정답률이 어떻게 달라지는지 봅니다.

## 1. 쉬운 말로 먼저

- **라우터** — 요청을 평가해 같은 계열의 지원 모델 중 하나를 선택
- **대체 모델** — 구성한 라우팅 기준에 따른 기본 선택 대상

## 2. 구조

**그림 29b-1. 물리 구조: 고객 질문에서 선택된 모델까지**

```mermaid
flowchart TB
    A["고객 질문"] --> B["Intelligent Prompt Routing"]
    B --> C["선택된 모델"]
```

**그림 29b-2. 논리 구조: 언어별 목표를 충족하나?**

```mermaid
flowchart LR
    R{"언어별 목표를 충족하나?"} -->|예| Y["비교 범위 확대"]
    R -->|아니요| N["기존 모델 유지"]
```

## 3. 동작 흐름

**그림 29b-3. 동작 흐름: 기준선 만들기 · 라우터 호출 · 언어별 검토**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Intelligent Prompt Routing
    A->>A: 기준선 만들기
    A->>B: 라우터 호출
    B-->>A: 처리 결과
    A->>A: 언어별 검토
```

1. **기준선 만들기** — 지원 모델 계열에서 비교할 두 모델을 확인합니다. 기한과 파손 예외를 한국어와 영어로 각각 준비해 기준 모델의 정답과 사용량을 기록합니다.
2. **라우터 호출** — 기본 또는 직접 구성한 라우터의 ARN, 후보와 대체 모델, 품질 차이 기준을 확인합니다. 지원하는 추론 요청의 modelId로 라우터 ARN을 사용합니다.
3. **언어별 검토** — 호출 로그와 라우팅 정보를 바탕으로 선택 모델별 비용과 오답을 연결합니다. 영어에 최적화된 기능이므로 한국어 결과를 별도 승인 조건으로 둡니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GetPromptRouter` · `Converse` |
| 판단 기준 | 언어별 목표를 충족하나? |
| 조건을 충족하면 | 비교 범위 확대 |
| 조건을 충족하지 않으면 | 기존 모델 유지 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　언어별 요청 분포 → 품질을 유지하는 모델 선택

1. **Skydive에 요청** “이 실습에서 ‘언어별 요청 분포’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 29b-1. 언어별 검토’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `ko 0.8 19`인지 확인하세요. “**품질을 유지하는 모델 선택**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 질문 길이만으로 모델을 고르나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 29b-1. 언어별 검토

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for lang, hits, cheap in [("ko",8,7),("en",10,6)]:
    print(lang, hits / 10, cheap + (10 - cheap) * 4)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
ko 0.8 19
en 1.0 22
```

가상 단가 1과 4로 계산하면 한국어 표본은 비용이 더 낮지만 2건이 틀립니다. 비용만 비교하면 이 차이를 놓칩니다.

</details>

### LAB 29b-2. 요청과 설정 읽기

두 요청에 들어간 라우터 ARN이 같은지 확인하고 실제로 선택된 모델 ID는 응답과 호출 기록에서 찾으세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 29b
```

<details markdown="1">
<summary>예시 펼치기 · GetPromptRouter, Converse</summary>

**1. bedrock · GetPromptRouter**

```json
{
  "promptRouterArn": "arn:aws:bedrock:us-west-2:123456789012:default-prompt-router/example-router"
}
```

**2. bedrock-runtime · Converse**

```json
{
  "modelId": "arn:aws:bedrock:us-west-2:123456789012:default-prompt-router/example-router",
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

</details>

## 6. 제약사항과 주의점

서점의 정답률과 라우터가 예측한 품질 차이는 서로 다른 값입니다. 모델 계열과 지원 API를 확인하세요.

## 7. 문제 해결

**라우터를 사용한 뒤 한국어 성능이 떨어졌습니다.** 예외 질문을 분리하고 같은 질문의 기준 모델 결과와 비교합니다.

## 확인 문제

<details markdown="1">
<summary>질문 길이만으로 모델을 고르나요?</summary>

실습은 사후 분석입니다. 실제 라우터는 응답 품질을 예측합니다.

</details>

[AWS 공식 문서 · Intelligent Prompt Routing](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-routing.html) · [전체 지도](../README.md)

이전 글 [29a LiteLLM과 Bedrock 연결](29a-litellm.md) · 다음 글 [29c Bedrock Gateway 및 Smart Routing · 제한 미리보기](29c-smart-routing.md)
