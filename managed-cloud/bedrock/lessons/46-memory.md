# Bedrock 46. 어제 주문 번호는 잊고 답변 언어만 기억하려면요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Memory** · 같은 고객이 다음 날 ‘지난번처럼 짧게 설명해 주세요’라고 합니다. 선호는 유용하지만 어제의 주문을 오늘도 조회해도 된다는 뜻일까요?

## 1. 쉬운 말로 먼저

- **이벤트** — 특정 사용자와 세션에서 오간 한 차례의 기록
- **장기 기억** — 전략에 따라 대화에서 추출해 다음 세션에 검색할 정보

## 2. 구조

**그림 46-1. 물리 구조: 상담 서버에서 사용자별 기억 공간까지**

```mermaid
flowchart TB
    A["상담 서버"] --> B["AgentCore Memory"]
    B --> C["사용자별 기억 공간"]
```

**그림 46-2. 논리 구조: 같은 사용자와 세션인가?**

```mermaid
flowchart LR
    R{"같은 사용자와 세션인가?"} -->|예| Y["현재 주문 맥락 사용"]
    R -->|아니요| N["선호만 다시 검색"]
```

## 3. 동작 흐름

**그림 46-3. 동작 흐름: 현재 대화 기록 · 선호 추출 · 교차 검사**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as AgentCore Memory
    A->>A: 현재 대화 기록
    A->>B: 선호 추출
    B-->>A: 처리 결과
    A->>A: 교차 검사
```

1. **현재 대화 기록** — 인증한 사용자를 `actorId`에 연결하고 새 상담에 `sessionId`를 발급합니다. `CreateEvent`로 발화를 기록한 뒤 같은 두 값으로 `ListEvents` 결과를 확인합니다.
2. **선호 추출** — 장기 기억 전략의 네임스페이스에 사용자 구분을 넣습니다. 추출은 시간이 걸릴 수 있습니다. 새 세션에서 `RetrieveMemoryRecords`에 그 사용자 경로와 검색문을 넣고 결과를 읽습니다.
3. **교차 검사** — 다른 사용자로 같은 문장을 검색합니다. 앱이 서버에서 경로를 정하고, 권한 없는 기록은 모델에 보내기 전에 차단합니다. 주문은 매번 다시 허가받습니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `ListEvents` · `RetrieveMemoryRecords` |
| 판단 기준 | 같은 사용자와 세션인가? |
| 조건을 충족하면 | 현재 주문 맥락 사용 |
| 조건을 충족하지 않으면 | 선호만 다시 검색 |

[Browser 04강](../../../ai-agents/agentcore-browser/lessons/04-isolation.md)에서 새 프로필로 다시 접속해 보세요. 브라우저가 깨끗해도 서버가 이전 주문을 복원하면 고객 정보가 잘못 표시될 수 있습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　세션과 장기 기억의 범위 → 새 세션까지 남은 선호와 주문 정보

1. **Skydive에 요청** “이 실습에서 ‘세션과 장기 기억의 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 46-1. 교차 검사’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `A s1 B-102 brief`인지 확인하세요. “**새 세션까지 남은 선호와 주문 정보**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 세션이 바뀌면 브라우저 쿠키도 사라지나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 46-1. 교차 검사

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
events = {("A", "s1"): "B-102"}
prefs = {"A": "brief"}
for actor, session in [("A", "s1"), ("A", "s2"), ("B", "s1")]:
    print(actor, session, events.get((actor, session), "-"), prefs.get(actor, "-"))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
A s1 B-102 brief
A s2 - brief
B s1 - -
```

같은 사용자의 새 세션에는 brief만 남습니다. 다른 사용자가 같은 세션 문자열을 써도 기록을 공유하지 않습니다. 이 예시는 저장할 선호를 사람이 먼저 골랐습니다.

</details>

### LAB 46-2. 요청과 설정 읽기

첫 요청은 actorId와 sessionId를 함께 사용합니다. 두 번째는 사용자별 namespace에서 선호를 검색합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 46
```

<details markdown="1">
<summary>예시 펼치기 · ListEvents, RetrieveMemoryRecords</summary>

**1. bedrock-agentcore · ListEvents**

```json
{
  "memoryId": "shop-0123456789",
  "sessionId": "11111111-2222-4333-8444-555555555555",
  "actorId": "readerA",
  "includePayloads": false,
  "maxResults": 5
}
```

**2. bedrock-agentcore · RetrieveMemoryRecords**

```json
{
  "memoryId": "shop-0123456789",
  "namespace": "/preferences/readerA/",
  "searchCriteria": {
    "searchQuery": "답변 길이",
    "topK": 3
  }
}
```

</details>

## 6. 제약사항과 주의점

네임스페이스는 데이터 분류에 쓰입니다. 경로만으로 접근 제어를 보장할 수 없습니다. 쿠키와 승인 정보는 장기 기억에서 제외합니다.

## 7. 문제 해결

**방금 남긴 선호가 안 보입니다.** 단기 이벤트 유무, 추출 전략과 처리 상태, 검색한 사용자 경로를 차례로 확인합니다.

## 확인 문제

<details markdown="1">
<summary>세션이 바뀌면 브라우저 쿠키도 사라지나요?</summary>

프로필을 재사용했는지 별도로 확인합니다.

</details>

[AWS 공식 문서 · Memory](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/memory.html) · [전체 지도](../README.md)

이전 글 [37c Identity와 Policy](37c-identity-policy.md) · 다음 글 [48 Code Interpreter](48-code-interpreter.md)
