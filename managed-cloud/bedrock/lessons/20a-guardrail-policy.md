# Bedrock 20a. 고객 메모의 이메일을 어디서 걸러야 할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Bedrock Guardrails** · 고객은 답변을 받을 주소를 적었습니다. 서점에는 연락처가 필요하지만 기한을 계산하는 모델에는 필요하지 않습니다.

## 1. 쉬운 말로 먼저

- **민감정보 정책** — 개인정보 유형마다 탐지와 처리 방법을 선택하는 설정
- **버전** — 검토를 끝내 실제 요청에 고정한 정책

## 2. 구조

**그림 20a-1. 물리 구조: 고객 메모에서 상담 모델까지**

```mermaid
flowchart TB
    A["고객 메모"] --> B["Bedrock Guardrails"]
    B --> C["상담 모델"]
```

**그림 20a-2. 논리 구조: 검사를 끝내고 허용했나?**

```mermaid
flowchart LR
    R{"검사를 끝내고 허용했나?"} -->|예| Y["허용한 내용만 사용"]
    R -->|아니요| N["전송 보류"]
```

## 3. 동작 흐름

**그림 20a-3. 동작 흐름: 필터 선택 · 입출력 시험 · 버전 발행**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock Guardrails
    A->>A: 필터 선택
    A->>B: 입출력 시험
    B-->>A: 처리 결과
    A->>A: 버전 발행
```

1. **필터 선택** — 콘솔에서 가드레일 초안을 만듭니다. 개인정보에는 이메일 필터를, 상담 범위를 벗어나는 요청에는 금지 주제를 설정합니다. 유해 콘텐츠와 답변 근거는 별개 조건으로 시험합니다.
2. **입출력 시험** — 가상 주소가 있는 입력과 주소를 반복한 출력을 나눠 검사합니다. 차단, 익명화, 탐지만 하는 설정에서 action과 outputs, assessments를 읽습니다. 변환이 필요하면 원문 재사용을 막습니다.
3. **버전 발행** — 정상 질문도 통과하는지 확인한 뒤 버전을 만들고 앱에 ID와 버전을 고정합니다. 초안을 다시 수정해도 같은 버전을 사용했는지 로그로 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `CreateGuardrailVersion` · `GetGuardrail` |
| 판단 기준 | 검사를 끝내고 허용했나? |
| 조건을 충족하면 | 허용한 내용만 사용 |
| 조건을 충족하지 않으면 | 전송 보류 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　개인정보 필터 위치와 버전 → 이메일이 남는 처리 단계

1. **Skydive에 요청** “이 실습에서 ‘개인정보 필터 위치와 버전’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 20a-1. 버전 발행’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `none question`인지 확인하세요. “**이메일이 남는 처리 단계**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 마스킹한 뒤 어떤 내용을 전달하나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 20a-1. 버전 발행

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for action, cleaned in [("none","question"),("mask","[EMAIL]"),("block",None)]:
    print(action, cleaned if action in {"none","mask"} and cleaned else "hold")
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
none question
mask [EMAIL]
block hold
```

여기서 none, mask, block은 서점이 정규화한 내부 분류입니다. [20강](20-apply.md)처럼 개입 결과를 일단 보류하고 변환된 텍스트를 따로 검토하는 경로도 있습니다.

</details>

### LAB 20a-2. 요청과 설정 읽기

두 번째 요청의 버전 2는 예시입니다. 실제로는 첫 번째 요청이 반환한 버전을 넣으세요.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 20a
```

<details markdown="1">
<summary>예시 펼치기 · CreateGuardrailVersion, GetGuardrail</summary>

**1. bedrock · CreateGuardrailVersion**

```json
{
  "guardrailIdentifier": "example123",
  "description": "email policy test"
}
```

**2. bedrock · GetGuardrail**

```json
{
  "guardrailIdentifier": "example123",
  "guardrailVersion": "2"
}
```

</details>

## 6. 제약사항과 주의점

필터가 모든 개인정보를 찾는다고 가정하지 않습니다. 메모를 보내기 전에 불필요한 항목을 제거하세요.

## 7. 문제 해결

**정책을 수정했는데 결과가 같습니다.** 사용 중인 버전과 초안을 비교하고 필터의 입력·출력 적용 방향을 확인합니다.

## 확인 문제

<details markdown="1">
<summary>마스킹한 뒤 어떤 내용을 전달하나요?</summary>

검사한 변환 결과만 사용합니다.

</details>

[AWS 공식 문서 · Bedrock Guardrails](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails.html) · [전체 지도](../README.md)

이전 글 [19 모델 평가와 LLM 심사](19-judge.md) · 다음 글 [22 Automated Reasoning checks](22-automated-reasoning.md)
