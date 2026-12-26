# AgentCore Browser 03. 없는 주문을 찾았는데 왜 앞 고객의 금액이 보일까요?

[← 2강](02-remote-session.md) · [집중 연재 8강](../README.md) · [4강 →](04-isolation.md)

B-102의 금액 16,000원을 확인하고 다음 고객의 B-999를 조회합니다. 서버가 새 결과를 보내기 전까지 앞 고객의 금액이 그대로 남아 있다면 자동화가 그 값을 읽을 수 있습니다. 화면에서 무엇을 먼저 지워야 할까요?

[실습 환경](../environment.md) · [용어 사전](../glossary.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-managing-sessions.html)

**로컬 Chrome 실습** · [실행 결과 바로 보기](#result) · [가상 서점 열기](../labs/bookshop.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실습에서 확인할 것 |
| --- | --- | --- |
| DOM | 화면의 요소 목록 | 주문 영역의 상태와 번호를 읽는다. |
| 로케이터 | 요소를 찾는 조건 | 조회가 끝난 영역을 지정한다. |
| 요청 순번 | 순서표 | 늦게 도착한 이전 응답을 가려낸다. |

## 2. 구조

**그림 03-1. 물리 구조: 화면을 갱신하는 위치**

```mermaid
flowchart TB
    P["Python"] -->|조회 클릭| T["Chrome · 서점 탭"]
    T --> J["탭 내부 · 350ms 지연"]
    J --> D["탭 내부 · 주문 영역"]
```

**그림 03-2. 논리 구조: 주문 결과가 끝나는 두 상태**

```mermaid
flowchart LR
    A["조회 시작"] --> B["이전 결과 삭제"]
    B --> C["조회 중"]
    C --> D["ready · 번호 대조"]
    C --> E["missing · 저장 중단"]
```

이 서점은 조회를 시작할 때 금액, 규정, 승인 정보를 모두 지웁니다. 화면에 남아 있는 ‘주문 조회’ 버튼은 새 요청이 완료됐다는 신호가 될 수 없습니다.

## 3. 동작 흐름

**그림 03-3. 동작 흐름: 없는 주문에서 이전 값 차단**

```mermaid
sequenceDiagram
    autonumber
    participant P as Python
    participant T as 서점 화면
    P->>T: B-102 조회
    T-->>P: ready, 16000
    P->>T: B-999 조회
    T->>T: 이전 값 지우기
    T-->>P: missing, 저장 불가
```

[가상 서점 코드](../labs/bookshop.html)의 `invalidate()`가 순번을 올립니다. 잠시 뒤 실행되는 콜백은 자신이 받은 순번과 현재 순번이 다르면 아무것도 표시하지 않습니다. 버튼을 빠르게 두 번 눌러 마지막 요청만 화면을 바꾸는지 확인해 보세요.

## 4. 기능 한눈에

| 동작 | 코드 또는 설정 | 판정 기준 |
| --- | --- | --- |
| 이전 값 제거 | `invalidate()` | 주문 ID·금액·승인 제거 |
| 기대 상태 대기 | `locator(...).wait_for()` | B-999는 missing |
| 저장 차단 | `is_enabled()` | 버튼이 비활성 상태 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　없는 주문의 조회 완료 시점 → 이전 주문이 화면에 남았는지

1. **Skydive에 요청** “이 실습에서 ‘없는 주문의 조회 완료 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 로컬 Playwright와 Chromium 준비를 확인하고 가상 주문으로 진행하세요. AWS 세션이 필요한 단계는 비용과 종료 방법을 확인한 뒤 별도로 기록하세요. 첫 실습은 ‘LAB 03-1. 동적 화면에서 조회 완료와 실패 구분’입니다.
3. **결과 확인** **이전 주문이 화면에 남았는지**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 버튼이 눌리면 조회도 끝났나요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 03-1. 동적 화면에서 조회 완료와 실패 구분

없는 주문을 거친 뒤 같은 탭에서 정상 주문을 다시 불러옵니다. [실습 환경](../environment.md)에서 준비한 가상 환경을 켜고 저장소 최상위에서 실행하세요.

<!-- lab: skip reason="Playwright와 로컬 Chromium 설치 후 직접 실행" -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 3
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Chrome 출력과 해설</summary>

```text
requested=B-999 status=missing previous=cleared save=blocked
retry=B-102 days=3
```

없는 주문을 0원으로 처리하면 실제 0원 주문과 구분하기 어렵습니다. 여기서는 missing 상태와 빈 주문 ID를 확인하고 조회 단계에서 멈춥니다.

</details>

### LAB 03-2. 응답 순서 바꾸기

[가상 화면](../labs/bookshop.html)에서 B-102를 조회한 직후 B-999를 선택하세요. 새로 조회하기 전에는 ‘조회 전’, 다시 누르면 ‘주문 없음’이 보여야 합니다. 원격에서도 탭의 상태가 바뀌는 순서는 같습니다. 지연 시간은 이 예제를 위해 설정한 값입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 350ms | 모의 지연 시간 | 고정 대기 대신 결과 조건을 쓴다. |
| 정답을 아는 테스트 | 코드가 기대 상태를 미리 받는다. | 운영에서는 완료·없음·오류를 함께 기다려 분기한다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 없는 번호에서 계속 기다림 | ready만 기다림 | missing도 종료 조건으로 확인 |
| 다른 주문의 금액이 출력됨 | 기존 결과가 남음 | 응답 순번과 표시된 주문 ID 대조 |

## 확인 문제

<details>
<summary>버튼이 눌리면 조회도 끝났나요?</summary>
<p>클릭 후에도 화면은 조회 중일 수 있습니다.</p>
</details>

<details>
<summary>B-999의 기한은 며칠인가요?</summary>
<p>주문이 없으므로 결정할 수 없습니다.</p>
</details>

<details>
<summary>버튼을 두 번 누르면 어느 응답을 표시하나요?</summary>
<p>현재 요청 순번과 일치하는 응답만 표시합니다.</p>
</details>

현재 탭에서 금액을 지워도 쿠키는 남을 수 있습니다. 다음 글에서 새 세션을 열어 확인합니다.

[실행 코드](../labs/run.py) · [검증 범위](../labs/validation.md) · [4강 →](04-isolation.md)
