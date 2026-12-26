# Bedrock 18a. 근거를 반만 찾았는데 정답이 나왔다면요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**RAG 평가 지표** · 모델이 기한과 반송료를 모두 맞혔지만 검색 결과에는 기한만 들어 있었습니다. 다음 주문에서도 같은 답을 믿을 수 있는지 평가합니다.

## 1. 쉬운 말로 먼저

- **ContextCoverage** — 필요한 근거를 검색 문맥이 얼마나 포괄하는지 보는 지표
- **Faithfulness** — 생성된 주장이 검색한 문맥으로 뒷받침되는지 보는 지표

## 2. 구조

**그림 18a-1. 물리 구조: 정답 자료에서 사례별 결과까지**

```mermaid
flowchart TB
    A["정답 자료"] --> B["Bedrock RAG 평가"]
    B --> C["사례별 결과"]
```

**그림 18a-2. 논리 구조: 필수 조항이 모두 검색됐나?**

```mermaid
flowchart LR
    R{"필수 조항이 모두 검색됐나?"} -->|예| Y["답변 근거 평가"]
    R -->|아니요| N["검색 단계 점검"]
```

## 3. 동작 흐름

**그림 18a-3. 동작 흐름: 정답표 작성 · 지표 배치 · 인용 분리**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock RAG 평가
    A->>A: 정답표 작성
    A->>B: 지표 배치
    B-->>A: 처리 결과
    A->>A: 인용 분리
```

1. **정답표 작성** — 질문별로 필수 원문과 기대 답을 따로 저장합니다. 검색 전용의 `Builtin.ContextCoverage`에는 정답 문맥을 준비합니다.
2. **지표 배치** — 불필요한 조각은 ContextRelevance로 봅니다. 검색·생성 평가에서는 `Builtin.Correctness`와 Faithfulness를 나눠 선택합니다.
3. **인용 분리** — 인용이 붙은 조항의 정확성은 CitationPrecision, 출처가 필요한 주장 중 빠진 부분은 CitationCoverage로 살핍니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `evaluationMetrics` |
| 판단 기준 | 필수 조항이 모두 검색됐나? |
| 조건을 충족하면 | 답변 근거 평가 |
| 조건을 충족하지 않으면 | 검색 단계 점검 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　검색해 온 조항 → 검색 범위와 최종 답변의 정확도

1. **Skydive에 요청** “이 실습에서 ‘검색해 온 조항’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 18a-1. 인용 분리’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `0.5 True False`인지 확인하세요. “**검색 범위와 최종 답변의 정확도**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 정답 여부와 충실성을 왜 나누나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 18a-1. 인용 분리

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
gold = {"days","shipping"}
found = {"days","address"}
answer = {"days","shipping"}
print(len(found & gold) / len(gold), answer == gold, answer <= found)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
0.5 True False
```

필수 항목 절반만 확보했습니다. 답변 항목이 기대 목록과 같아도 반송료는 제공한 원문에서 설명할 수 없습니다.

</details>

### LAB 18a-2. 요청과 설정 읽기

검색 전용 목록과 답변 목록을 교환하면 어떤 지표에 필요한 자료가 사라질지 살펴봅니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 18a
```

<details markdown="1">
<summary>예시 펼치기 · evaluationMetrics</summary>

**1. 예시 · evaluationMetrics**

```json
{
  "retrieval": [
    "Builtin.ContextRelevance",
    "Builtin.ContextCoverage"
  ],
  "generation": [
    "Builtin.Correctness",
    "Builtin.Faithfulness",
    "Builtin.CitationPrecision",
    "Builtin.CitationCoverage"
  ]
}
```

</details>

## 6. 제약사항과 주의점

집합 비교는 누락을 보여 주는 교재용 계산입니다. 실제 Bedrock 심사 점수와 동일한 공식으로 해석하지 마세요.

## 7. 문제 해결

**문맥 포괄성 평가가 진행되지 않습니다.** 데이터에 기준 문맥이 있는지와 작업 유형을 확인합니다.

## 확인 문제

<details markdown="1">
<summary>정답 여부와 충실성을 왜 나누나요?</summary>

우연히 정답을 생성한 경우를 찾기 위해서입니다.

</details>

[AWS 공식 문서 · RAG 평가 지표](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-evaluation-metrics.html) · [전체 지도](../README.md)

이전 글 [17 Agentic Retrieval](17-agentic.md) · 다음 글 [18b Bedrock RAG 평가 작업](18b-rag-jobs.md)
