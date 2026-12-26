# AgentCore Browser 05. 사람이 승인한 뒤 결제액이 달라졌다면요?

[← 4강](04-isolation.md) · [집중 연재 8강](../README.md) · [6강 →](06-replay.md)

상담원이 B-102의 16,000원을 보고 승인했습니다. 그 뒤 화면의 금액이 17,000원으로 바뀝니다. 아까 받은 승인으로 계속 진행하면 어느 금액을 검토한 셈이 될까요?

[실습 환경](../environment.md) · [용어 사전](../glossary.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-dcv-integration.html)

**로컬 Chrome 실습** · [실행 결과 바로 보기](#result) · [가상 서점 열기](../labs/bookshop.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실습에서 확인할 것 |
| --- | --- | --- |
| Live View | 실시간 관찰 창 | 지금 실행 중인 원격 화면을 본다. |
| 자동화 스트림 | 조작 통로 | Playwright가 클릭과 입력을 보낸다. |
| 승인 대상 | 확인한 주문 한 건 | 주문 ID·규정·기한·금액을 묶어 비교한다. |

## 2. 구조

**그림 05-1. 물리 구조: 두 경로로 보는 같은 탭**

```mermaid
flowchart TB
    P["내 PC · Playwright"] -->|자동화| B["AWS · 서점 탭"]
    B -->|Live View| H["검토자 · AWS 콘솔"]
```

**그림 05-2. 논리 구조: 금액 변경 시 승인 무효화**

```mermaid
flowchart LR
    R["검토 대기"] --> A["16000원 승인"]
    A -->|금액 유지| S["초안 저장 가능"]
    A -->|17000원으로 변경| X["승인 취소"]
    X --> R
```

Live View는 실행 중인 화면을 보거나 조작하는 수단입니다. 승인 대상과 변경 규칙은 서점 프로그램이 관리합니다. 화면을 지켜본 사실만으로 누가 어떤 거래를 승인했는지 증명할 수 없습니다.

## 3. 동작 흐름

**그림 05-3. 동작 흐름: 승인 이후의 변경**

```mermaid
sequenceDiagram
    autonumber
    participant H as 검토자
    participant T as 서점 탭
    participant P as 자동화
    H->>T: 16000원 검토 승인
    T-->>P: 저장 가능
    H->>T: 결제액 1000원 변경
    T->>T: 이전 승인 제거
    T-->>P: 저장 버튼 비활성
```

[서점](../labs/bookshop.html)에서 B-102 조회 → 검토 승인 → 결제액 1,000원 변경을 차례로 누르세요. 작업 기록에는 과거의 승인이 남지만 현재 버튼은 다시 잠깁니다.

## 4. 기능 한눈에

| 동작 | 코드 또는 설정 | 판정 기준 |
| --- | --- | --- |
| 현재 값 읽기 | `read(page)` | 16,000원 |
| 변경 감지 | `before != read(page)` | 17,000원 |
| 저장 가능 여부 | `save_enabled` | 변경 후 False |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　승인 시점과 저장 시점의 금액 → 재승인이 필요한 변경

1. **Skydive에 요청** “이 실습에서 ‘승인 시점과 저장 시점의 금액’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 로컬 Playwright와 Chromium 준비를 확인하고 가상 주문으로 진행하세요. AWS 세션이 필요한 단계는 비용과 종료 방법을 확인한 뒤 별도로 기록하세요. 첫 실습은 ‘LAB 05-1. Live View로 확인하고 변경 시 승인 취소’입니다.
3. **결과 확인** **재승인이 필요한 변경**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 보는 권한과 승인 권한은 같은가요?

실행기 계획 · 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 05-1. Live View로 확인하고 변경 시 승인 취소

로컬에서는 테스트 코드가 검토자 역할을 대신합니다. 변경 직전과 직후의 저장 버튼 상태를 비교하세요. [실습 환경](../environment.md)에서 준비한 가상 환경을 켜고 저장소 최상위에서 실행하세요.

<!-- lab: skip reason="Playwright와 로컬 Chromium 설치 후 직접 실행" -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 5
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Chrome 출력과 해설</summary>

```text
approved=16000 current=17000 save=blocked
```

승인 당시의 금액과 현재 금액 사이에 1,000원의 차이가 있습니다. 저장 버튼이 비활성화됐고 새 초안도 없습니다.

![결제액 변경 후 재검토가 필요해진 가상 서점](../labs/lesson-05.png)

</details>

### LAB 05-2. 같은 화면을 Live View에서 관찰하기

이번에는 2강의 조회까지만 수행하고 60초간 기다립니다. 콘솔에서 **자동화 코드와 사람이 동시에 클릭하지 않게** 사람이 조작할 시간대를 지정합니다.

[실행 준비](../environment.md#aws) 후에만 아래 유료 명령을 사용하세요.

<!-- lab: paid tier=cloud -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 2 --aws --region us-west-2 --hold 60
```

1. 같은 리전의 AgentCore 콘솔에서 Browsers와 이번 세션 ID를 찾습니다.
2. Live View를 열고 금액을 확인합니다. 제어 권한이 있으면 제어를 넘겨받아 승인과 변경을 직접 눌러 보세요.
3. 제어를 반환하고 세션 종료를 확인합니다. 단순 관찰 권한만 있다면 로컬 화면으로 같은 조건을 실험하세요.

[제어권 변경](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-managing-sessions.html)은 자동화 스트림 상태를 바꿀 수 있습니다. 연결이 끊어졌다면 현재 주문을 다시 읽고 승인 상태부터 확인하세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 60초 관찰 | 이 명령의 대기 시간 | 콘솔을 먼저 연다. |
| 로컬 승인 | 페이지 안에서만 값 비교 | 운영 시 서버가 승인자·대상·만료를 검증한다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| Live View가 비어 있음 | 다른 리전 또는 종료된 세션 | ID와 READY 상태 확인 |
| 제어 후 자동화가 멈춤 | 자동화 스트림 비활성화 | 제어 반환 후 연결 상태 확인 |

## 확인 문제

<details>
<summary>보는 권한과 승인 권한은 같은가요?</summary>
<p>화면 접근과 업무 승인은 별개입니다.</p>
</details>

<details>
<summary>금액 변경 후 필요한 조치는요?</summary>
<p>새 금액으로 다시 검토합니다.</p>
</details>

<details>
<summary>실습이 실제 환불을 실행하나요?</summary>
<p>탭 안에만 초안을 기록합니다.</p>
</details>

지금 보이는 화면으로는 1분 전 클릭 순서를 알기 어렵습니다. 다음 글은 그 순서를 복원합니다.

[실행 코드](../labs/run.py) · [검증 범위](../labs/validation.md) · [6강 →](06-replay.md)
