# Bedrock 05. JSON 형식은 맞는데 왜 7일로 안내했을까요?

[전체 지도](../README.md) ← [서점 상담 실습](../README.md#practice) → [09강](./09-filter.md)

상담 화면이 반품 기한을 숫자로 받도록 바꿨습니다. ‘삼 일’ 같은 답변은 사라졌지만 B-102에 7일이라는 숫자가 들어왔습니다. 화면은 왜 오류를 표시하지 않았을까요?

**로컬 실습** · [결과 바로 보기](#result) · [기본 문제](../labs/basics.md#local-05) · [실습 환경](../environment.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 이번 주문에서 확인할 것 |
| --- | --- | --- |
| 구조화 출력 | 빈칸이 정해진 양식 | 응답에 필요한 필드와 자료형을 정한다. |
| JSON Schema | 양식 검사표 | days가 정수인지 확인한다. |
| 업무 규칙 | 주문별 정답표 | 행사 도서 2판에 3일이 맞는지 대조한다. |

## 2. 구조

**그림 05-1. 물리 구조: 모델과 서점의 역할**

```mermaid
flowchart TB
    P["서점 서버"] -->|Converse| B["Bedrock 지원 모델"]
    B -->|JSON| A["서점의 주문 검증 코드"]
```

**그림 05-2. 논리 구조: 두 단계의 검증**

```mermaid
flowchart LR
    A["응답"] --> T["형식 검사"]
    T -->|정상| C["규정 내용 대조"]
    T -->|오류| E["invalid"]
    C -->|불일치| R["review"]
    C -->|일치| F["answer"]
```

이번 예제의 정답표는 B-102, P2-v2, 3일입니다. JSON에서 정수 7과 정수 3은 같은 타입입니다. 정책별 기한이 바뀌면 최신 주문 데이터를 읽을 수 있는 애플리케이션이 어느 수가 맞는지 판정합니다.

## 3. 동작 흐름

**그림 05-3. 동작 흐름: 모양은 같은 두 답변**

```mermaid
sequenceDiagram
    autonumber
    participant S as 서점
    participant V as 검산 코드
    S->>V: P2-v2와 정수 7
    V-->>S: 형식 통과, 내용 검토
    S->>V: P2-v2와 정수 3
    V-->>S: 안내 가능
```

`shop.py`는 `policy_id`, `days`, `decision` 세 필드를 요구합니다. 처음 두 출력은 형식을 만족하고 세 번째는 문자열이어서 탈락합니다. Python의 `bool`도 정수 하위 타입이므로 이 예제는 `type(days) is int`로 검사합니다.

## 4. 기능 한눈에

| 확인할 대상 | 필드 또는 함수 | 해석 |
| --- | --- | --- |
| 형식 | `outputConfig.textFormat` | Converse에서 JSON Schema 지정 |
| 필수 항목 | `required` | 누락 여부 |
| 추가 항목 | `additionalProperties: false` | 정의하지 않은 키 차단 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표** 자료형 검사와 규정 대조는 서로 다른 오류를 발견합니다. 행사 도서 주문 B-102에 적용할 규정은 2판입니다.

1. **Skydive에 요청** “형식이 맞는 7일을 왜 보류해야 할까요? 우선 비교할 두 조건만 화면에서 짚고 내 예측을 기다려 줘.”
2. **직접 실습** 로컬 예제의 숫자 3, 숫자 7, 문자열 ‘3’을 비교합니다. 각 값을 형식과 실제 규정 두 칸으로 나눠 예상하세요. 아래 Python 예제를 실행하세요.
3. **결과 확인** 숫자 3은 answer, 숫자 7은 review, 문자열 ‘3’은 invalid입니다. 두 번째 블록에서는 요청 구조를 직접 읽습니다. 실제 API 호출은 없습니다. Skydive에 판단의 근거가 된 줄을 짚어 달라고 하세요.

**마무리 질문** 형식 검사만 했다면 어느 오답이 사용자에게 전달될까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 05-1. 같은 3을 숫자와 문자열로 보내기

세 응답 중 형식 오류로 거부되는 것과 상담 검토로 넘기는 것을 나눠 보세요.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 05
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Python 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
days=3 result=answer
days=7 result=review
days='3' result=invalid
```

정수 7은 잘못된 기한이지만 파싱 가능한 응답입니다. 일치하지 않는 값을 임의로 3으로 덮어쓰면 모델의 오류를 찾기 어려워집니다. 원래 판정은 검토로 남깁니다.

</details>

### LAB 05-2. Converse 요청 읽기

저장소 최상위에서 다음 명령을 실행하면 모델에 보낼 예제 JSON만 출력합니다.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 05 --request
```

`textFormat.type`은 `json_schema`입니다. `structure.jsonSchema.schema`에는 JSON으로 직렬화한 문자열이 들어갑니다. 같은 정답표를 유지한 채 지시문을 바꾸어 결과를 비교할 때는 [프롬프트 버전](https://docs.aws.amazon.com/bedrock/latest/userguide/prompt-management.html)도 같이 기록하세요.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 정답 한 건 | 데이터를 고정한 예제 | 실제 주문별 기준은 신뢰하는 저장소에서 읽는다. |
| 스키마 지원 범위 | 모델과 API에 따라 다름 | 지원 모델과 허용 키워드를 확인한다. |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
| --- | --- | --- |
| ValidationException | 지원하지 않는 스키마 | 모든 object에 추가 속성 금지가 있는지 확인 |
| 숫자는 정상인데 고객 항의 | 적용 버전 오류 | 주문 당시 규정 ID와 대조 |

## 확인 문제

<details>
<summary>정수 7은 어떤 검사에서 걸릴까요?</summary>
<p>주문별 규정 대조입니다.</p>
</details>

<details>
<summary>문자열 3을 왜 거부하나요?</summary>
<p>이 계약은 정수만 받습니다.</p>
</details>

<details>
<summary>규정 3판을 처음 봤다면요?</summary>
<p>2판의 값을 복사하지 않고 검토를 요청합니다.</p>
</details>

[기존 AI 엔지니어링 실습](../../../ai-agents/ai-engineering/lessons/01-structured-output.md)에서 입력 오류를 더 살펴보고 다음 글에서 정답표에 쓸 조항을 찾아봅니다.

[용어 사전](../glossary.md) · [실습 코드](../labs/shop.py) · [검증 범위](../labs/validation.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock/latest/userguide/structured-output.html) · [09강](./09-filter.md)
