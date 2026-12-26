# Bedrock 20. 상담 메모를 모델에 보내도 될까요?

[11강](./11-citations.md) ← [서점 상담 실습](../README.md#practice) → [21강](./21-grounding.md)

고객이 메모에 답변을 받을 이메일 주소를 남겼습니다. 반품 기한을 정하는 데 이메일 주소가 필요할까요? 가상 주소 하나를 넣고, 어떤 경우에 다음 단계로 보낼지 결정해 봅니다.

**로컬 실습** · [결과 바로 보기](#result) · [기본 문제](../labs/basics.md#local-20) · [실습 환경](../environment.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 이번 주문에서 확인할 것 |
| --- | --- | --- |
| ApplyGuardrail | 별도 검사 창구 | 모델 생성을 요청하지 않고 정책을 적용한다. |
| 정책 버전 | 적용한 규칙 묶음 | 같은 문장을 어떤 규칙으로 검사했는지 남긴다. |
| 개입 | 검사 결과에 따른 조치 | 차단 또는 익명화 여부를 살핀다. |

## 2. 구조

**그림 20-1. 물리 구조: 입력 검사를 먼저 요청하는 구조**

```mermaid
flowchart TB
    U["가상 고객 메모"] --> A["상담 서버"]
    A -->|입력 검사| G["Bedrock Guardrails"]
    G -->|판정| A
```

**그림 20-2. 논리 구조: 이 예제의 보수적인 처리 기준**

```mermaid
flowchart LR
    A["정책 판정"] -->|NONE| C["다음 업무 검사"]
    A -->|개입 또는 누락| H["원문 전달 보류"]
```

데이터를 최소화하려면 반품 규정 검색에 불필요한 메모를 처음부터 제외하세요. 메모 자체를 분석할 필요가 있을 때는 별도의 입력 검사를 둘 수 있습니다. 이때도 AWS 검사 API로 보낸 텍스트는 외부 서비스에서 처리됩니다.

## 3. 동작 흐름

**그림 20-3. 동작 흐름: 검사 결과에 따른 원문 처리**

```mermaid
sequenceDiagram
    autonumber
    participant S as 상담 서버
    participant G as Guardrails
    S->>G: INPUT과 가상 메모
    G-->>S: action 및 assessments
    S->>S: 원문 전달 여부 결정
```

응답의 `action`은 상위 판정입니다. `GUARDRAIL_INTERVENED`에는 민감정보 익명화도 포함될 수 있습니다. 이 서점은 개입하면 원문을 넘기지 않습니다. 익명화된 문장을 활용하려면 `assessments`와 `outputs`를 검증하는 별도 처리가 필요합니다.

## 4. 기능 한눈에

| 확인할 대상 | 필드 또는 함수 | 해석 |
| --- | --- | --- |
| 검사 방향 | `source=INPUT` | 고객 입력 검사 |
| 정책 | `guardrailIdentifier`와 `guardrailVersion` | 미리 준비한 정책 선택 |
| 결과 | `action` | 이 예제는 NONE일 때만 다음 단계로 이동 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　보호 장치가 돌려준 조치 → 계속 처리하거나 멈추는 경로

1. **Skydive에 요청** “이 실습에서 ‘보호 장치가 돌려준 조치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 20-1. 정상·개입·누락 세 가지 판정’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `action=NONE route=continue`인지 확인하세요. “**계속 처리하거나 멈추는 경로**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** ApplyGuardrail에 모델 ID가 필요한가요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 20-1. 정상·개입·누락 세 가지 판정

분기 코드만 시험합니다. 실제 이메일 탐지율을 측정하는 실험과 구분하세요.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 20
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Python 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
action=NONE route=continue
action=GUARDRAIL_INTERVENED route=hold
action=missing route=hold
```

세 번째는 응답에서 판정을 얻지 못한 경우입니다. 정책에서 개입하지 않았다고 확인된 경우와 분리해 원문 전달을 보류했습니다.

</details>

### LAB 20-2. ApplyGuardrail 요청 읽기

요청에는 가상의 `reader@example.org`만 사용했습니다. `source`와 정책 버전 필드를 확인합니다.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 20 --request
```

AWS에서 비교하려면 민감정보 정책에 이메일을 추가한 연습용 버전을 사용합니다. 탐지, 익명화, 차단 설정에 따라 결과가 다를 수 있습니다. 테스트 보고서에는 가상의 사례 ID와 상위 판정, 적용 버전만 남겨 보세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| NONE의 범위 | 구성한 정책에서 개입하지 않음 | 주문 열람 권한을 추가 확인 |
| 네트워크 오류 | 검사 응답 없음 | 원문을 우회 전송하지 않는다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
| --- | --- | --- |
| 예상한 개입이 없음 | 다른 정책 버전을 호출 | ID와 버전, 민감정보 설정 대조 |
| 차단 뒤 다음 단계로 원문이 넘어감 | 원문과 처리 결과 혼용 | 다음 단계의 입력 출처를 점검 |

## 확인 문제

<details>
<summary>ApplyGuardrail에 모델 ID가 필요한가요?</summary>
<p>이 독립 검사에는 정책 식별자와 버전을 사용합니다.</p>
</details>

<details>
<summary>개입이 항상 차단인가요?</summary>
<p>익명화일 수도 있습니다.</p>
</details>

<details>
<summary>응답이 비었을 때 예제는요?</summary>
<p>hold로 보류합니다.</p>
</details>

[문서 속 지시를 다룬 RAG 47편](../../../ai-agents/rag/lessons/47-injection.md)에서 입력 경로를 더 살펴보세요. 다음 글은 모델이 만든 답변을 검사합니다.

[용어 사전](../glossary.md) · [실습 코드](../labs/shop.py) · [검증 범위](../labs/validation.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-use-independent-api.html) · [21강](./21-grounding.md)
