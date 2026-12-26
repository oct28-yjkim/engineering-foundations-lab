# Bedrock 05a. 지시문 한 줄을 바꾼 뒤 이전 답을 재현하려면요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Prompt Management** · 같은 B-102에 어제는 7일, 오늘은 3일이라고 답했습니다. 모델과 규정집이 같다면 지시문 버전을 비교해 봅니다.

## 1. 쉬운 말로 먼저

- **변수** — 주문에 따라 채울 자리
- **버전** — 특정 시점에 고정한 프롬프트

## 2. 구조

**그림 05a-1. 물리 구조: 작성자에서 상담 앱까지**

```mermaid
flowchart TB
    A["작성자"] --> B["Prompt Management"]
    B --> C["상담 앱"]
```

**그림 05a-2. 논리 구조: 버전과 입력을 기록했나?**

```mermaid
flowchart LR
    R{"버전과 입력을 기록했나?"} -->|예| Y["같은 조건으로 재시험"]
    R -->|아니요| N["비교 보류"]
```

## 3. 동작 흐름

**그림 05a-3. 동작 흐름: 초안 작성 · 버전 고정 · 고정 호출**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Prompt Management
    A->>A: 초안 작성
    A->>B: 버전 고정
    B-->>A: 처리 결과
    A->>A: 고정 호출
```

1. **초안 작성** — 콘솔에서 프롬프트를 만들고 `{{kind}}`와 `{{version}}`을 넣습니다. 변형별 모델과 설정을 고르고 미리보기로 입력을 시험합니다.
2. **버전 고정** — 초안을 저장하고 `CreatePromptVersion`으로 버전을 만듭니다. 변경 전후의 번호를 기록한 뒤 `GetPrompt`로 해당 버전의 템플릿과 모델 설정을 대조합니다.
3. **고정 호출** — Converse의 modelId에 버전이 포함된 프롬프트 ARN을 주고 `promptVariables`로 값을 보냅니다. 같은 질문과 문서로 회귀 검사를 실행합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `CreatePromptVersion` · `GetPrompt` · `Converse` |
| 판단 기준 | 버전과 입력을 기록했나? |
| 조건을 충족하면 | 같은 조건으로 재시험 |
| 조건을 충족하지 않으면 | 비교 보류 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　고정한 지시문 버전 → 이전 요청을 재현할 수 있는 조건

1. **Skydive에 요청** “이 실습에서 ‘고정한 지시문 버전’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 05a-1. 고정 호출’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `1 sale`인지 확인하세요. “**이전 요청을 재현할 수 있는 조건**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 변수에 주문별 비밀값을 넣어도 될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 05a-1. 고정 호출

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for v, template in [(1,"{kind}"), (2,"{kind} v{version}")]:
    print(v, template.format(kind="sale", version=2))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
1 sale
2 sale v2
```

첫 지시문에서는 행사 여부만 복원됩니다. 두 번째부터 판본까지 전달합니다. Python 치환은 두 템플릿의 차이를 보는 예입니다.

</details>

### LAB 05a-2. 요청과 설정 읽기

두 번째 요청의 promptVersion과 세 번째 ARN 끝 숫자를 맞춰 보세요. 두 값이 다르면 비교 기준이 달라집니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 05a
```

<details markdown="1">
<summary>예시 펼치기 · CreatePromptVersion, GetPrompt, Converse</summary>

**1. bedrock-agent · CreatePromptVersion**

```json
{
  "promptIdentifier": "EXAMPLE123",
  "description": "행사 규정 판본 명시"
}
```

**2. bedrock-agent · GetPrompt**

```json
{
  "promptIdentifier": "EXAMPLE123",
  "promptVersion": "2"
}
```

**3. bedrock-runtime · Converse**

```json
{
  "modelId": "arn:aws:bedrock:us-west-2:123456789012:prompt/EXAMPLE123:2",
  "promptVariables": {
    "kind": {
      "text": "sale"
    },
    "version": {
      "text": "2"
    }
  }
}
```

</details>

## 6. 제약사항과 주의점

관리 프롬프트를 쓰는 Converse 요청에서는 system, inferenceConfig 등 일부 필드를 프롬프트 쪽에서 정의해야 합니다.

## 7. 문제 해결

**새 문구가 반영되지 않습니다.** 초안만 저장했는지 확인하고 실제 호출에 쓰인 ARN의 마지막 버전 번호를 봅니다.

## 확인 문제

<details markdown="1">
<summary>변수에 주문별 비밀값을 넣어도 될까요?</summary>

답변에 필요한 속성만 전달하고 원문 로그 범위를 점검합니다.

</details>

[AWS 공식 문서 · Prompt Management](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-management.html) · [전체 지도](../README.md)

이전 글 [04b 모델 추론 설정](04b-reasoning.md) · 다음 글 [05b 프롬프트 최적화](05b-optimize.md)
