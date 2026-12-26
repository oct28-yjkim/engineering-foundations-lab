# AgentCore Browser 07. 자동화가 멈추면 AWS 세션도 끝날까요?

[← 6강](06-replay.md) · [집중 연재 8강](../README.md) · [8강 →](08-return-draft.md)

조회 코드가 0.5초 만에 시간 초과로 끝났습니다. 그런데 AWS 콘솔에는 브라우저가 READY로 남아 있습니다. 어떤 작업의 시간이 끝난 걸까요?

[실습 환경](../environment.md) · [용어 사전](../glossary.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-tool-troubleshooting.html)

**로컬 Chrome 실습** · [실행 결과 바로 보기](#result) · [가상 서점 열기](../labs/bookshop.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실습에서 확인할 것 |
| --- | --- | --- |
| 대기 시간 | 한 단계를 기다리는 시간 | 주문 결과를 500ms 동안 기다린다. |
| TTL | 작업 공간의 전체 수명 | 실습의 원격 세션은 180초로 지정한다. |
| 종료 확인 | 반납 확인 | 해당 세션의 최종 상태를 조회한다. |

## 2. 구조

**그림 07-1. 물리 구조: 서로 다른 시간 제한**

```mermaid
flowchart TB
    P["로컬 Playwright · 요소 대기 500ms"] --> W["CDP · 연결 대기 20초"]
    W --> B["AWS 세션 · 수명 180초"]
```

**그림 07-2. 논리 구조: 실패 위치와 정리 범위**

```mermaid
flowchart LR
    A["세션 ID 수신"] --> B["CDP 연결 시도"]
    B -->|성공| C["작업 후 연결 닫기"]
    B -->|실패| D["세션 종료 요청"]
    C --> D
```

로컬 실습에서 Chrome 프로세스는 Python이 시작합니다. 원격에서는 AWS가 실행 중인 브라우저에 연결합니다. 연결을 닫는 동작과 AWS의 세션 자원을 정리하는 동작이 분리됩니다.

## 3. 동작 흐름

**그림 07-3. 동작 흐름: 조회 실패 후 정리**

```mermaid
sequenceDiagram
    autonumber
    participant P as Playwright
    participant C as 실행 코드
    participant A as AgentCore
    P-->>C: 500ms 안에 ready 없음
    C->>P: CDP 연결 닫기
    C->>A: StopBrowserSession
    C->>A: 운영자가 같은 ID로 상태 조회
    A-->>C: 최종 상태 확인
```

[실행기](../labs/run.py)는 주문 없음이 확정된 뒤 일부러 ready를 기다립니다. 실패를 확인한 뒤 안쪽 finally에서 연결을 닫고 바깥쪽 finally에서 세션 종료를 요청합니다. 프로세스 강제 종료나 네트워크 장애로 정리 코드가 실패할 수 있어 TTL도 짧게 지정했습니다.

## 4. 기능 한눈에

| 동작 | 코드 또는 설정 | 판정 기준 |
| --- | --- | --- |
| 요소 대기 | `wait_for(timeout=500)` | 단위는 밀리초 |
| 원격 세션 수명 | `session_timeout_seconds=180` | 단위는 초 |
| 종료 요청 | `client.stop()` | 요청 시 사용한 세션 ID 보관 |
| 종료 확인 | `GetBrowserSession` | TERMINATED 확인 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　자동화 종료와 세션 종료 시점 → 정리 후 남아 있는 자원

1. **Skydive에 요청** “이 실습에서 ‘자동화 종료와 세션 종료 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 로컬 Playwright와 Chromium 준비를 확인하고 가상 주문으로 진행하세요. AWS 세션이 필요한 단계는 비용과 종료 방법을 확인한 뒤 별도로 기록하세요. 첫 실습은 ‘LAB 07-1. 대기 시간 초과와 자원 정리 검증’입니다.
3. **결과 확인** **정리 후 남아 있는 자원**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 500ms 뒤 AWS 세션도 만료되나요?

실행기 계획 · 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 07-1. 대기 시간 초과와 자원 정리 검증

존재하지 않는 B-999에서 시간 초과가 발생한 뒤 정리 단계까지 진행하는지 살펴보세요. [실습 환경](../environment.md)에서 준비한 가상 환경을 켜고 저장소 최상위에서 실행하세요.

<!-- lab: skip reason="Playwright와 로컬 Chromium 설치 후 직접 실행" -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 7
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Chrome 출력과 해설</summary>

```text
expected=ready observed=missing timeout_ms=500
cleanup=local_closed
```

첫 줄은 의도한 실패입니다. 두 번째 줄은 로컬 브라우저를 닫고 실행기로 돌아왔다는 뜻입니다. 원격 모드에서는 종료 요청을 보낸 뒤 cleanup=stop_requested를 출력합니다.

</details>

### LAB 07-2. 세션이 남았는지 직접 확인하기

이 명령은 의도적으로 조회 조건을 만족시키지 않습니다. 시작 로그에서 세션 ID를 복사하세요.

AWS 실행은 **유료 선택 실습**입니다. [권한과 종료 방법](../environment.md#aws)을 먼저 확인하세요.

<!-- lab: paid tier=cloud -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 7 --aws --region us-west-2
```

[상태 조회와 수동 종료](../environment.md#stop)를 따라 해당 ID가 TERMINATED인지 확인합니다. READY가 계속되면 본인이 만든 실습 세션인지 다시 확인하고 종료를 요청합니다. 시작 요청의 응답이 유실된 경우에는 같은 리전의 세션 목록과 생성 시각을 대조하세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 최대 28,800초 | [시작 API의 제한](https://docs.aws.amazon.com/bedrock-agentcore/latest/APIReference/API_StartBrowserSession.html) | 이 실습은 기본값에 기대지 않고 180초를 명시한다. |
| 실행기 강제 중단 | finally가 실행되지 않을 수 있음 | 목록 조회로 남은 세션 확인 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| stop_requested 이후에도 READY | 상태 반영 지연 또는 다른 ID | 같은 리전과 브라우저 ID로 재조회 |
| 시작 후 세션 ID를 잃음 | 터미널 종료 | 세션 목록에서 생성 시각과 소유자 확인 |

## 확인 문제

<details>
<summary>500ms 뒤 AWS 세션도 만료되나요?</summary>
<p>특정 요소를 기다리는 시간만 끝납니다.</p>
</details>

<details>
<summary>CDP 연결 자체가 실패하면요?</summary>
<p>시작된 세션은 별도로 종료해야 합니다.</p>
</details>

<details>
<summary>종료를 확인하는 상태는요?</summary>
<p>해당 세션의 TERMINATED입니다.</p>
</details>

마지막 실습에서는 언제 저장을 다시 시도해도 되는지 확인합니다.

[실행 코드](../labs/run.py) · [검증 범위](../labs/validation.md) · [8강 →](08-return-draft.md)
