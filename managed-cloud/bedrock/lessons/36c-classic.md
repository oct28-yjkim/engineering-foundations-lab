# Bedrock 36c. 기존 Agents Classic 상담을 옮길 때 무엇을 보존할까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Agents Classic · 기존 고객용** · 기존 상담원은 주문 조회 작업 그룹과 규정 지식 기반을 함께 사용합니다. 새 실행 환경에서도 동일한 주문에 같은 범위의 행동만 허용해야 합니다.

## 1. 쉬운 말로 먼저

- **작업 그룹** — 에이전트가 실행할 API나 함수를 묶은 단위
- **별칭** — 앱이 특정 배포 버전을 호출할 때 사용하는 이름

## 2. 구조

**그림 36c-1. 물리 구조: 기존 상담 앱에서 작업 그룹과 지식 기반까지**

```mermaid
flowchart TB
    A["기존 상담 앱"] --> B["Bedrock Agents Classic"]
    B --> C["작업 그룹과 지식 기반"]
```

**그림 36c-2. 논리 구조: 동작과 결과가 모두 일치하나?**

```mermaid
flowchart LR
    R{"동작과 결과가 모두 일치하나?"} -->|예| Y["전환 후보"]
    R -->|아니요| N["기존 별칭 유지"]
```

## 3. 동작 흐름

**그림 36c-3. 동작 흐름: 기존 구성 기록 · 기준 실행 · 대체 경로 비교**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Bedrock Agents Classic
    A->>A: 기존 구성 기록
    A->>B: 기준 실행
    B-->>A: 처리 결과
    A->>A: 대체 경로 비교
```

1. **기존 구성 기록** — 2026년 7월 30일부터 신규 고객 접수가 종료된 기능입니다. 기존 고객은 에이전트 ID, 버전과 별칭, 역할, 작업 그룹 스키마와 지식 기반 연결을 기록합니다.
2. **기준 실행** — 기존 테스트 별칭으로 InvokeAgent를 호출할 때 trace를 켭니다. 주문별로 세션을 나누고 선택한 작업, 참조한 규정과 결과를 기록합니다. 쓰기 동작은 모의 대상으로 바꿉니다.
3. **대체 경로 비교** — 도구 호출은 Gateway, 실행은 Runtime 또는 Harness, 상담 이력은 Memory의 대응 설정과 대조합니다. 고객별 격리와 거절 동작이 유지되는지도 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `GetAgent` · `InvokeAgent` |
| 판단 기준 | 동작과 결과가 모두 일치하나? |
| 조건을 충족하면 | 전환 후보 |
| 조건을 충족하지 않으면 | 기존 별칭 유지 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　이전 경로와 대체 경로 → 동일 입력에 대한 답변과 실제 행동

1. **Skydive에 요청** “이 실습에서 ‘이전 경로와 대체 경로’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 36c-1. 대체 경로 비교’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `same answer True same action True`인지 확인하세요. “**동일 입력에 대한 답변과 실제 행동**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 이전 중 같은 변경을 양쪽에 실행할까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 36c-1. 대체 경로 비교

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
old = ("lookup","P2-v2",3)
for candidate in [("lookup","P2-v2",3), ("refund","P2-v2",3)]:
    print("same answer", old[2] == candidate[2], "same action", old == candidate)
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
same answer True same action True
same answer True same action False
```

마지막 사례는 답만 보면 통과하지만 도구가 달라졌습니다. 실제 환불로 이어지는 전환은 중단합니다.

</details>

### LAB 36c-2. 요청과 설정 읽기

첫 번째 ID로 에이전트를 확인한 뒤 호출에 별칭과 세션 ID를 추가합니다. 새 상담에서 같은 세션을 이어 쓰지 않습니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 36c
```

<details markdown="1">
<summary>예시 펼치기 · GetAgent, InvokeAgent</summary>

**1. bedrock-agent · GetAgent**

```json
{
  "agentId": "EXAMPLE123"
}
```

**2. bedrock-agent-runtime · InvokeAgent**

```json
{
  "agentId": "EXAMPLE123",
  "agentAliasId": "ALIAS12345",
  "sessionId": "demo-shop-102",
  "inputText": "가상 주문 B-102 조회",
  "enableTrace": true,
  "endSession": true
}
```

</details>

## 6. 제약사항과 주의점

기존에 배포된 리소스와 새 고객의 사용 가능 여부를 구분합니다. 추적 원문에는 고객 데이터가 포함될 수 있습니다.

## 7. 문제 해결

**테스트와 운영 결과가 다릅니다.** 별칭이 가리키는 버전, 연결된 함수와 지식 기반, 세션 상태를 비교합니다.

## 확인 문제

<details markdown="1">
<summary>이전 중 같은 변경을 양쪽에 실행할까요?</summary>

대조군에서는 쓰기를 모의 처리해 중복을 막습니다.

</details>

[AWS 공식 문서 · Agents Classic · 기존 고객용](https://docs.aws.amazon.com/bedrock/latest/userguide/agents-classic-maintenance-mode.html) · [전체 지도](../README.md)

이전 글 [36b Bedrock Flows](36b-flows.md) · 다음 글 [36d Claude Managed Agents for Amazon Bedrock · 미리보기](36d-managed-agents.md)
