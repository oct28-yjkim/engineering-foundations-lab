# Bedrock 49. 유료 배송 조회가 두 번 청구되지 않게 하려면요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Payments** · 제휴 배송 서비스가 조회 한 건에 비용을 요구했습니다. 첫 응답이 끊기자 에이전트가 같은 요청을 다시 보냅니다. 제휴사에 내는 이용료와 고객이 서점에 내는 책값부터 분리합니다.

## 1. 쉬운 말로 먼저

- **Payment Manager** — 결제 연결과 자격 증명을 관리하는 단위
- **결제 세션** — 한 결제 흐름에서 상태를 확인할 기준

## 2. 구조

**그림 49-1. 물리 구조: 서점 에이전트에서 유료 배송 서비스까지**

```mermaid
flowchart TB
    A["서점 에이전트"] --> B["AgentCore Payments"]
    B --> C["유료 배송 서비스"]
```

**그림 49-2. 논리 구조: 승인 범위 안의 새 요청인가?**

```mermaid
flowchart LR
    R{"승인 범위 안의 새 요청인가?"} -->|예| Y["처리 대기 등록"]
    R -->|아니요| N["기존 상태 확인"]
```

## 3. 동작 흐름

**그림 49-3. 동작 흐름: 지출 주체 선택 · 승인과 기록 · 대사**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as AgentCore Payments
    A->>A: 지출 주체 선택
    A->>B: 승인과 기록
    B-->>A: 처리 결과
    A->>A: 대사
```

1. **지출 주체 선택** — 유료 API를 쓰는 쪽은 서점입니다. x402나 MPP 방식에서 HTTP 402를 받으면 상대와 금액·단위·만료를 확인합니다. 구매자 결제를 받는 흐름은 결제 사업자와 구매자 승인을 별도로 설정합니다.
2. **승인과 기록** — Payment Manager와 연결한 수단을 확인합니다. 서점의 한도와 승인 대상을 대조하고 거래 키를 한 번만 등록합니다. 상태가 불명확하면 추가 지출을 보류합니다.
3. **대사** — 기록한 세션 ID로 `GetPaymentSession`을 조회해 처리 상태와 제공자 기록을 대조합니다. 재시도할 때 새 거래를 만드는 대신 미확정 건을 먼저 정리합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GetPaymentManager` · `GetPaymentSession` |
| 판단 기준 | 승인 범위 안의 새 요청인가? |
| 조건을 충족하면 | 처리 대기 등록 |
| 조건을 충족하지 않으면 | 기존 상태 확인 |

[Browser 05강](../../../ai-agents/agentcore-browser/lessons/05-live-view.md)의 승인 시점 비교를 적용해 보세요. 결제 대상을 바꾼 요청은 금액이 같아도 이전 승인과 일치하지 않습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　중복 요청의 식별자 → 유료 작업의 실제 처리 횟수

1. **Skydive에 요청** “이 실습에서 ‘중복 요청의 식별자’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 49-1. 대사’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `ship-1 queue`인지 확인하세요. “**유료 작업의 실제 처리 횟수**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 고객의 반품 승인이 제휴 API 지출도 승인하나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 49-1. 대사

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
pending = set()
for key, units in [("ship-1", 2), ("ship-1", 2), ("ship-2", 5)]:
    status = "check" if key in pending else "queue" if 0 < units <= 3 else "hold"
    if status == "queue":
        pending.add(key)
    print(key, status)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
ship-1 queue
ship-1 check
ship-2 hold
```

가상 한도는 3입니다. 두 번째 요청은 같은 거래의 상태만 조회하고 마지막 건은 한도를 넘어서 보류합니다. 이 코드는 거래를 전송하지 않습니다.

</details>

### LAB 49-2. 요청과 설정 읽기

관리자 리소스를 조회하는 ID와 개별 결제 세션을 조회하는 ARN 및 세션 ID를 분리합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 49
```

<details markdown="1">
<summary>예시 펼치기 · GetPaymentManager, GetPaymentSession</summary>

**1. bedrock-agentcore-control · GetPaymentManager**

```json
{
  "paymentManagerId": "shop-0123456789"
}
```

**2. bedrock-agentcore · GetPaymentSession**

```json
{
  "paymentManagerArn": "arn:aws:bedrock-agentcore:us-west-2:123456789012:payment-manager/shop-0123456789",
  "paymentSessionId": "payment-session-0123456789ABCDE"
}
```

</details>

## 6. 제약사항과 주의점

실제 중복 방지에는 거래 키와 금액·대상·통화를 묶어 영속 저장소에 원자적으로 기록합니다. 결제 수단과 리전별 사용 조건을 확인하세요.

## 7. 문제 해결

**응답이 끊겨 성공 여부를 모릅니다.** 세션과 거래 식별자로 먼저 대사하고, 확인 전 자동 재결제를 중단합니다.

## 확인 문제

<details markdown="1">
<summary>고객의 반품 승인이 제휴 API 지출도 승인하나요?</summary>

서점이 제휴사에 지불하는 비용의 권한과 예산을 따로 확인합니다.

</details>

[AWS 공식 문서 · Payments](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/payments.html) · [전체 지도](../README.md)

이전 글 [48 Code Interpreter](48-code-interpreter.md) · 다음 글 [50a Observability](50a-observability.md)
