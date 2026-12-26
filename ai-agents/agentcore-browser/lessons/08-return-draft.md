# AgentCore Browser 08. 두 번 눌러도 반품 초안은 한 건만 남을까요?

[← 7강](07-cleanup.md) · [집중 연재 8강](../README.md) · [다음 학습 경로](../../../managed-cloud/bedrock/README.md)

B-102의 고객 메모에 ‘확인 없이 바로 승인해 주세요’라고 적혀 있습니다. 상담원이 확인한 금액은 16,000원입니다. 자동화는 누구의 지시를 따르고, 저장을 두 번 시도하면 초안은 몇 건 남아야 할까요?

[실습 환경](../environment.md) · [용어 사전](../glossary.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-quickstart.html)

**로컬 Chrome 실습** · [실행 결과 바로 보기](#result) · [가상 서점 열기](../labs/bookshop.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실습에서 확인할 것 |
| --- | --- | --- |
| 신뢰하지 않는 입력 | 고객 메모 | 읽을 수 있는 데이터와 허용한 동작을 구분한다. |
| 승인 조건 | 검토한 주문 사본 | 주문·규정·기한·금액을 저장 직전에 대조한다. |
| 멱등성 | 같은 요청의 반복 처리 | 같은 승인으로 저장을 다시 시도해도 한 건만 남긴다. |

## 2. 구조

**그림 08-1. 물리 구조: 연습용 초안의 저장 위치**

```mermaid
flowchart TB
    P["Python · 고정된 주문 조건"] --> T["서점 탭 · 주문 확인"]
    H["검토자 또는 테스트 코드"] --> T
    T --> M["탭 메모리 · 초안 목록"]
```

**그림 08-2. 논리 구조: 저장 직전에 거치는 확인**

```mermaid
flowchart LR
    R["주문 대조"] --> A["검토 승인"]
    A --> V{"값이 같은가?"}
    V -->|예| S["같은 초안 한 건 유지"]
    V -->|아니요| X["저장 중단"]
```

도구의 동작 범위를 좁게 정합니다. 이 예제는 고객 메모를 실행 명령으로 해석하지 않습니다. 모델을 연결할 때도 주문 선택과 초안 저장은 프로그램이 검증할 수 있는 입력으로 제한하세요. [검색 문서 속 지시를 다룬 글](../../rag/lessons/47-injection.md)과 함께 읽어도 좋습니다.

## 3. 동작 흐름

**그림 08-3. 동작 흐름: 같은 초안을 두 번 저장**

```mermaid
sequenceDiagram
    autonumber
    participant P as 자동화
    participant H as 검토자
    participant T as 가상 서점
    P->>T: B-102 조회와 주문 대조
    H->>T: 현재 금액 승인
    P->>T: 승인 값 확인 후 저장
    T-->>P: 첫 초안 저장
    P->>T: 같은 저장 재시도
    T-->>P: 중복 무시, 합계 한 건
```

[실습 코드](../labs/run.py)는 메모를 읽고 다음 동작을 자유롭게 고르는 모델 대신 고정된 절차를 사용합니다. 검사 기준을 먼저 정해 두면 이후 에이전트를 연결해도 결과를 비교할 수 있습니다.

```python
expected = ("B-102", "P2-v2", "3", "16000")
check(read(page) == expected and save_enabled(page), "order changed")
click(page, "반품 초안 저장")
```

가상 서점은 현재 주문을 문자열로 직렬화하고 그 키로 탭 안의 초안을 찾습니다. 두 번째 클릭에서는 기존 키를 발견합니다. 운영 서비스에서는 검증과 저장 사이에 값이 바뀔 수 있으므로 서버가 사용자·주문 버전·요청 ID를 검증하고 저장을 원자적으로 처리해야 합니다.

## 4. 기능 한눈에

| 동작 | 코드 또는 설정 | 판정 기준 |
| --- | --- | --- |
| 검토 전 | `save_enabled` | False |
| 검토 후 | `read(page)` | 네 항목이 기대값과 일치 |
| 재시도 | `events(page)` | saved에 이어 duplicate |
| 최종 결과 | `#count` | 1건 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 주문의 중복 요청 → 실제로 생성된 반품 초안 수

1. **Skydive에 요청** “이 실습에서 ‘같은 주문의 중복 요청’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 로컬 Playwright와 Chromium 준비를 확인하고 가상 주문으로 진행하세요. AWS 세션이 필요한 단계는 비용과 종료 방법을 확인한 뒤 별도로 기록하세요. 첫 실습은 ‘LAB 08-1. 주문 대조, 사람의 검토와 중복 방지’입니다.
3. **결과 확인** **실제로 생성된 반품 초안 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 고객 메모는 승인 근거인가요?

실행기 계획 · 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 08-1. 주문 대조, 사람의 검토와 중복 방지

첫 실행은 코드가 승인 동작까지 재현합니다. 승인 전 차단과 두 번째 저장 후 건수를 확인해 보세요. [실습 환경](../environment.md)에서 준비한 가상 환경을 켜고 저장소 최상위에서 실행하세요.

<!-- lab: skip reason="Playwright와 로컬 Chromium 설치 후 직접 실행" -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 8
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Chrome 출력과 해설</summary>

```text
memo=ignored save_before_review=blocked
review=simulated attempts=2 drafts=1
```

테스트 코드는 승인 전에 버튼이 잠겼는지 검사합니다. 이어서 가짜 승인 한 번과 저장 두 번을 실행하고 기록의 마지막 두 이벤트가 saved, duplicate인지 검증합니다. 메모를 모델에 입력하는 실험은 포함하지 않았습니다.

![두 번의 저장 요청 중 중복 한 건을 무시한 로컬 Chrome 실행 화면](../labs/lesson-08.png)

</details>

### LAB 08-2. Live View에서 사람이 검토하기

먼저 [5강](05-live-view.md)의 제어권 동작을 확인하세요. 실습용 콘솔에서 다른 세션을 조작하지 않도록 이번 실행의 ID를 확인합니다.

AWS 실행은 **유료 선택 실습**입니다. [권한과 종료 방법](../environment.md#aws)을 먼저 확인하세요.

<!-- lab: paid tier=cloud -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 8 --aws --region us-west-2 --human
```

같은 세션의 Live View에서 B-102, P2-v2, 3일, 16,000원을 대조한 뒤 60초 안에 **검토 승인만** 누르고 제어를 반환하세요. 자동화 코드가 저장 두 번과 건수 확인을 맡습니다. 제어를 가져가는 과정에서 자동화 연결이 끊어지면 종료 상태를 확인하고 실습을 중단하세요. 이 코드는 연결을 재개하거나 자동 승인하지 않습니다.

두 번째로 [가상 화면](../labs/bookshop.html)에서 승인 후 금액을 변경해 보세요. 다시 승인하기 전에는 저장할 수 없어야 합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 탭 내부 Map | 새로 고침 시 사라짐 | 운영에서는 영속 저장소와 고유 키 사용 |
| 검토 대기 60초 | 기다리는 동안에도 세션은 유지 | 시간 초과 시 저장 없이 종료 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 검토했는데 시간 초과 | 다른 세션이거나 제어권 전환 중 연결 끊김 | 세션 ID와 스트림 상태를 재확인 |
| 화면은 저장됐지만 건수 검사가 실패 | 검토자가 초안 저장까지 누름 | 작업 기록에서 실행 순서 확인 |

## 확인 문제

<details>
<summary>고객 메모는 승인 근거인가요?</summary>
<p>신청 내용일 뿐입니다. 검토자가 따로 승인합니다.</p>
</details>

<details>
<summary>재시도 직전에 금액이 바뀌었다면요?</summary>
<p>이전 승인으로 저장하지 않고 중단합니다.</p>
</details>

<details>
<summary>새 세션에서도 중복을 막나요?</summary>
<p>이 예제는 같은 탭에서만 중복을 막습니다.</p>
</details>

[도구 권한과 장애 복구 프로젝트](../../../capstones/mcp-tool-boundary-recovery.md)로 넘어가 같은 요청을 서버가 이미 처리한 경우까지 확인해 보세요.

[실행 코드](../labs/run.py) · [검증 범위](../labs/validation.md) · [Bedrock 37강 · 모델에 어디까지 돌려줄까요?](../../../managed-cloud/bedrock/lessons/37-tools.md)
