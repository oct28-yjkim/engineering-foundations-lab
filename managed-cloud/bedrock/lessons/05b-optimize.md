# Bedrock 05b. 지시문을 고친 효과와 모델을 바꾼 효과를 어떻게 나눌까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**프롬프트 최적화** · 새 모델과 새 지시문으로 한꺼번에 교체한 뒤 정답이 두 건 늘었습니다. 어디에서 개선됐는지 알기 위해 조합 하나를 더 시험합니다.

## 1. 쉬운 말로 먼저

- **단순 최적화** — 짧은 지시문 한 건을 대상 모델에 맞게 다시 쓰기
- **고급 최적화** — 정답과 평가 기준으로 후보를 반복 비교

## 2. 구조

**그림 05b-1. 물리 구조: 평가 데이터에서 독립 시험 세트까지**

```mermaid
flowchart TB
    A["평가 데이터"] --> B["프롬프트 최적화"]
    B --> C["독립 시험 세트"]
```

**그림 05b-2. 논리 구조: 기존 조건보다 개선됐나?**

```mermaid
flowchart LR
    R{"기존 조건보다 개선됐나?"} -->|예| Y["후보 저장"]
    R -->|아니요| N["기존 설정 유지"]
```

## 3. 동작 흐름

**그림 05b-3. 동작 흐름: 기준선 기록 · 조건 분리 · 독립 검증**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 프롬프트 최적화
    A->>A: 기준선 기록
    A->>B: 조건 분리
    B-->>A: 처리 결과
    A->>A: 독립 검증
```

1. **기준선 기록** — 모델 A와 기존 지시문의 정답 수와 지연을 남깁니다. 단순 최적화에서는 `OptimizePrompt`에 원문과 대상 모델을 전달하고 결과를 검토합니다.
2. **조건 분리** — 모델 B에 기존 문구를 먼저 적용하고 다음에 후보를 넣습니다. 고급 최적화는 별도의 평가 데이터와 정답, 채점 기준을 설정해 작업 결과를 비교합니다.
3. **독립 검증** — 최적화에 쓰지 않은 일반·행사 주문을 넣고 오답이 늘어난 유형을 확인합니다. 채택할 문구만 새 버전으로 저장합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `OptimizePrompt` |
| 판단 기준 | 기존 조건보다 개선됐나? |
| 조건을 충족하면 | 후보 저장 |
| 조건을 충족하지 않으면 | 기존 설정 유지 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　한 번에 바꾼 요소 → 모델과 지시문 각각의 효과

1. **Skydive에 요청** “이 실습에서 ‘한 번에 바꾼 요소’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 05b-1. 독립 검증’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `model 1 rewrite 1`인지 확인하세요. “**모델과 지시문 각각의 효과**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 최적화가 끝나면 운영 문구도 바뀌나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 05b-1. 독립 검증

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
a_old, b_old, b_new = 6, 7, 8
print("model", b_old - a_old, "rewrite", b_new - b_old)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
model 1 rewrite 1
```

두 건 중 한 건은 문구를 바꾸기 전부터 개선됐습니다. 반대 순서의 효과까지 보려면 모델 A와 새 문구 조합도 추가합니다.

</details>

### LAB 05b-2. 요청과 설정 읽기

textPrompt.text를 보존하고 targetModelId만 바꾼 실험과 그 반대 실험을 구분해 보세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 05b
```

<details markdown="1">
<summary>예시 펼치기 · OptimizePrompt</summary>

**1. bedrock-agent-runtime · OptimizePrompt**

```json
{
  "input": {
    "textPrompt": {
      "text": "주문과 같은 규정 버전에서 반품 기한만 답하세요."
    }
  },
  "targetModelId": "REPLACE_MODEL_ID"
}
```

</details>

## 6. 제약사항과 주의점

비교 대상과 심사 모델이 같은 경우 편향이 생길 수 있습니다. 금액과 기한은 별도 정답표로 검산하세요.

## 7. 문제 해결

**개발 데이터에서만 점수가 높습니다.** 중복 질문과 정답 노출을 점검하고 주문별로 분리해 다시 평가합니다.

## 확인 문제

<details markdown="1">
<summary>최적화가 끝나면 운영 문구도 바뀌나요?</summary>

후보를 검토하고 운영에서 참조할 버전을 직접 선택합니다.

</details>

[AWS 공식 문서 · 프롬프트 최적화](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-optimization-migration.html) · [전체 지도](../README.md)

이전 글 [05a Prompt Management](05a-prompt-version.md) · 다음 글 [06a 문서 한 건으로 질문하기](06a-one-document.md)
