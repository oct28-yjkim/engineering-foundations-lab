# Bedrock 11. 답은 3일인데 출처는 배송 안내라면요?

[10강](./10-retrieve.md) ← [서점 상담 실습](../README.md#practice) → [20강](./20-apply.md)

반품 기한을 3일이라고 안내했습니다. 고객이 출처를 누르면 ‘배송에는 2일이 걸립니다’가 열립니다. 직원이 정답표의 숫자만 대조한다면 이 사례는 통과합니다.

**로컬 실습** · [결과 바로 보기](#result) · [기본 문제](../labs/basics.md#local-11) · [실습 환경](../environment.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 이번 주문에서 확인할 것 |
| --- | --- | --- |
| RetrieveAndGenerate | 검색과 답변을 함께 요청 | 응답 본문과 인용을 함께 받는다. |
| 인용 구간 | 근거를 단 문장 | 답변에서 설명하는 부분 |
| 참조 조각 | 실제로 펼쳐볼 조항 | 문서 ID와 원문을 대조한다. |

## 2. 구조

**그림 11-1. 물리 구조: 하나의 호출로 받는 두 결과**

```mermaid
flowchart TB
    A["상담 서버"] --> S["Bedrock 지식 기반과 모델"]
    S --> T["답변 본문"]
    S --> C["인용과 원문 조각"]
```

**그림 11-2. 논리 구조: 3일 안내의 근거 확인**

```mermaid
flowchart LR
    A["3일 안내"] --> B["인용된 답변 구간"]
    B --> C["P2-v2 원문 확인"]
    C --> D["안내 또는 검토"]
```

검색 후보에 정답 문서가 있었다는 것과 3일이라는 주장이 그 문서에 근거했다는 것은 별개입니다. 이 실습은 숫자 하나에 대한 인용만 확인합니다.

## 3. 동작 흐름

**그림 11-3. 동작 흐름: 응답에서 원문까지**

```mermaid
sequenceDiagram
    autonumber
    participant A as 검산기
    participant R as 생성 응답
    A->>R: output.text 읽기
    R-->>A: 3일입니다
    A->>R: 3일이 들어간 인용 찾기
    R-->>A: policy_id와 참조 문장
    A->>A: 적용 규정과 원문 모두 비교
```

`check_citations`는 우선 예제에서 허용한 짧은 답변인지 확인합니다. 이어서 3일을 설명하는 인용 구간 안에서 P2-v2의 본문을 찾습니다. ID만 일치하고 문장이 다를 때도 검토합니다.

## 4. 기능 한눈에

| 확인할 대상 | 필드 또는 함수 | 해석 |
| --- | --- | --- |
| 답변 | `output.text` | 사용자에게 보여줄 문장 |
| 주장 | `generatedResponsePart.textResponsePart` | 출처가 붙은 텍스트 |
| 참조 | `retrievedReferences` | metadata와 content의 출처 검사 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 답변에 붙인 출처 → 검토로 넘기는 인용

1. **Skydive에 요청** “이 실습에서 ‘같은 답변에 붙인 출처’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 저장소 루트에서 첫 Python 예제를 실행하세요. 요청 예제는 필드를 읽고 실제 응답과 구분하세요. AWS에 전송할 필요는 없습니다. 첫 실습은 ‘LAB 11-1. 기한은 고정하고 출처만 교체하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `answer=3d source=P3 result=review`인지 확인하세요. “**검토로 넘기는 인용**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 정답 숫자만으로 충분한가요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 11-1. 기한은 고정하고 출처만 교체하기

두 응답 모두 기한을 3일이라고 표시합니다. 첫 번째에는 배송 안내, 두 번째에는 행사 조항을 넣습니다.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 11
```

<a id="result"></a>

#### 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>로컬 Python 출력과 해설</summary>

<!-- lab: expect match=exact -->
```text
answer=3d source=P3 result=review
answer=3d source=P2-v2 result=answer
```

기한은 두 번 모두 맞았습니다. 첫 번째는 서점의 검토 대상으로 분류했습니다. 인용이 아예 없거나 번호만 맞고 문장이 다른 경우도 테스트에서 확인합니다.

</details>

### LAB 11-2. RetrieveAndGenerate 요청 읽기

`input.text`와 `retrieveAndGenerateConfiguration`을 찾으세요. 10강과 비교하면 지식 기반 설정이 들어가는 위치가 다릅니다.

```bash
python3 -B managed-cloud/bedrock/labs/shop.py 11 --request
```

실제 호출에는 연습용 지식 기반 ID와 지원되는 모델 ARN이 필요합니다. [API 응답 구조](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agent-runtime_RetrieveAndGenerate.html)의 `citations`를 읽습니다. 예제의 `policy_id`는 직접 붙인 속성입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 완전 일치 | 띄어쓰기나 접속어 차이도 거부 | 작은 회귀 테스트에만 사용 |
| 주장 한 개 | 여러 주장에 대한 포괄성 미검사 | 주장마다 인용 범위와 원문을 연결 |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인 방법 |
| --- | --- | --- |
| 맞는 답도 review | 답변 표현이 다름 | 고정한 허용 표현과 원문 차이 확인 |
| 출처 번호만 있고 근거가 없음 | 인용이 다른 문장을 설명함 | 각 인용 안의 참조를 따로 검사 |

## 확인 문제

<details>
<summary>정답 숫자만으로 충분한가요?</summary>
<p>어떤 규정을 적용했는지도 확인합니다.</p>
</details>

<details>
<summary>P2-v2가 있지만 본문이 배송 안내라면요?</summary>
<p>ID와 본문이 동시에 맞지 않아 검토합니다.</p>
</details>

<details>
<summary>판단할 근거가 없다면요?</summary>
<p>인용을 지어내지 않고 안내를 보류합니다.</p>
</details>

[RAG 30편](../../../ai-agents/rag/lessons/30-citations.md)에서 원래 문서의 위치까지 확인한 다음, 모델에 보낼 수 있는 내용의 범위를 정합니다.

[용어 사전](../glossary.md) · [실습 코드](../labs/shop.py) · [검증 범위](../labs/validation.md) · [AWS 공식 문서](https://docs.aws.amazon.com/bedrock/latest/userguide/kb-test-retrieve-generate.html) · [20강](./20-apply.md)
