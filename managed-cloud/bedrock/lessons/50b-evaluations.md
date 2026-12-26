# Bedrock 50b. 정답률이 올랐는데 배포를 멈춘 이유는 뭘까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Evaluations와 Optimization** · 새 지시문으로 반품 기한 정답이 한 건 늘었습니다. 하지만 담당하지 않는 주문도 읽었습니다. 정답 건수만 비교하면 이 변화를 놓칩니다.

## 1. 쉬운 말로 먼저

- **Evaluator** — 응답이나 실행 경로를 채점하는 기준
- **Recommendation** — 실패 기록에서 도출한 지침이나 도구 설명의 수정안

## 2. 구조

**그림 50b-1. 물리 구조: 평가용 실행 기록에서 Optimization 후보까지**

```mermaid
flowchart TB
    A["평가용 실행 기록"] --> B["AgentCore Evaluations"]
    B --> C["Optimization 후보"]
```

**그림 50b-2. 논리 구조: 정확도 향상과 권한 준수를 모두 만족하나?**

```mermaid
flowchart LR
    R{"정확도 향상과 권한 준수를 모두 만족하나?"} -->|예| Y["제한된 비교 실험"]
    R -->|아니요| N["기존 버전 유지"]
```

## 3. 동작 흐름

**그림 50b-3. 동작 흐름: 실패 수집 · 수정안 만들기 · 재검사**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as AgentCore Evaluations
    A->>A: 실패 수집
    A->>B: 수정안 만들기
    B-->>A: 처리 결과
    A->>A: 재검사
```

1. **실패 수집** — 저장한 trace를 온디맨드 또는 배치로 평가합니다. 기한 정답과 허용한 도구 경로를 각각 채점하고 원문에서 민감정보를 제거합니다.
2. **수정안 만들기** — 목표 평가 기준과 실패 기록을 이용해 Recommendations로 지시문 또는 도구 설명 후보를 만듭니다. 모델과 나머지 설정은 고정하고 구성 버전을 나눕니다.
3. **재검사** — 수정에 쓰지 않은 주문 세트로 두 버전을 비교합니다. 권한 검사를 통과한 후보만 Gateway의 A/B 비교 대상으로 삼고 온라인 평가 결과와 표본 크기를 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GetBatchEvaluation` · `GetRecommendation` |
| 판단 기준 | 정확도 향상과 권한 준수를 모두 만족하나? |
| 조건을 충족하면 | 제한된 비교 실험 |
| 조건을 충족하지 않으면 | 기존 버전 유지 |

[AgentCore Evaluations](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/evaluations.html)에서 사용할 수 있는 평가 범위를 먼저 확인하세요. [Browser 08강](../../../ai-agents/agentcore-browser/lessons/08-return-draft.md)의 중복 저장도 배포 중단 조건에 넣을 수 있습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　정답률 외의 배포 조건 → 재검사할 실패 사례와 보류 근거

1. **Skydive에 요청** “이 실습에서 ‘정답률 외의 배포 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 50b-1. 재검사’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `A 0.75 hold`인지 확인하세요. “**재검사할 실패 사례와 보류 근거**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** C를 바로 전체 고객에게 적용해도 되나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 50b-1. 재검사

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for version, correct, unauthorized in [("A", 3, 0), ("B", 4, 1), ("C", 4, 0)]:
    candidate = correct > 3 and unauthorized == 0
    print(version, correct / 4, "test" if candidate else "hold")
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
A 0.75 hold
B 1.0 hold
C 1.0 test
```

A는 기준선입니다. B는 네 건 모두 정답이지만 권한 위반이 한 번 있어 제외됩니다. C만 추가 실험 대상으로 남습니다. 네 건으로 배포 효과를 확정할 수는 없습니다.

</details>

### LAB 50b-2. 요청과 설정 읽기

실행 기록의 평가 작업 ID와 개선 제안 ID가 다릅니다. 둘을 같은 실험의 별도 열에 보관합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 50b
```

<details markdown="1">
<summary>예시 펼치기 · GetBatchEvaluation, GetRecommendation</summary>

**1. bedrock-agentcore · GetBatchEvaluation**

```json
{
  "batchEvaluationId": "batch-0123456789"
}
```

**2. bedrock-agentcore · GetRecommendation**

```json
{
  "recommendationId": "rec-0123456789"
}
```

</details>

## 6. 제약사항과 주의점

지침 개선과 권한 집행을 분리합니다. 평가 모델의 높은 점수도 서버 측 권한 검사를 대신할 수 없습니다.

## 7. 문제 해결

**개발 세트에서만 개선됩니다.** 같은 주문이 양쪽에 섞였는지 확인하고 새로운 예외와 다른 사용자 사례를 따로 평가합니다.

## 확인 문제

<details markdown="1">
<summary>C를 바로 전체 고객에게 적용해도 되나요?</summary>

작은 회귀 검사만 통과했습니다. 추가 표본과 중단 기준을 정해 제한된 비교부터 합니다.

</details>

[AWS 공식 문서 · Evaluations와 Optimization](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/optimization.html) · [전체 지도](../README.md)

이전 글 [50a Observability](50a-observability.md) · 다음 글 [학습 지도](../README.md)
