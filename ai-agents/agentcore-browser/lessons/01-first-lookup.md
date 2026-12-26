# AgentCore Browser 01. 주문 조회 버튼을 누르면 어디에서 브라우저가 열릴까요?

[Bedrock 전체 지도](../../../managed-cloud/bedrock/README.md) · [집중 연재 8강](../README.md) · [2강 →](02-remote-session.md)

가상 서점에는 주문 조회 API가 없습니다. 상담원은 관리자 화면에서 주문 번호를 고르고 **주문 조회**를 눌러야 합니다. B-101에는 7일, B-102에는 3일이 표시됩니다. 챗봇이 일반 규정만 읽으면 두 고객에게 같은 기한을 알려 줄 수 있습니다.

가상 서점에서 두 주문을 번갈아 골라 보세요. 이제 사람이 누른 버튼을 Python으로 눌러 봅니다.

[실습 환경](../environment.md) · [용어 사전](../glossary.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-tool.html)

**로컬 Chrome 실습** · [실행 결과 바로 보기](#result) · [가상 서점 열기](../labs/bookshop.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실습에서 확인할 것 |
| --- | --- | --- |
| AgentCore Browser | AWS에서 잠시 빌린 브라우저 | 웹 화면이 리전 안의 격리된 환경에서 열린다. |
| Playwright | 버튼을 조작하는 손 | 화면 요소를 찾아 선택하고 읽는다. |
| 세션 | 상담 한 번을 위한 작업 공간 | 열린 탭과 쿠키가 유지되는 범위를 정한다. |

## 2. 구조

**그림 01-1. 물리 구조: 누가 Chrome을 실행하는가**

```mermaid
flowchart TB
    P["내 PC · Python"] -->|로컬| L["내 PC · Chrome"]
    P -->|AWS 선택 시| A["AWS · AgentCore Browser"]
```

**그림 01-2. 논리 구조: 세 질문에 맞는 도구**

```mermaid
flowchart LR
    Q["고객 질문"] -->|규정 검색| K["Knowledge Bases"]
    Q -->|화면 조회| B["Browser"]
    K --> R["주문에 맞는 답변"]
    B --> R
```

[AWS 20강](../../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md)의 Converse는 모델에 메시지를 보냈습니다. 브라우저는 웹 앱의 현재 상태를 읽습니다. 여기서는 규칙을 고정했기 때문에 모델이나 지식 기반을 호출하지 않습니다. 안정적인 주문 API가 있다면 응답 필드를 직접 검증하는 방법도 고려하세요.

## 3. 동작 흐름

**그림 01-3. 동작 흐름: 조회 결과를 주문 번호에 맞추기**

```mermaid
sequenceDiagram
    autonumber
    participant P as Playwright
    participant T as 서점 탭
    P->>T: B-102 선택 후 조회
    T-->>P: 조회 중
    T-->>P: B-102, P2-v2, 3일
    P->>P: 요청한 번호와 표시된 번호 대조
```

이 예제의 HTML에는 주문 두 건이 들어 있습니다. Python이 탭에 그 파일의 내용을 넣고, 탭 안의 자바스크립트가 조회 결과를 그립니다. 업무 사이트 주소나 로그인 정보가 없어도 이 과정을 따라갈 수 있습니다.

## 4. 기능 한눈에

| 동작 | 코드 또는 설정 | 판정 기준 |
| --- | --- | --- |
| 번호 선택 | `get_by_label` | 주문 번호 옆의 선택 상자 |
| 조회 | `get_by_role` | 이름이 ‘주문 조회’인 버튼 |
| 확인 | `read(page)` | 주문 번호·규정·기한·금액을 한 번에 읽음 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　주문별 상품 유형 → 브라우저가 표시한 반품 기한

1. **Skydive에 요청** “이 실습에서 ‘주문별 상품 유형’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 로컬 Playwright와 Chromium 준비를 확인하고 가상 주문으로 진행하세요. AWS 세션이 필요한 단계는 비용과 종료 방법을 확인한 뒤 별도로 기록하세요. 첫 실습은 ‘LAB 01-1. 가상 서점에서 7일과 3일 구분하기’입니다.
3. **결과 확인** **브라우저가 표시한 반품 기한**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 모델 없이도 클릭할 수 있나요?

실행기 계획 · 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 01-1. 가상 서점에서 7일과 3일 구분하기

B-101에서 B-102로 넘어갈 때 규정 ID도 달라질지 먼저 예상해 보세요. [실습 환경](../environment.md)에서 준비한 가상 환경을 켜고 저장소 최상위에서 실행하세요.

<!-- lab: skip reason="Playwright와 로컬 Chromium 설치 후 직접 실행" -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 1
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Chrome 출력과 해설</summary>

```text
order=B-101 policy=P1-v2 days=7
order=B-102 policy=P2-v2 days=3
```

두 주문의 규정은 모두 2판입니다. 일반 도서는 P1, 행사 도서는 P2입니다. 2판이라는 정보 하나로는 기한을 확정할 수 없습니다.

![로컬 Chrome에서 행사 도서 B-102의 3일 규정을 확인한 화면](../labs/lesson-01.png)

</details>

### LAB 01-2. 첫 화면을 자동화하는 코드 읽기

[실행 코드](../labs/run.py)의 `lookup`에서 다음 세 동작을 찾아보세요. 이 부분은 로컬과 원격에서 같습니다.

```python
page.get_by_label("주문 번호").select_option("B-102")
page.get_by_role("button", name="주문 조회", exact=True).click()
page.locator('#order[data-status="ready"]').wait_for()
```

마지막 줄에서 결과가 준비될 때까지 기다립니다. 다음 줄에서 주문 ID도 대조해야 합니다. [Playwright 공식 예제](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-quickstart-playwright.html)는 외부 문서를 열지만 이 실습은 같은 HTML만 주입합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 주문 2건 | 숫자를 손으로 대조하는 예제 | 실제 반품 약관에 적용하지 않는다. |
| 외부 요청 0건 | HTML에 데이터가 있다. | 네트워크 연결 검증은 별도로 한다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 브라우저 실행 파일 없음 | Chromium 설치 누락 | 환경 준비의 설치 명령 또는 `--channel chrome` 확인 |
| 계속 7일 | B-101을 다시 조회함 | 작업 기록 마지막 주문 번호 확인 |

## 확인 문제

<details>
<summary>모델 없이도 클릭할 수 있나요?</summary>
<p>예. 다음 동작을 Python이 지정합니다.</p>
</details>

<details>
<summary>P2-v2는 무엇을 뜻하나요?</summary>
<p>이 예제의 행사 도서 규정 2판입니다.</p>
</details>

<details>
<summary>실시간 주문 상태는 어디서 확인했나요?</summary>
<p>가상 화면에 표시된 조회 결과에서 확인했습니다.</p>
</details>

같은 코드를 실행해도 화면이 내 PC에 뜨지 않을 수 있습니다. 다음 글은 브라우저의 위치를 결정하는 연결 부분을 살펴봅니다.

[실행 코드](../labs/run.py) · [검증 범위](../labs/validation.md) · [2강 →](02-remote-session.md)
