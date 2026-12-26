# Bedrock 21. 근거와 일치하는데 고객에게는 틀린 답일까요?

[20강](./20-apply.md) ← [서점 상담 실습](../README.md#practice) → [25강](./25-cache.md)

상담봇이 구판의 ‘7일’ 문장을 그대로 인용했습니다. 인용 자체는 정확합니다. 하지만 B-102는 2판이 적용돼 3일입니다. 시스템이 왜 서로 다른 두 질문을 해야 하는지 확인합니다.

**로컬 실습** · [결과 바로 보기](#result) · [기본 문제](../labs/basics.md#local-21) · [실습 환경](../environment.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 이번 주문에서 확인할 것 |
| --- | --- | --- |
| 근거 일치 | 제공한 문서로 답을 설명할 수 있는가 | 기한이 조항과 맞는지 검사 |
| 관련성 | 고객이 물은 내용에 답하는가 | 반품 질문에 배송일을 말하는지 구분 |
| 적용 버전 | 이번 주문에 유효한 판 | B-102는 P2-v2 |

## 2. 구조

**그림 21-1. 물리 구조: 두 검사의 데이터 출처**

```mermaid
flowchart TB
    R["주문 저장소"] --> A["서점 · 판본 대조"]
    A -->|근거와 질문, 후보 답변| B["Bedrock · 근거 검사"]
```

**그림 21-2. 논리 구조: 서점에서 추가로 확인할 조건**

```mermaid
flowchart LR
    D["규정 P2-v1, 7일"] --> M["7일 답변과 일치"]
    D --> X["주문 2판과 불일치"]
    X --> H["안내 보류"]
```

정답이 틀려도 엉뚱한 문서와는 완벽하게 일치할 수 있습니다. 여러 판을 한꺼번에 넣으면 근거 검사에서 참고하는 자료 범위가 넓어집니다. 주문 기준일과 규정 버전으로 먼저 좁히세요.

## 3. 동작 흐름

**그림 21-3. 동작 흐름: 두 판과 두 답변을 교차 비교**

```mermaid
sequenceDiagram
    autonumber
    participant O as 주문 정보
    participant V as 검산 코드
    participant D as 규정집
    O->>V: 2판 적용
    D->>V: 1판 7일과 2판 3일
    V->>V: 기한과 판본을 각각 비교
```

로컬에서는 문서에 적힌 숫자와 답의 숫자를 직접 대조합니다. 실제 Contextual Grounding은 제공한 참고 자료와 질문으로 근거 일치 및 관련성을 평가합니다. 이 두 점수는 로컬의 0과 1로 환산할 수 없습니다.

## 4. 기능 한눈에

| 확인할 대상 | 필드 또는 함수 | 해석 |
| --- | --- | --- |
| 참고 자료 | `grounding_source` | 해당 규정 본문 |
| 질문 | `query` | 반품 기한 질문 |
| 후보 답변 | `guard_content` | 근거를 검사할 응답 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　인용한 판본과 주문 판본 → 근거 일치와 실제 정답의 차이

1. **Skydive에 요청** “이 실습에서 ‘인용한 판본과 주문 판본’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 21-1. 틀린 규정을 정확히 인용하는 경우’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 4줄입니다. 첫 줄이 `source=P2-v1 answer=7d match=1 current=0`인지 확인하세요. “**근거 일치와 실제 정답의 차이**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 첫 줄은 왜 틀렸나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 21-1. 틀린 규정을 정확히 인용하는 경우

첫 줄에서 match와 current가 다른 이유를 찾아보세요. current는 이 주문에 적용되는 판을 뜻합니다.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 21
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Python 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
source=P2-v1 answer=7d match=1 current=0
source=P2-v1 answer=3d match=0 current=0
source=P2-v2 answer=7d match=0 current=1
source=P2-v2 answer=3d match=1 current=1
```

첫 줄의 7일은 구판과 일치하지만 이번 주문에 적용할 수 없습니다. 세 번째 줄은 올바른 문서를 골랐지만 답이 틀렸습니다. 검색 필터를 고칠 사례와 생성 단계를 점검할 사례가 갈립니다.

</details>

### LAB 21-2. ApplyGuardrail 요청 읽기

20강과 달리 `source`가 OUTPUT입니다. 2판 원문, 질문, 일부러 틀리게 만든 7일 답변을 서로 다른 블록에 넣습니다.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 21 --request
```

한국어는 [언어 지원표](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-supported-languages.html)에서 근거 검사의 Standard 등급을 확인하세요. 이 등급에는 교차 리전 추론이 필요합니다. `grounding_source` 또는 `query`만 붙인 부분은 다른 필터의 검사 범위에서 제외되므로 세 블록에 대한 정책 적용 범위를 확인하세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 숫자 대조 | 표현의 의미와 관련성 미검사 | 실제 점수와 임곗값을 따로 검토 |
| 검사 대상 | 이미 선택한 자료 기준 | 최신성·접근 권한은 검색 전에 검사 |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
| --- | --- | --- |
| 구판 답변이 근거 검사를 통과 | 잘못된 참고 자료 제공 | 주문에 기록한 판과 참조의 버전 비교 |
| 근거 검사 내역 없음 | INPUT으로 요청 | OUTPUT과 세 가지 콘텐츠 블록 확인 |

## 확인 문제

<details>
<summary>첫 줄은 왜 틀렸나요?</summary>
<p>주문에 맞는 판이 아닙니다.</p>
</details>

<details>
<summary>세 번째 줄은 무엇을 의심하나요?</summary>
<p>검색 이후의 생성 또는 문맥 전달입니다.</p>
</details>

<details>
<summary>두 비트는 AWS 점수인가요?</summary>
<p>로컬에서 직접 비교한 표시입니다.</p>
</details>

[검색 필터](09-filter.md)에서 판본을 먼저 고른 뒤 [인용 검사](11-citations.md)로 돌아가 같은 질문을 대조해 보세요.

[용어 사전](../glossary.md) · [실습 코드](../labs/shop.py) · [검증 범위](../labs/validation.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock/latest/userguide/guardrails-contextual-grounding-check.html) · [25강](./25-cache.md)
