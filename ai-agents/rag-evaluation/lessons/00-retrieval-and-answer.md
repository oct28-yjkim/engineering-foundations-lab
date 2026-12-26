# RAG 00. 반품 규정을 찾았는데 챗봇은 왜 기한을 틀릴까요?

**서점 챗봇으로 배우는 RAG · 04편**　[← 03편](../../rag/lessons/03-python.md) · [RAG 60편 목차](../../rag/README.md) · [05편 →](../../rag/lessons/05-choices.md) · [실습 결과 바로 보기](#rag-results)

[← RAG 평가](../README.md) · [과정 안내](../README.md) · [01강 →](01-metadata.md)

행사 상품을 산 고객이 “며칠 안에 반품해야 하나요?”라고 묻습니다. 가상의 서점 규정에는 일반 상품 7일, 행사 상품 3일이라고 쓰여 있습니다. 챗봇이 **3일**이라고 맞히고 배송 안내문을 근거로 내밀었다면 통과시켜도 될까요?

| 문서 | 문장 |
| --- | --- |
| P1 | 일반 상품은 받은 날부터 7일 이내에 반품할 수 있습니다. |
| P2 | 행사 상품은 받은 날부터 3일 이내에 반품할 수 있습니다. |
| P3 | 배송에는 보통 2일이 걸립니다. |

정답 문서가 검색됐는지, 인용한 문장이 답을 뒷받침하는지, 답의 숫자가 맞는지 따로 표시해 봅니다.

[용어 사전](../glossary.md) · [Builder Center의 RAG 실패 분석](https://builder.aws.com/content/3M0bNsOhQGGgBU7V0AJZ5Zfslhp/your-rag-found-the-right-document-the-answer-can-still-be-wrong) · [Bedrock 평가 지표](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-evaluation-metrics.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 검색 증강 생성(RAG) | 자료를 펼쳐 놓고 대답하기 | 질문과 관련된 문서를 찾아 그 내용을 모델에 함께 보내 답을 만드는 방식입니다. |
| 근거 포함 | 필요한 조항 찾기 | 이 문제에서는 검색 결과에 P2가 들어 있는지 봅니다. |
| 인용의 적합성 | 근거에 밑줄 긋기 | 가져온 문장 중 실제 인용이 상품 종류와 기한을 함께 뒷받침하는지 봅니다. |
| 정답 여부 | 답안지와 비교 | 이 질문의 독립 정답인 3일과 대조합니다. |

## 2. 구조

**그림 00-1. 물리 구조: 모델 없이 실행하는 검산 프로그램**

```mermaid
flowchart TB
    subgraph PC["독자 PC · Python 프로세스 한 개"]
    APP["evaluate.py"] -->|"표시된 항목 대조"| DATA[("문장 세 개와 답변 기록 네 개")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class APP proc
    class DATA store
```

**그림 00-2. 논리 구조: 채점 기준을 세 곳으로 분리**

```mermaid
flowchart LR
    Q["행사 상품 반품 기한"] -->|"검색"| D["검색한 문장"]
    D -->|"P2 유무"| E["근거 포함"]
    D -->|"답변에 사용"| A["답변과 인용"]
    A -->|"문장 대조"| F["인용의 적합성"]
    A -->|"3일과 비교"| C["정답 여부"]
```

`missing`은 P1·P3을 검색하고 P1을 들어 7일이라고 말합니다. `ignored`는 P1·P2를 받았는데도 P1을 골라 7일이라고 말합니다. 둘 다 틀렸지만 두 번째는 이미 필요한 문장을 갖고 있습니다.

## 3. 동작 흐름

**그림 00-3. 동작 흐름: 우연히 정답을 맞힌 사례**

```mermaid
sequenceDiagram
    autonumber
    participant Q as 고객
    participant R as 검색
    participant A as 답변
    participant J as 검산
    Q->>R: 행사 상품의 반품 기한
    R-->>A: 일반 규정 P1과 배송 P3
    A->>J: 3일이라고 답하고 P3 인용
    Note over J: 숫자는 맞아도 P3은 배송 이야기
```

`lucky`가 위 사건입니다. `grounded`는 P1·P2를 받아 P2를 인용하고 3일이라고 답합니다. 숫자만 채점하면 둘의 차이가 사라집니다.

## 4. 기능 한눈에

| 코드 또는 설정 | 확인할 내용 |
| --- | --- |
| `score` | 검색 목록, 답한 일수, 인용 문서 번호를 입력받아 세 항목을 채점합니다. |
| `--fix retrieval` | 답변을 고정하고 모든 검색 결과를 P1·P2로 바꿉니다. |
| `--fix answer` · `--fix both` | 답변과 인용만 바꾸거나 검색 결과까지 함께 교정합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　검색한 근거와 답변의 조합 → 검색과 생성 중 감점된 단계

1. **Skydive에 요청** “이 실습에서 ‘검색한 근거와 답변의 조합’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 00-1. 네 결과를 손으로 채점하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 4줄입니다. 첫 줄이 `missing evidence=0 supported=0 correct=0`인지 확인하세요. “**검색과 생성 중 감점된 단계**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 검색 결과에 P2가 있으면 3일이라고 답할까요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/evaluate.py)을 포함한 [저장소를 내려받고](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 실행하세요. Windows에서는 `python3` 대신 `py -3`을 써도 됩니다.

### LAB 00-1. 네 결과를 손으로 채점하기

1은 통과, 0은 실패입니다. `lucky`에서 1이 몇 개일지 먼저 적어 보세요.

```bash
python3 ai-agents/rag-evaluation/labs/evaluate.py
```

<details class="lab-result" markdown="1">
<summary>예상 출력</summary>

<!-- lab: expect match=exact -->
```text
missing evidence=0 supported=0 correct=0
ignored evidence=1 supported=0 correct=0
lucky evidence=0 supported=0 correct=1
grounded evidence=1 supported=1 correct=1
```

`correct`만 보면 두 사례가 통과합니다. 세 항목이 모두 1인 것은 `grounded`뿐입니다. `ignored`에는 이미 P2가 있어 검색 개수부터 늘릴 이유가 약합니다.

</details>

### LAB 00-2. 어느 쪽을 고치면 결과가 달라질까요?

첫 실행은 문장만, 두 번째는 답변과 인용만 바꿉니다. 세 번째에는 두 가지를 함께 바꿉니다.

```bash
python3 ai-agents/rag-evaluation/labs/evaluate.py --fix retrieval
python3 ai-agents/rag-evaluation/labs/evaluate.py --fix answer
python3 ai-agents/rag-evaluation/labs/evaluate.py --fix both
```

<details class="lab-result" markdown="1">
<summary>예상 출력</summary>

<!-- lab: expect match=exact -->
```text
missing evidence=1 supported=0 correct=0
ignored evidence=1 supported=0 correct=0
lucky evidence=1 supported=0 correct=1
grounded evidence=1 supported=1 correct=1
missing evidence=0 supported=0 correct=1
ignored evidence=1 supported=1 correct=1
lucky evidence=0 supported=0 correct=1
grounded evidence=1 supported=1 correct=1
missing evidence=1 supported=1 correct=1
ignored evidence=1 supported=1 correct=1
lucky evidence=1 supported=1 correct=1
grounded evidence=1 supported=1 correct=1
```

검색만 고쳐도 이미 기록된 답은 달라지지 않습니다. 답만 고치면 전부 3일이 되지만 검색되지 않은 P2를 인용한 `missing`과 `lucky`는 `supported=0`입니다. 마지막에는 네 사례가 모두 통과합니다. 입력을 직접 바꾼 결과이며 새 모델의 성능 향상을 뜻하지 않습니다.

</details>

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 한 가지 질문과 표시된 문장 | 문장 의미를 코드가 자동 해석하지 않습니다. | 질문을 늘릴 때 상품 종류, 기한과 인용할 문장을 사람이 먼저 검토하세요. |
| 고정된 답변 | 검색 변경이 실제 생성에 미치는 영향은 알 수 없습니다. | 같은 질문으로 다시 생성하고 입력과 출력을 함께 보관하세요. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 근거는 찾았지만 답이 7일 | 일반 규정을 우선 적용 | `ignored`의 P1과 P2가 가리키는 상품 종류를 비교합니다. |
| 답은 맞는데 근거가 없음 | 무관한 문장이나 검색되지 않은 문장 인용 | 인용 ID가 목록 안에 있는지, 그 문장이 답을 뒷받침하는지 차례로 확인합니다. |

### Qdrant와 Bedrock으로 확장하기

[Qdrant](../../../search/qdrant/learning-path.md)에서 상위 검색 결과의 문서 ID를 남기고 [AWS 20의 Bedrock](../../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md)으로 답을 만들 때 실제 전달한 문장과 인용을 함께 보관합니다. [Bedrock의 문맥 포괄성·충실성·정답성](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base-evaluation-metrics.html)을 검토할 때 세 질문을 출발점으로 쓰세요. 여기서는 정답 문서 한 개와 인용 한 개만 대조합니다. 서비스의 평가 점수와 일대일로 환산할 수 없습니다.

## 확인 문제

<details>
<summary>검색 결과에 P2가 있으면 3일이라고 답할까요?</summary>
<p>ignored는 P2를 받고도 7일이라고 답합니다.</p>
</details>

<details>
<summary>검색하지 않은 P2를 인용하면요?</summary>
<p>숫자가 맞아도 이번 입력으로 뒷받침할 수 없으므로 인용 검사는 실패합니다.</p>
</details>

<details>
<summary>정답 문서가 애초에 자료에 없다면요?</summary>
<p>검색 설정을 바꾸기 전에 문서 수집 범위와 갱신 상태를 확인하고 답변 보류 기준을 정합니다.</p>
</details>

[MCP 재고 조회](../../mcp/lessons/00-overview-first-call.md)로 넘어가면, 문서에서 찾을 규정과 지금 조회해야 하는 재고를 구별해 볼 수 있습니다.

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>검색과 인용을 따로 고친 네 가지 결과</summary>

고정된 답변 네 개에서 검색 기록과 답변을 따로 고쳤습니다. 출력 한 줄의 세 항목은 순서대로 근거 검색, 인용 일치, 정답 여부입니다. 아래는 각 실행에서 네 사례 중 몇 개가 통과했는지 센 결과입니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 수정 전 | `근거 2/4 · 인용 1/4 · 정답 2/4` | ‘3일’이라고 맞힌 두 답 중 한 답은 배송 안내를 인용했습니다. |
| 검색만 수정 | `근거 4/4 · 인용 1/4 · 정답 2/4` | 네 건 모두 행사 규정을 찾았지만 이미 적힌 답과 인용은 그대로입니다. |
| 답과 인용만 수정 | `근거 2/4 · 인용 2/4 · 정답 4/4` | 숫자는 모두 맞았습니다. 두 건은 인용한 문서가 검색 목록에 없습니다. |
| 둘 다 수정 | `근거 4/4 · 인용 4/4 · 정답 4/4` | 네 건 모두 검색한 문서에 맞는 기한과 출처를 제시합니다. |

원본 출력에서 lucky 행을 따라가 보세요. 숫자가 맞더라도 인용한 P2가 검색되지 않으면 근거 검사를 통과할 수 없습니다.

[실습 코드로 돌아가기](#5-lab)

</details>

[← RAG 평가](../README.md) · [과정 안내](../README.md) · [01강 →](01-metadata.md)

**서점 챗봇으로 배우는 RAG · 04편**　[← 03편](../../rag/lessons/03-python.md) · [RAG 60편 목차](../../rag/README.md) · [05편 →](../../rag/lessons/05-choices.md)
