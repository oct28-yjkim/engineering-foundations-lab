# Bedrock 37c. 로그인한 직원이 환불까지 할 수 있나요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Identity와 Policy** · 상담원 민지는 B-102 담당자입니다. 로그인에 성공했고 주문도 보입니다. 같은 로그인 정보로 환불 요청까지 들어오면 누가 막을까요?

## 1. 쉬운 말로 먼저

- **Identity** — 사용자와 워크로드의 신원 및 외부 서비스 자격을 관리
- **Policy** — Gateway를 지나는 동작에 허용 조건을 적용

## 2. 구조

**그림 37c-1. 물리 구조: 상담원 앱에서 주문 서비스까지**

```mermaid
flowchart TB
    A["상담원 앱"] --> B["인증과 Gateway 정책 엔진"]
    B --> C["주문 서비스"]
```

**그림 37c-2. 논리 구조: 담당 주문의 읽기인가?**

```mermaid
flowchart LR
    R{"담당 주문의 읽기인가?"} -->|예| Y["최소 필드 반환"]
    R -->|아니요| N["요청 거절"]
```

## 3. 동작 흐름

**그림 37c-3. 동작 흐름: 신원 확인 · 규칙 연결 · 거절 시험**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as 인증과 Gateway 정책 엔진
    A->>A: 신원 확인
    A->>B: 규칙 연결
    B-->>A: 처리 결과
    A->>A: 거절 시험
```

1. **신원 확인** — Gateway의 인바운드 인증에서 토큰 발급자와 대상, 만료를 검증합니다. 외부 API에 연결할 때는 Identity에서 워크로드와 연동한 자격 증명 공급자를 확인합니다. 사용자 토큰 원문을 도구 인자로 보내지 않습니다.
2. **규칙 연결** — Gateway에 정책 엔진을 연결합니다. 실제 스키마의 주체·도구·입력 속성을 확인하고 상담원 그룹의 조회만 허용하는 규칙을 작성합니다. 주문 배정은 신뢰하는 서버 데이터로 대조합니다.
3. **거절 시험** — 관찰 모드에서 허용과 거절 기록을 검토한 뒤 강제 적용 여부를 확인합니다. 다른 담당자의 주문, 환불, 사용자 누락을 보내는 시험에서는 대상 함수 실행 건수도 0인지 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GetWorkloadIdentity` · `GetPolicy` |
| 판단 기준 | 담당 주문의 읽기인가? |
| 조건을 충족하면 | 최소 필드 반환 |
| 조건을 충족하지 않으면 | 요청 거절 |

[Identity의 자격 증명 관리](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/identity.html)와 [Browser 05강의 사람 승인](../../../ai-agents/agentcore-browser/lessons/05-live-view.md)은 목적이 다릅니다. 읽기 권한을 검증한 뒤에도 금액이 바뀌면 승인을 다시 받아야 합니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　로그인 주체와 주문 권한 → 조회와 환불의 허용 범위

1. **Skydive에 요청** “이 실습에서 ‘로그인 주체와 주문 권한’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 37c-1. 거절 시험’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 4줄입니다. 첫 줄이 `minji lookup B-102 True`인지 확인하세요. “**조회와 환불의 허용 범위**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 모델이 담당자라는 문자열을 보내면 신뢰해도 될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 37c-1. 거절 시험

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
assigned = {"minji": {"B-102"}}
for user, op, order in [("minji","lookup","B-102"), ("minji","refund","B-102"),
                        ("minji","lookup","B-101"), ("guest","lookup","B-102")]:
    allow = op == "lookup" and order in assigned.get(user, set())
    print(user, op, order, allow)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
minji lookup B-102 True
minji refund B-102 False
minji lookup B-101 False
guest lookup B-102 False
```

신원 하나만 검사하면 앞 세 줄이 모두 허용됩니다. 동작만 더 보면 세 번째 요청이 남습니다. 주문까지 대조해야 첫 줄만 통과합니다.

</details>

### LAB 37c-2. 요청과 설정 읽기

워크로드 이름, 정책 엔진 ID와 정책 ID를 비교하세요. 고객 주문 번호는 이 두 관리 요청에 필요하지 않습니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 37c
```

<details markdown="1">
<summary>예시 펼치기 · GetWorkloadIdentity, GetPolicy</summary>

**1. bedrock-agentcore-control · GetWorkloadIdentity**

```json
{
  "name": "shop-assistant"
}
```

**2. bedrock-agentcore-control · GetPolicy**

```json
{
  "policyEngineId": "orders-0123456789",
  "policyId": "read-0123456789"
}
```

</details>

## 6. 제약사항과 주의점

표는 서점의 권한 규칙을 Python으로 표현한 것입니다. 실제 정책 언어의 문법과 평가 결과는 엔진에서 검증하세요. Gateway를 통과하지 않는 직접 호출은 별도로 제한합니다.

## 7. 문제 해결

**거절 로그가 있는데 함수도 실행됐습니다.** 관찰 모드로 동작했는지, 대상에 직접 진입하는 경로가 있는지 확인합니다.

## 확인 문제

<details markdown="1">
<summary>모델이 담당자라는 문자열을 보내면 신뢰해도 될까요?</summary>

인증 결과와 서버의 배정표를 사용합니다.

</details>

[AWS 공식 문서 · Identity와 Policy](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/policy.html) · [전체 지도](../README.md)

이전 글 [37b Gateway](37b-gateway.md) · 다음 글 [46 Memory](46-memory.md)
