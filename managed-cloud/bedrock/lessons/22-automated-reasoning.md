# Bedrock 22. 행사 도서를 4일째 반품할 수 있다는 답은 모순일까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Automated Reasoning checks** · 규정은 수령 후 3일까지라고 정했습니다. 수령 후 4일이 지났고 특별 예외가 없는 주문을 영문 규칙으로 검토합니다.

## 1. 쉬운 말로 먼저

- **정책 변수** — 문장을 규칙에 연결하기 위한 상품 종류나 경과일
- **Finding** — 규칙과 답변의 관계를 보여 주는 개별 판정

## 2. 구조

**그림 22-1. 물리 구조: 영문 규정에서 판정 검토자까지**

```mermaid
flowchart TB
    A["영문 규정"] --> B["Automated Reasoning"]
    B --> C["판정 검토자"]
```

**그림 22-2. 논리 구조: 적용 조건과 경과일이 명확한가?**

```mermaid
flowchart LR
    R{"적용 조건과 경과일이 명확한가?"} -->|예| Y["규칙 대조"]
    R -->|아니요| N["추가 질문"]
```

## 3. 동작 흐름

**그림 22-3. 동작 흐름: 영문 정책 준비 · 경계 시험 · 판정 읽기**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Automated Reasoning
    A->>A: 영문 정책 준비
    A->>B: 경계 시험
    B-->>A: 처리 결과
    A->>A: 판정 읽기
```

1. **영문 정책 준비** — 미국 영어로 작성한 규정에서 경과일과 행사 여부를 변수로 정의합니다. 예문은 `A sale book may be returned only within three days of receipt.`입니다.
2. **경계 시험** — 생성된 논리 규칙과 변수 매핑을 검토합니다. 3일, 4일, 날짜가 빠진 질문의 기대 결과를 정하고 정책 버전을 가드레일에 연결합니다.
3. **판정 읽기** — ApplyGuardrail 출력 검사에서 질문과 후보 답변을 전달합니다. assessments의 자동 추론 결과와 전제, 매핑된 변수를 읽고 모순과 정보 부족을 별도로 처리합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `ApplyGuardrail` |
| 판단 기준 | 적용 조건과 경과일이 명확한가? |
| 조건을 충족하면 | 규칙 대조 |
| 조건을 충족하지 않으면 | 추가 질문 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　주문 후 경과 일수 → 규정상 반품할 수 있는 범위

1. **Skydive에 요청** “이 실습에서 ‘주문 후 경과 일수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 22-1. 판정 읽기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `3 within`인지 확인하세요. “**규정상 반품할 수 있는 범위**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 날짜가 없으면 자동 거절하나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 22-1. 판정 읽기

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for days in [3, 4, None]:
    print(days, "unknown" if days is None else "within" if days <= 3 else "outside")
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
3 within
4 outside
None unknown
```

4일째에는 허용한다는 주장이 규칙과 충돌합니다. 3일 이내라는 사실 하나로 다른 반품 요건까지 만족한다고 결론 내릴 수는 없습니다.

</details>

### LAB 22-2. 요청과 설정 읽기

두 영어 문장의 qualifiers를 확인합니다. 질문과 검사할 답변의 위치를 바꾸면 검증할 주장이 달라집니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 22
```

<details markdown="1">
<summary>예시 펼치기 · ApplyGuardrail</summary>

**1. bedrock-runtime · ApplyGuardrail**

```json
{
  "guardrailIdentifier": "example123",
  "guardrailVersion": "2",
  "source": "OUTPUT",
  "content": [
    {
      "text": {
        "text": "Can I return a sale book four days after receipt?",
        "qualifiers": [
          "query"
        ]
      }
    },
    {
      "text": {
        "text": "Yes, four days is within the limit.",
        "qualifiers": [
          "guard_content"
        ]
      }
    }
  ]
}
```

</details>

## 6. 제약사항과 주의점

현재 미국 영어 지원 조건을 확인하세요. VALID도 정책 변수가 포착한 부분에 한정됩니다. 이 숫자 비교는 실제 논리 검사기의 응답이 아닙니다.

## 7. 문제 해결

**판정에 핵심 예외가 빠졌습니다.** 추출한 변수와 영어 원문을 대조하고 예외가 포함된 정책 시험을 추가합니다.

## 확인 문제

<details markdown="1">
<summary>날짜가 없으면 자동 거절하나요?</summary>

적용 조건을 보완한 뒤 다시 판단합니다.

</details>

[AWS 공식 문서 · Automated Reasoning checks](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-automated-reasoning-checks.html) · [전체 지도](../README.md)

이전 글 [20a Bedrock Guardrails](20a-guardrail-policy.md) · 다음 글 [23 조직 단위 Guardrails 적용](23-org-guardrails.md)
