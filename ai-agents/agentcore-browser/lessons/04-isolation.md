# AgentCore Browser 04. 다음 상담에서 이전 고객의 쿠키가 보일까요?

[← 3강](03-stale-order.md) · [집중 연재 8강](../README.md) · [5강 →](05-live-view.md)

앞 고객의 주문이 화면에서 사라졌습니다. 그렇다면 같은 브라우저로 다음 고객의 상담을 시작해도 될까요? 이번에는 가짜 쿠키 한 개를 심어 두고 새 세션에서 그 값이 보이는지 확인합니다.

[실습 환경](../environment.md) · [용어 사전](../glossary.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-profiles.html)

**로컬 Chrome 실습** · [실행 결과 바로 보기](#result) · [가상 서점 열기](../labs/bookshop.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실습에서 확인할 것 |
| --- | --- | --- |
| 쿠키 | 사이트별 표식 | 실습용 lab 값만 확인 |
| 컨텍스트 | 탭들이 쓰는 보관함 | 같은 컨텍스트의 탭에서 사이트 상태 공유 가능 |
| 프로필 | 다음 세션으로 옮기는 보관함 | 선택한 쿠키와 로컬 저장소 상태를 이어 쓸 수 있다. |

## 2. 구조

**그림 04-1. 물리 구조: 서로 다른 세션 두 개**

```mermaid
flowchart TB
    P["실행기"] --> A["세션 A · 첫 번째 Chrome"]
    P --> B["세션 B · 두 번째 Chrome"]
    A --> X["쿠키 lab 존재"]
    B --> Y["쿠키 lab 없음"]
```

**그림 04-2. 논리 구조: 프로필을 쓰는 경우와 기본 실습**

```mermaid
flowchart LR
    A["세션 A"] -->|기본 실습| E["종료"]
    A -.->|선택 저장| F["브라우저 프로필"]
    F -.->|명시적으로 복원| C["후속 세션"]
```

상담 기록을 기억하는 AgentCore Memory와 웹사이트가 브라우저에 남긴 정보는 수명이 다릅니다. 대화 이력을 지워도 사이트 쿠키가 자동으로 사라진다고 가정할 수 없습니다.

## 3. 동작 흐름

**그림 04-3. 동작 흐름: 표식이 넘어가는지 검사**

```mermaid
sequenceDiagram
    autonumber
    participant P as 실행기
    participant A as 세션 A
    participant B as 세션 B
    P->>A: 테스트 쿠키 추가
    A-->>P: 표식 있음
    P->>A: 종료
    P->>B: 프로필 없이 시작
    B-->>P: 표식 없음
```

`bookshop.test`는 쿠키에 붙이는 가상의 사이트 이름입니다. 브라우저 컨텍스트의 API로 쿠키를 추가하고 읽으므로 이 주소로 이동하지 않습니다. 실제 사용자의 로그인 쿠키를 복사할 필요가 없습니다.

## 4. 기능 한눈에

| 동작 | 코드 또는 설정 | 판정 기준 |
| --- | --- | --- |
| 첫 상태 검사 | `context.cookies` | lab 없음 |
| 가짜 값 쓰기 | `add_cookies` | A에서 lab 확인 |
| 새로 열기 | `open_page` 두 번째 호출 | B에서 lab 없음 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　세션과 프로필의 재사용 범위 → 다음 상담으로 이어지는 쿠키

1. **Skydive에 요청** “이 실습에서 ‘세션과 프로필의 재사용 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 로컬 Playwright와 Chromium 준비를 확인하고 가상 주문으로 진행하세요. AWS 세션이 필요한 단계는 비용과 종료 방법을 확인한 뒤 별도로 기록하세요. 첫 실습은 ‘LAB 04-1. 두 세션과 브라우저 프로필 비교’입니다.
3. **결과 확인** **다음 상담으로 이어지는 쿠키**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 새 탭은 새 세션인가요?

실행기 계획 · 기본 제외 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 04-1. 두 세션과 브라우저 프로필 비교

A에서 표식이 실제로 저장됐는지 확인해야 B에서 사라진 결과를 해석할 수 있습니다. [실습 환경](../environment.md)에서 준비한 가상 환경을 켜고 저장소 최상위에서 실행하세요.

<!-- lab: skip reason="Playwright와 로컬 Chromium 설치 후 직접 실행" -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 4
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Chrome 출력과 해설</summary>

```text
session=A marker=present
session=B marker=absent
```

로컬에서는 새 Chrome 프로세스 두 개를 차례로 열었습니다. 원격 모드를 선택하면 같은 브라우저 식별자로 AgentCore 세션 두 개를 순서대로 시작합니다.

</details>

### LAB 04-2. 기본 세션 두 개를 비교하기

이 명령은 **세션 두 개**를 생성합니다. 각각의 세션 ID와 종료 요청을 확인하세요. 프로필은 연결하지 않습니다.

AWS 실행은 **유료 선택 실습**입니다. [권한과 종료 방법](../environment.md#aws)을 먼저 확인하세요.

<!-- lab: paid tier=cloud -->
```bash
python3 -B ai-agents/agentcore-browser/labs/run.py 4 --aws --region us-west-2
```

[프로필 관리 문서](https://docs.aws.amazon.com/bedrock-agentcore/latest/devguide/browser-profiles.html)에서 프로필 생성, 세션 상태 저장, 다음 세션 연결 순서를 확인해 보세요. 프로필을 사용하는 서비스라면 프로필 소유자와 상담 대상의 일치 여부를 서버에서 검사해야 합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 표식 1개 | 한 종류의 쿠키만 검사 | 모든 저장소의 격리 증거로 확대하지 않는다. |
| 프로필 미사용 | 기본 수명만 비교 | 복원 검증은 별도 테스트 계정 사용 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| A에서 값이 없음 | 도메인 불일치 | add_cookies와 cookies의 ORIGIN 확인 |
| B에서도 값이 있음 | 동일한 컨텍스트 재사용 | 서로 다른 세션 ID인지 확인 |

## 확인 문제

<details>
<summary>새 탭은 새 세션인가요?</summary>
<p>같은 컨텍스트의 탭은 쿠키를 공유할 수 있습니다.</p>
</details>

<details>
<summary>이 실습에 로그인이 필요한가요?</summary>
<p>가상 표식만 사용합니다.</p>
</details>

<details>
<summary>프로필을 저장한 뒤 세션을 끝내면 프로필은요?</summary>
<p>프로필 수명은 별도 관리해야 합니다.</p>
</details>

세션을 나누는 일과 사람이 승인한 내용을 확인하는 일도 각각 검사해야 합니다.

[실행 코드](../labs/run.py) · [검증 범위](../labs/validation.md) · [5강 →](05-live-view.md)
