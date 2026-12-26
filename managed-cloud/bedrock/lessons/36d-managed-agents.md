# Bedrock 36d. 세션이 멈췄는데 왜 완료 버튼을 누르면 안 될까요?

[기능별 목록](../reference.md) · [실습 환경](../environment.md) · [실행 결과](#result) · [검증 범위](../labs/validation.md)

**Claude Managed Agents for Amazon Bedrock · 미리보기** · 서점의 약관 변경 사항을 정리하던 에이전트가 idle 상태가 됐습니다. 결과를 다 썼는지 외부 도구의 답을 기다리는지 이벤트로 구분합니다.

## 1. 쉬운 말로 먼저

- **에이전트 정의** — 모델과 지침, 도구와 실행 역할을 묶어 버전으로 관리한 설정
- **세션** — 환경을 지정해 작업을 이어 가는 실행 단위

## 2. 구조

**그림 36d-1. 물리 구조: 서점 작업자에서 도구 실행 환경까지**

```mermaid
flowchart TB
    A["서점 작업자"] --> B["Claude Managed Agents"]
    B --> C["도구 실행 환경"]
```

**그림 36d-2. 논리 구조: 정상 종료하고 결과도 확인했나?**

```mermaid
flowchart LR
    R{"정상 종료하고 결과도 확인했나?"} -->|예| Y["검토 요청"]
    R -->|아니요| N["이벤트별 후속 처리"]
```

## 3. 동작 흐름

**그림 36d-3. 동작 흐름: 환경 지정 · 이벤트 수신 · 상태별 처리**

```mermaid
sequenceDiagram
    autonumber
    participant A as 담당자
    participant B as Claude Managed Agents
    A->>A: 환경 지정
    A->>B: 이벤트 수신
    B-->>A: 처리 결과
    A->>A: 상태별 처리
```

1. **환경 지정** — 미리보기 지원 조건을 확인합니다. 에이전트에 파일 읽기 범위와 최소 권한 역할을 정하고 도구가 실행될 환경을 선택합니다. 세션을 만든 뒤 ID를 저장합니다.
2. **이벤트 수신** — `user.message`로 약관 비교 요청을 보내고 스트림 또는 이벤트 목록에서 도구 호출과 결과를 추적합니다. `session.status_idle` 이벤트의 `stop_reason.type`을 읽습니다.
3. **상태별 처리** — requires_action이면 event_ids에 대응하는 도구 결과를 확인합니다. end_turn이면 마지막 답과 산출물을 검사합니다. retries_exhausted라면 실패 기록부터 확인합니다.

## 4. 기능 한눈에

| 확인할 항목 | 확인할 값 |
| --- | --- |
| 요청 예시 | `user.message` · `user.interrupt` |
| 판단 기준 | 정상 종료하고 결과도 확인했나? |
| 조건을 충족하면 | 검토 요청 |
| 조건을 충족하지 않으면 | 이벤트별 후속 처리 |

[세션과 이벤트 가이드](https://docs.aws.amazon.com/bedrock/latest/userguide/claude-managed-agents-bedrock-sessions.html)의 종료 사유 표를 참고하세요. 아래 두 본문은 별개 요청입니다. 첫 메시지 직후 중단을 자동 전송할 필요는 없습니다.

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　중단된 세션 상태 → 추가 동작과 완료를 구별하는 조건

1. **Skydive에 요청** “이 실습에서 ‘중단된 세션 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 36d-1. 상태별 처리’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `requires_action tool`인지 확인하세요. “**추가 동작과 완료를 구별하는 조건**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 작업 중 보내는 메시지가 즉시 현재 동작을 취소하나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 36d-1. 상태별 처리

가상 데이터로 판단 과정을 확인합니다. Bash와 Python 3만 사용하며 AWS 요청은 보내지 않습니다.

```bash
python3 - <<'PY'
routes = {"requires_action":"tool", "end_turn":"inspect", "retries_exhausted":"review"}
for reason in ["requires_action","end_turn","unknown"]:
    print(reason, routes.get(reason,"hold"))
PY
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>출력과 해설 펼치기</summary>

<!-- lab: expect match=exact -->
```text
requires_action tool
end_turn inspect
unknown hold
```

세션이 idle이라는 값만으로는 세 갈래를 구별할 수 없습니다. 종료 사유가 새 값이라면 자동 완료를 보류합니다.

</details>

### LAB 36d-2. 요청과 설정 읽기

메시지 본문과 중단 이벤트를 구별합니다. 두 요청을 보낼 세션은 REST 경로에서 지정합니다.

저장소 최상위에서 실행하면 [예제 파일](../labs/requests.json)의 해당 항목을 출력합니다. `input`이 SDK 입력이고 `service`가 `example`이면 별도 프로토콜이나 앱 설정 예시입니다. 식별자는 실습용입니다.

```bash
python3 -B managed-cloud/bedrock/labs/inspect_request.py 36d
```

<details markdown="1">
<summary>예시 펼치기 · user.message, user.interrupt</summary>

**1. 예시 · user.message**

```json
{
  "events": [
    {
      "type": "user.message",
      "content": [
        {
          "type": "text",
          "text": "약관 1판과 2판의 기한만 비교해 주세요."
        }
      ]
    }
  ]
}
```

**2. 예시 · user.interrupt**

```json
{
  "events": [
    {
      "type": "user.interrupt"
    }
  ]
}
```

</details>

## 6. 제약사항과 주의점

세션 생성 요청은 반복할 때 새 세션을 만들 수 있습니다. 응답이 끊기면 기존 세션 목록을 먼저 확인합니다. 중단은 이미 실행한 쓰기를 되돌리지 않습니다.

## 7. 문제 해결

**중단 후 작업이 두 번 실행됐습니다.** 동일한 세션을 이어 썼는지와 외부 도구가 남긴 거래 기록을 대조합니다.

## 확인 문제

<details markdown="1">
<summary>작업 중 보내는 메시지가 즉시 현재 동작을 취소하나요?</summary>

새 메시지는 대기할 수 있습니다. 중단은 별도 이벤트로 요청합니다.

</details>

[AWS 공식 문서 · Claude Managed Agents for Amazon Bedrock · 미리보기](https://aws.amazon.com/about-aws/whats-new/2026/12/claude-managed-agents-amazon-bedrock-preview/) · [전체 지도](../README.md)

이전 글 [36c Agents Classic · 기존 고객용](36c-classic.md) · 다음 글 [47a 웹 검색 도구](47a-web-search.md)
