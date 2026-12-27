# 09. 영수증에서 읽은 2,400원을 그대로 환불해도 될까요?

[← 08강](08-recovery.md) · [과정 안내](../README.md) · [MCP 복구 프로젝트 →](../../../capstones/mcp-tool-boundary-recovery.md)

고객이 한 권에 12,000원인 책 두 권을 반품합니다. 영수증에서 추출한 합계는 2,400원입니다. 숫자 형식은 멀쩡하고 세 칸이 모두 채워져 있습니다. 이 값을 환불 신청서에 그대로 넣어도 될까요?

[01강의 수량 검증](01-structured-output.md)에 문서 추출 단계를 더합니다. **어느 칸에서 읽었는지**, **읽은 숫자끼리 계산이 맞는지**를 따로 살펴봅니다.

[용어 사전](../glossary.md) · [AWS Samples 원본](https://github.com/aws-samples/amazon-textract-code-samples/blob/3fb9e1cd3c0a8035aa623f0efe79a16a310f758a/python/11-tables-expense.py) · [MIT-0](https://github.com/aws-samples/amazon-textract-code-samples/blob/3fb9e1cd3c0a8035aa623f0efe79a16a310f758a/LICENSE) · [Textract의 표와 셀](https://docs.aws.amazon.com/textract/latest/dg/how-it-works-tables.html)

## 1. 쉬운 말로 먼저

| 용어 | 이 사례에서의 뜻 |
| --- | --- |
| 블록 | 표, 칸, 단어처럼 문서에서 따로 구분한 요소입니다. |
| 자식 관계 | 표에서 셀을, 셀에서 단어를 찾기 위해 따라가는 ID 목록입니다. |
| 검산 | 단가와 수량으로 합계를 다시 계산해 읽은 금액과 대조합니다. |

## 2. 구조

**그림 09-1. 물리 구조: 이미지 대신 작은 응답 예시를 넣는 과정**

```mermaid
flowchart TB
    subgraph PC["독자 PC"]
    A["receipt.py"] -->|"ID로 표의 셀 연결"| B[("가상 Blocks 목록")]
    end
```

**그림 09-2. 논리 구조: 저장 순서와 열 번호 구분하기**

```mermaid
flowchart TB
    T["TABLE · 자식 c2, c3, c1"] -->|"c2"| Q["CELL · 열 2"]
    T -->|"c3"| A["CELL · 열 3"]
    T -->|"c1"| P["CELL · 열 1"]
    Q -->|"w2"| W2["수량 2"]
    A -->|"w3"| W3["합계 2,400"]
    P -->|"w1"| W1["단가 12,000"]
```

원본은 Textract에 이미지 분석을 요청하고 표에서 큰 지출을 찾습니다. 여기서는 응답의 일부 구조를 직접 만들어 한 줄짜리 가상 명세서를 검산합니다. `Blocks` 순서는 일부러 섞었습니다. 단어의 위치는 부모 셀의 `ColumnIndex`로 정합니다.

## 3. 동작 흐름

**그림 09-3. 동작 흐름: 구조 검사와 금액 검산을 순서대로 실행**

```mermaid
sequenceDiagram
    autonumber
    participant T as 응답 표
    participant E as 추출 함수
    participant V as 검산 함수
    T->>E: 셀과 단어의 연결 ID
    E->>V: 단가 12000, 수량 2, 합계 2400
    V-->>E: 기대 합계 24000, 사람 확인 필요
```

먼저 ID로 블록을 찾아 세 열이 각각 한 번씩 나오는지 확인합니다. 그 뒤 숫자와 천 단위 구분 기호가 올바른지 확인합니다. 쉼표부터 무조건 지우면 `24,00`도 2400이라는 숫자로 바뀌어 원래의 오류를 놓칩니다.

## 4. 기능 한눈에

| 확인할 항목 | 읽는 방법 |
| --- | --- |
| `expected` | 이 예제에서는 단가 × 수량입니다. |
| `seen` | 세 번째 열에서 읽은 금액입니다. |
| `review=structure` | 빠진 칸, 알 수 없는 연결, 숫자 표기 오류 등으로 계산을 보류합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　영수증의 단가와 수량 → 직접 곱한 값과 읽어 낸 금액

1. **Skydive에 요청** “이 실습에서 ‘영수증의 단가와 수량’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 09-1. 0 하나가 빠진 경우’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `expected=24000 seen=2400 result=review`인지 확인하세요. “**직접 곱한 값과 읽어 낸 금액**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 세 번째로 나온 블록이 항상 합계인가요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/receipt.py)이 든 [저장소를 내려받아](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 Python 3.9 이상으로 실행합니다. 기본 실습에는 AWS 계정이 필요 없습니다. Windows에서는 `python3` 대신 `py -3`을 쓸 수 있습니다.

### LAB 09-1. 0 하나가 빠진 경우

단가와 수량을 고정하고 마지막 열에서 읽은 값만 전달합니다.

```bash
python3 -B ai-agents/ai-engineering/labs/receipt.py '2,400'
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
expected=24000 seen=2400 result=review
```

기대 합계는 24,000원이고 읽은 금액과의 차이는 21,600원입니다. 어떤 칸이 잘못됐는지 원문과 대조해야 합니다.

### LAB 09-2. 정확한 숫자와 잘못 찍힌 쉼표

이번에는 열의 값으로 `24,000`과 `24,00`을 차례로 줍니다.

```bash
python3 -B ai-agents/ai-engineering/labs/receipt.py '24,000'
python3 -B ai-agents/ai-engineering/labs/receipt.py '24,00'
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
expected=24000 seen=24000 result=match
review=structure
```

첫 번째는 검산을 통과합니다. 두 번째는 형식을 해석할 수 없어 계산 전에 멈춥니다. 두 경우 모두 외부로 환불을 요청하지 않습니다.

### 검산이 맞아도 틀릴 수 있는 경우

단가와 합계에서 0이 하나씩 함께 빠졌다고 가정해 보세요. 1,200 × 2 = 2,400이므로 이 검사만으로는 오류를 발견할 수 없습니다. 주문 장부와 대조하고 [07강의 승인 절차](07-approval.md)에서 사람이 확인할 원문과 숫자를 함께 보여 주세요.

## 6. 제약사항과 주의점

| 제약 | 확인할 점 |
| --- | --- |
| 세 열과 정수 금액으로 한정 | 머리글, 병합 셀, 여러 단어, 할인과 세금이 있는 양식은 별도 규칙이 필요합니다. |
| 가상 응답만 사용 | 실제 문자를 인식하거나 한국어 영수증의 인식률을 시험하지 않습니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 열이 뒤바뀜 | 블록 목록의 순서를 신뢰함 | 자식 ID와 `ColumnIndex`를 함께 봅니다. |
| 금액을 계산하지 않음 | 단어가 빠졌거나 표기가 다름 | [테스트](../labs/test_receipt.py)의 잘못된 쉼표와 누락 사례를 비교합니다. |

## 확인 문제

<details>
<summary>세 번째로 나온 블록이 항상 합계인가요?</summary>
<p>열 번호와 연결된 단어 ID를 따라가야 합니다.</p>
</details>

<details>
<summary>합계가 다르면 무조건 추출 오류인가요?</summary>
<p>할인이나 세금이 별도 항목일 수도 있습니다.</p>
</details>

<details>
<summary>match가 나오면 환불해도 되나요?</summary>
<p>산술 관계만 확인했습니다. 실제 주문과 반품 가능 여부, 승인도 확인해야 합니다.</p>
</details>

반품할 수 있는 날짜까지 확인하려면 [RAG 01](../../rag-evaluation/lessons/01-metadata.md)에서 구매 시점의 규정을 찾아보세요.

[실습 검증 기록](../labs/validation.md) · [← 08강](08-recovery.md) · [과정 안내](../README.md) · [MCP 복구 프로젝트 →](../../../capstones/mcp-tool-boundary-recovery.md)

검산한 영수증이 다른 고객의 것이라면 [RAG 59편](../../rag/lessons/59-receipt.md)에서 주문 번호와 반품 기한을 확인하세요.

If a verified receipt belongs to another customer, check order identity and eligibility in [RAG 59](../../rag/lessons/59-receipt.md).
