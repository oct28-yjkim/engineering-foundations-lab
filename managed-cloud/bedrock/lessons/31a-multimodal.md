# Bedrock 31a. 영수증의 두 금액 중 어느 쪽이 결제액일까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**멀티모달 입력** · 영수증에 상품 합계 20,000원과 실제 승인액 16,000원이 함께 있습니다. 큰 숫자만 골라 읽으면 할인 전 금액으로 환불 초안이 만들어집니다.

## 1. 쉬운 말로 먼저

- **콘텐츠 블록** — 한 메시지 안에서 문서와 질문을 구별하는 단위
- **교차 검산** — 추출값과 원장 계산식을 따로 대조하는 과정

## 2. 구조

**그림 31a-1. 물리 구조: 영수증 사본에서 검산 앱까지**

```mermaid
flowchart TB
    A["영수증 사본"] --> B["멀티모달 Converse"]
    B --> C["검산 앱"]
```

**그림 31a-2. 논리 구조: 합계에서 할인을 빼면 승인액인가?**

```mermaid
flowchart LR
    R{"합계에서 할인을 빼면 승인액인가?"} -->|예| Y["주문 원장 대조"]
    R -->|아니요| N["사람 검토"]
```

## 3. 동작 흐름

**그림 31a-3. 동작 흐름: 입력 정리 · 블록 구성 · 금액 비교**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 멀티모달 Converse
    A->>A: 입력 정리
    A->>B: 블록 구성
    B-->>A: 처리 결과
    A->>A: 금액 비교
```

1. **입력 정리** — 지원 모델과 파일 형식을 고릅니다. 개인 정보는 가리고 한 장의 영수증에서 상품 합계, 할인, 승인액과 통화를 각각 요청합니다.
2. **블록 구성** — user 메시지에 문서와 질문 블록을 함께 둡니다. Boto3의 bytes에는 읽은 바이너리를 넣습니다. 아래 JSON의 짧은 문자열은 문서 자리를 표시할 뿐 실제 PDF가 아닙니다.
3. **금액 비교** — 응답의 단위와 할인 부호를 정규화합니다. 누락된 값을 0으로 채우지 않고 가격 원장까지 맞을 때만 승인 후보로 표시합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `Converse` |
| 판단 기준 | 합계에서 할인을 빼면 승인액인가? |
| 조건을 충족하면 | 주문 원장 대조 |
| 조건을 충족하지 않으면 | 사람 검토 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　영수증에서 선택한 금액 → 결제액과 산술 검산 결과

1. **Skydive에 요청** “이 실습에서 ‘영수증에서 선택한 금액’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 31a-1. 금액 비교’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `16000 True`인지 확인하세요. “**결제액과 산술 검산 결과**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 승인액이 없으면 할인 전 금액을 쓸까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 31a-1. 금액 비교

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
for actual in [16000,20000,None]:
    print(actual, actual is not None and 20000 - 4000 == actual)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
16000 True
20000 False
None False
```

두 번째는 할인 전 금액을 승인액으로 읽었을 가능성이 있습니다. 마지막은 이미지가 흐리거나 숫자가 가려진 경우입니다.

</details>

### LAB 31a-2. 요청과 설정 읽기

문서와 질문이 한 user 메시지 안의 두 블록입니다. bytes 자리에 실제 파일을 읽은 값을 넣어야 합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 31a
```

<details markdown="1">
<summary>예시 펼치기 · Converse</summary>

**1. bedrock-runtime · Converse**

```json
{
  "modelId": "REPLACE_MODEL_ID",
  "messages": [
    {
      "role": "user",
      "content": [
        {
          "document": {
            "format": "pdf",
            "name": "Receipt",
            "source": {
              "bytes": "REPLACE_WITH_BYTES"
            }
          }
        },
        {
          "text": "상품 합계, 할인, 승인액과 통화를 각각 읽어 주세요."
        }
      ]
    }
  ]
}
```

</details>

## 6. 제약사항과 주의점

합계가 맞아도 같은 주문인지는 별도로 검사합니다. 파일명과 문서의 지시 문구를 실행 명령으로 취급하지 않습니다.

## 7. 문제 해결

**PDF를 넣자 입력 오류가 납니다.** 모델의 문서 지원과 텍스트 블록 포함 여부, 바이트 전달 방법을 확인합니다.

## 확인 문제

<details markdown="1">
<summary>승인액이 없으면 할인 전 금액을 쓸까요?</summary>

원장이나 원본 영수증을 다시 확인합니다.

</details>

[AWS 공식 문서 · 멀티모달 입력](https://docs.aws.amazon.com/bedrock/latest/userguide/conversation-inference.html) · [전체 지도](../README.md)

이전 글 [30b 데이터 보존 정책](30b-retention.md) · 다음 글 [31b Bedrock Data Automation](31b-automation.md)
