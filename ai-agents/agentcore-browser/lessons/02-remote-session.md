# AgentCore Browser 02. 내 PC의 Python이 AWS의 탭을 어떻게 움직일까요?

[← 1강](01-first-lookup.md) · [집중 연재 8강](../README.md) · [3강 →](03-stale-order.md)

노트북에서 Python을 실행했는데 AWS 콘솔에 서점 화면이 뜹니다. 이때 노트북에는 명령을 보내는 프로그램이 있고, AWS에는 명령을 받을 브라우저가 있습니다. 두 곳을 잇는 데 어떤 값이 필요할까요?

[실습 환경](../environment.md) · [용어 사전](../glossary.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-quickstart-playwright.html)

**로컬 Chrome 실습** · [실행 결과 바로 보기](#result) · [가상 서점 열기](../labs/bookshop.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실습에서 확인할 것 |
| --- | --- | --- |
| 브라우저 식별자 | 어떤 장비를 쓸지 고르는 이름 | 관리형 기본값은 `aws.browser.v1` |
| 세션 ID | 이번 대여 번호 | 시작할 때 받아 종료할 때 사용 |
| CDP | 브라우저 조작 규약 | Playwright가 원격 Chrome에 명령을 보낸다. |

## 2. 구조

**그림 02-1. 물리 구조: 로컬 SDK와 AWS 브라우저**

```mermaid
flowchart TB
    S["내 PC · BrowserClient"] -->|세션 요청| A["AWS · AgentCore API"]
    P["내 PC · Playwright"] -->|서명된 WebSocket| C["AWS · Chrome 기본 탭"]
    A --> C
```

**그림 02-2. 논리 구조: 연결에 필요한 두 값**

```mermaid
flowchart LR
    I["세션 ID"] --> W["자동화 URL"]
    C["임시 AWS 자격 증명"] --> H["서명 헤더"]
    W --> D["CDP 연결"]
    H --> D
```

브라우저 식별자는 여러 번 재사용합니다. 세션 ID는 이번 실행을 구별합니다. 자동화 연결을 위해 만든 URL과 서명 헤더는 일반 디버그 로그에 남기지 마세요.

## 3. 동작 흐름

**그림 02-3. 동작 흐름: CDP 연결과 세션 종료**

```mermaid
sequenceDiagram
    autonumber
    participant C as 내 코드
    participant A as AgentCore
    participant B as 원격 Chrome
    C->>A: StartBrowserSession
    A-->>C: 세션 ID
    C->>B: 서명 헤더로 CDP 연결
    B-->>C: 기본 탭의 주문 결과
    C->>B: 연결 닫기
    C->>A: StopBrowserSession
```

[전체 코드](../labs/run.py)의 `remote`를 줄이면 다음과 같습니다. 연결 자체가 실패해도 바깥쪽 `finally`에 도달합니다.

```python
session = client.start(identifier="aws.browser.v1", session_timeout_seconds=180)
try:
    url, headers = client.generate_ws_headers()
    browser = chromium.connect_over_cdp(url, headers=headers, timeout=20000)
    try:
        page = browser.contexts[0].pages[0]
        page.set_content(SHOP.read_text(encoding="utf-8"))
        lookup(page)
    finally:
        browser.close()
finally:
    client.stop()
```

`SHOP`의 내용을 Python이 보냅니다. 원격 탭에서 `localhost`를 열면 그 주소는 원격 환경을 가리키므로 내 PC에서 실행한 서점 서버에는 연결되지 않습니다.

## 4. 기능 한눈에

| 동작 | 코드 또는 설정 | 판정 기준 |
| --- | --- | --- |
| 시작 | `client.start` | 세션 ID 반환 |
| 연결 | `generate_ws_headers` | URL과 헤더를 한 쌍으로 사용 |
| 탭 선택 | `contexts[0].pages[0]` | 기본 탭 유지 |
| 정리 | `client.stop` | 종료 요청 뒤 상태 재확인 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　세션 생성과 탭 연결 순서 → 명령을 보내는 곳과 실행되는 곳

1. **Skydive에 요청** “이 실습에서 ‘세션 생성과 탭 연결 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 로컬 Playwright와 Chromium 준비를 확인하고 가상 주문으로 진행하세요. AWS 세션이 필요한 단계는 비용과 종료 방법을 확인한 뒤 별도로 기록하세요. 첫 실습은 ‘LAB 02-1. 세션 생성과 Playwright 연결, 종료’입니다.
3. **결과 확인** **명령을 보내는 곳과 실행되는 곳**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 매 실행마다 달라질 값은 무엇인가요?

실행기 계획 · 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 02-1. 세션 생성과 Playwright 연결, 종료

먼저 로컬에서 제목과 주문 내용을 확인한 뒤 원격에서 비교할 기준을 만듭니다. [실습 환경](../environment.md)에서 준비한 가상 환경을 켜고 저장소 최상위에서 실행하세요.

<!-- lab: skip reason="Playwright와 로컬 Chromium 설치 후 직접 실행" -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 2
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Chrome 출력과 해설</summary>

```text
target=local title=종이숲 서점 · 반품 상담 연습
order=B-102 policy=P2-v2 days=3 amount=16000
```

첫 줄은 실행 위치와 제목이고 두 번째 줄은 업무 데이터입니다. 원격에서 확인할 값은 target=aws, 동일한 주문 네 필드와 세션 종료 상태입니다.

</details>

### LAB 02-2. AWS 기본 브라우저로 한 번 연결하기

가상 서점 HTML만 원격 탭에 보냅니다. 시작 직후 출력되는 세션 ID를 기록하세요. 화면 확인을 위해 30초 동안 탭을 유지합니다.

AWS 실행은 **유료 선택 실습**입니다. [권한과 종료 방법](../environment.md#aws)을 먼저 확인하세요.

<!-- lab: paid tier=cloud -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 2 --aws --region us-west-2 --hold 30
```

실행 중 같은 리전의 AgentCore 콘솔에서 Browsers → 해당 브라우저 → 해당 세션 → Live View를 여세요. 종료 요청 뒤 [상태 조회](../environment.md#stop)를 통해 이번 ID를 확인합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 세션 180초 | 실습 코드가 설정한 전체 수명 | 진행 중이어도 만료 가능 |
| CDP 연결 20초 | 연결 대기 시간은 별도 | 연결 실패 시에도 종료 요청 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 시작 단계에서 AccessDenied | 브라우저 시작 권한 누락 | 역할과 리전, StartBrowserSession 확인 |
| 시작 후 연결 실패 | 스트림 권한 또는 WebSocket 경로 문제 | ConnectBrowserAutomationStream 및 회사 프록시 확인 |

## 확인 문제

<details>
<summary>매 실행마다 달라질 값은 무엇인가요?</summary>
<p>세션 ID입니다.</p>
</details>

<details>
<summary>로컬 파일을 원격 탭이 직접 여나요?</summary>
<p>Python이 읽은 HTML 내용을 전송합니다.</p>
</details>

<details>
<summary>CDP 연결 전에 예외가 나면요?</summary>
<p>세션 ID를 받았다면 바깥 finally가 종료를 요청합니다.</p>
</details>

연결에 성공해도 화면의 값이 방금 요청한 주문의 것인지 확인해야 합니다.

[실행 코드](../labs/run.py) · [검증 범위](../labs/validation.md) · [3강 →](03-stale-order.md)
