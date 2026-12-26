# Bedrock 48. 취소된 상품까지 합치면 왜 2만 원이 될까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Code Interpreter** · Browser가 읽은 결제액은 16,000원입니다. 주문표에는 10,000원짜리 두 권과 취소된 4,000원짜리 한 권, 할인 4,000원이 적혀 있습니다. 상담원이 결과를 승인하기 전에 원 단위로 검산합니다.

## 1. 쉬운 말로 먼저

- **세션** — 파일과 코드 실행 상태를 함께 쓰는 격리 환경
- **실행 결과** — 출력 스트림에서 읽는 계산값과 오류 정보

## 2. 구조

**그림 48-1. 물리 구조: 주문표 사본에서 검산 프로그램까지**

```mermaid
flowchart TB
    A["주문표 사본"] --> B["AgentCore Code Interpreter"]
    B --> C["검산 프로그램"]
```

**그림 48-2. 논리 구조: 결제액과 일치하나?**

```mermaid
flowchart LR
    R{"결제액과 일치하나?"} -->|예| Y["검토용 초안"]
    R -->|아니요| N["차액 조사"]
```

## 3. 동작 흐름

**그림 48-3. 동작 흐름: 작업 공간 시작 · 검산 실행 · 자원 정리**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as AgentCore Code Interpreter
    A->>A: 작업 공간 시작
    A->>B: 검산 실행
    B-->>A: 처리 결과
    A->>A: 자원 정리
```

1. **작업 공간 시작** — `StartCodeInterpreterSession`에 인터프리터 ID와 제한 시간을 넣고 응답의 `sessionId`를 보관합니다. 식별 정보를 뺀 가상 주문만 준비합니다.
2. **검산 실행** — 같은 세션에 `InvokeCodeInterpreter`의 `executeCode`로 고정한 계산식을 보냅니다. 스트림을 끝까지 읽고 오류·결과 형식·계산값을 모두 확인합니다. CSV 안의 문자열을 코드로 실행하지 않습니다.
3. **자원 정리** — 결과를 결제 기록과 비교하고 차이가 나면 저장을 막습니다. 예외가 발생해도 `finally`에서 `StopCodeInterpreterSession`을 호출하고 종료 여부를 기록합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `StartCodeInterpreterSession` · `InvokeCodeInterpreter` · `StopCodeInterpreterSession` |
| 판단 기준 | 결제액과 일치하나? |
| 조건을 충족하면 | 검토용 초안 |
| 조건을 충족하지 않으면 | 차액 조사 |

JSON 예시는 계산식을 한 줄로 줄였습니다. 실제로 연결할 때 시작 응답에서 받은 세션 ID를 실행과 종료 요청 양쪽에 넣으세요. 검산 후에는 [Browser 08강](../../../ai-agents/agentcore-browser/lessons/08-return-draft.md)에서 초안 중복 저장을 확인합니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　취소 상품의 포함 여부 → 재계산한 금액과 차액

1. **Skydive에 요청** “이 실습에서 ‘취소 상품의 포함 여부’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 48-1. 자원 정리’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `20000 4000`인지 확인하세요. “**재계산한 금액과 차액**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 두 번째 행의 차액 0은 무엇을 보장하나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 48-1. 자원 정리

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
import csv
rows = ["status,qty,won", "paid,2,10000", "cancelled,1,4000"]
items = list(csv.DictReader(rows))
for include_cancelled in (True, False):
    total = sum(int(r["qty"]) * int(r["won"]) for r in items
                if include_cancelled or r["status"] == "paid") - 4000
    print(total, total - 16000)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
20000 4000
16000 0
```

첫 번째 계산은 취소된 항목도 포함해 4,000원이 더 나옵니다. 두 번째는 결제 완료 행에만 할인을 한 번 차감합니다. 배송비나 부분 취소가 있다면 별도 행으로 기록하세요.

</details>

### LAB 48-2. 요청과 설정 읽기

시작 응답의 sessionId를 실행과 종료에 연결합니다. 실행할 code에는 원본 파일의 임의 문자열이 들어가지 않습니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 48
```

<details markdown="1">
<summary>예시 펼치기 · StartCodeInterpreterSession, InvokeCodeInterpreter, StopCodeInterpreterSession</summary>

**1. bedrock-agentcore · StartCodeInterpreterSession**

```json
{
  "codeInterpreterIdentifier": "aws.codeinterpreter.v1",
  "sessionTimeoutSeconds": 300
}
```

**2. bedrock-agentcore · InvokeCodeInterpreter**

```json
{
  "codeInterpreterIdentifier": "aws.codeinterpreter.v1",
  "sessionId": "EXAMPLEsession0123",
  "name": "executeCode",
  "arguments": {
    "language": "python",
    "code": "print(2 * 10000 - 4000)"
  }
}
```

**3. bedrock-agentcore · StopCodeInterpreterSession**

```json
{
  "codeInterpreterIdentifier": "aws.codeinterpreter.v1",
  "sessionId": "EXAMPLEsession0123"
}
```

</details>

## 6. 제약사항과 주의점

읽은 금액이 맞아도 환불 권한은 생기지 않습니다. 세션에 비밀값이나 불필요한 고객 원본을 넣지 마세요.

## 7. 문제 해결

**응답은 도착했는데 숫자가 없습니다.** 스트림의 오류와 표준 출력을 구분하고 시간 제한 및 세션 ID를 점검합니다.

## 확인 문제

<details markdown="1">
<summary>두 번째 행의 차액 0은 무엇을 보장하나요?</summary>

예시에 주어진 결제액과 계산 결과가 일치합니다. 원장 자체의 완전성은 별도입니다.

</details>

[AWS 공식 문서 · Code Interpreter](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/code-interpreter-tool.html) · [전체 지도](../README.md)

이전 글 [46 Memory](46-memory.md) · 다음 글 [49 Payments](49-payments.md)
