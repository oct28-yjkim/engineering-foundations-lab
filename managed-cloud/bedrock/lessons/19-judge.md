# Bedrock 19. 심사 모델이 좋아한 답을 상담원은 왜 반려했을까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**모델 평가와 LLM 심사** · 문체는 친절하지만 반품 기한이 틀린 답이 있습니다. 자동 검사와 사람, 심사 모델이 같은 기준으로 채점하는지 확인합니다.

## 1. 쉬운 말로 먼저

- **평가 기준표** — 정답과 감점 조건을 구체적으로 적은 문서
- **불일치** — 같은 답을 서로 다르게 판정한 사례

## 2. 구조

**그림 19-1. 물리 구조: 두 모델의 답변에서 검토자까지**

```mermaid
flowchart TB
    A["두 모델의 답변"] --> B["Bedrock 모델 평가"]
    B --> C["검토자"]
```

**그림 19-2. 논리 구조: 사람과 심사 결과가 일치하나?**

```mermaid
flowchart LR
    R{"사람과 심사 결과가 일치하나?"} -->|예| Y["집계 포함"]
    R -->|아니요| N["원문 재검토"]
```

## 3. 동작 흐름

**그림 19-3. 동작 흐름: 표본 고정 · 심사 실행 · 재심 목록**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock 모델 평가
    A->>A: 표본 고정
    A->>B: 심사 실행
    B-->>A: 처리 결과
    A->>A: 재심 목록
```

1. **표본 고정** — 같은 질문으로 두 모델의 답을 생성하고 모델 이름을 가립니다. 기한·금액은 정답표로 자동 대조하고 문체는 별도 항목으로 둡니다.
2. **심사 실행** — 콘솔의 모델 평가에서 지원되는 자동 평가 또는 LLM 심사를 고릅니다. 사용한 데이터와 심사 모델, 기준표 버전을 기록합니다. 사람에게도 같은 답변과 기준을 제공합니다.
3. **재심 목록** — 판정이 다른 질문을 추려 원문과 함께 재검토합니다. 답변 순서를 바꿔 제시하고 선택이 뒤집히는지도 기록합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `ListEvaluationJobs` · `rubric` |
| 판단 기준 | 사람과 심사 결과가 일치하나? |
| 조건을 충족하면 | 집계 포함 |
| 조건을 충족하지 않으면 | 원문 재검토 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　심사 모델과 상담원의 점수 → 재검토할 질문 번호

1. **Skydive에 요청** “이 실습에서 ‘심사 모델과 상담원의 점수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 19-1. 재심 목록’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `[2]`인지 확인하세요. “**재검토할 질문 번호**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 문체 점수가 기한 오류를 상쇄해도 될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 19-1. 재심 목록

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
human = [1,0,1,0]
judge = [1,1,1,0]
print([i for i, pair in enumerate(zip(human, judge, strict=True), 1) if pair[0] != pair[1]])
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
[2]
```

두 번째 답변만 재심 대상입니다. 심사 모델이 틀렸다고 확정하기 전 사람의 기준 적용 오류도 확인합니다.

</details>

### LAB 19-2. 요청과 설정 읽기

필수 항목과 선호 항목을 나눠 적었습니다. 심사자가 둘을 한 점수로 합치면 어떤 오류를 놓칠지 따져 보세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 19
```

<details markdown="1">
<summary>예시 펼치기 · ListEvaluationJobs, rubric</summary>

**1. bedrock · ListEvaluationJobs**

```json
{
  "nameContains": "blind-review",
  "maxResults": 5
}
```

**2. 예시 · rubric**

```json
{
  "mandatory": [
    "correct_deadline",
    "correct_amount"
  ],
  "preference": [
    "clear_explanation"
  ],
  "blind": true
}
```

</details>

## 6. 제약사항과 주의점

실제 비교에서는 사례 키를 먼저 맞춥니다. 같은 모델 계열이나 긴 답변에 치우치는지 점검하세요.

## 7. 문제 해결

**심사 순서에 따라 승자가 달라집니다.** 무작위 순서로 다시 평가하고 양쪽 결과를 보존합니다.

## 확인 문제

<details markdown="1">
<summary>문체 점수가 기한 오류를 상쇄해도 될까요?</summary>

필수 정답 조건과 선호 항목을 분리합니다.

</details>

[AWS 공식 문서 · 모델 평가와 LLM 심사](https://docs.aws.amazon.com/bedrock/latest/userguide/evaluation.html) · [전체 지도](../README.md)

이전 글 [18b Bedrock RAG 평가 작업](18b-rag-jobs.md) · 다음 글 [20a Bedrock Guardrails](20a-guardrail-policy.md)
