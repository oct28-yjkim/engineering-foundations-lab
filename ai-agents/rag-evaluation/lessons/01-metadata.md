# RAG 01. 행사 도서의 반품 기한이 왜 다시 7일로 나올까요?

**서점 챗봇으로 배우는 RAG · 10편**　[← 09편](../../rag/lessons/09-parent.md) · [RAG 60편 목차](../../rag/README.md) · [11편 →](../../rag/lessons/11-korean.md) · [실습 결과 바로 보기](#rag-results)

[← RAG 00](00-retrieval-and-answer.md) · [과정 안내](../README.md) · [검색 순위 →](../../ai-engineering/lessons/04-reranking.md)

행사 도서를 산 고객이 반품 기한을 물었습니다. 검색 결과 첫 줄에는 분명히 ‘행사 도서, 7일’이라고 적혀 있습니다. 이번 주문에는 3일 규정이 적용됩니다. **상품은 맞는데 무엇을 더 확인해야 할까요?**

[앞 강의](00-retrieval-and-answer.md)의 서점에 과거 규정 한 건을 추가합니다. 이 가상 서점은 주문할 때 적용한 규정 버전을 주문서에 남깁니다. 이번 주문에는 버전 2가 적혀 있습니다.

[용어 사전](../glossary.md) · [AWS Samples 원본](https://github.com/aws-samples/amazon-bedrock-samples/blob/f76e6fb8fa28e69249bf3c9e27bf6aab9fe42bdc/docs/rag/knowledge-bases/features-examples/03-advanced-concepts/dynamic-metadata-filtering/dynamic-metadata-filtering-KB.md) · [MIT-0](https://github.com/aws-samples/amazon-bedrock-samples/blob/f76e6fb8fa28e69249bf3c9e27bf6aab9fe42bdc/LICENSE) · [Bedrock 검색 필터 형식](https://docs.aws.amazon.com/bedrock/latest/APIReference/API_agent-runtime_RetrievalFilter.html)

## 1. 쉬운 말로 먼저

| 용어 | 이 사례에서의 뜻 |
| --- | --- |
| 메타데이터 | 문서에 붙여 놓은 상품 구분과 규정 버전입니다. |
| 검색 필터 | 두 조건에 맞는 문서만 후보로 남깁니다. |
| 판단 보류 | 적용할 근거를 한 건으로 확정할 수 없어 확인을 요청합니다. |

## 2. 구조

**그림 01-1. 물리 구조: 가상 주문 한 건과 문서 세 건**

```mermaid
flowchart TB
    subgraph PC["독자 PC"]
    A["policy_filter.py"] -->|"조건에 맞는 문서 ID 선택"| B[("메모리 속 규정 목록")]
    end
```

**그림 01-2. 논리 구조: 행사 상품만 고른 뒤 버전으로 좁히기**

```mermaid
flowchart LR
    A["구 행사 P2-v1 · 7일"] -->|"행사"| S["행사 두 건"]
    B["일반 P1-v2 · 7일"] -->|"일반"| X["제외"]
    C["현 행사 P2-v2 · 3일"] -->|"행사"| S
    S -->|"버전 2"| Y["P2-v2 · 3일"]
```

순위가 높은 과거 문서를 일부러 첫 번째에 놓습니다. 원본은 모델로 질문에서 조건을 추출합니다. 여기서는 주문 기록에서 가져온 값을 직접 넣어 모델이 조건을 잘못 읽는 경우와 필터 문제를 분리합니다.

## 3. 동작 흐름

**그림 01-3. 동작 흐름: 문서가 하나일 때만 기한을 안내하는 과정**

```mermaid
sequenceDiagram
    autonumber
    participant O as 주문 기록
    participant F as 검색 필터
    participant R as 답변 결정
    O->>F: 행사, 규정 버전 2
    F->>R: 일치한 문서 P2-v2 한 건
    R-->>O: 해당 주문의 반품 기한 3일
```

조건 하나에는 `equals`를 씁니다. 두 조건은 `andAll`로 묶습니다. 같은 상품이라도 버전 1 주문이라면 과거의 7일이 정답입니다. 최신 문서를 무조건 맨 위로 올리는 규칙으로는 이 차이를 표현하기 어렵습니다.

## 4. 기능 한눈에

| 확인할 항목 | 읽는 방법 |
| --- | --- |
| `kind` | 행사는 `sale`, 일반은 `general`입니다. |
| `version` | 숫자 2와 문자열 `"2"`를 구분합니다. |
| `hits`와 `decision` | 문서 ID 목록을 먼저 보고 기한을 답했는지 확인합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　상품 종류와 적용할 판본 → 구판을 골라낸 평가 사례

1. **Skydive에 요청** “이 실습에서 ‘상품 종류와 적용할 판본’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 01-1. 상품 종류만 지정하기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `pool=3 hits=P2-v1,P2-v2 decision=review`인지 확인하세요. “**구판을 골라낸 평가 사례**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 버전 1의 행사 주문은 며칠인가요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 파일](../labs/policy_filter.py)이 든 [저장소를 내려받아](../../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요) 최상위 폴더에서 Python 3.9 이상으로 실행합니다. 기본 실습에는 AWS 계정이 필요 없습니다. Windows에서는 `python3` 대신 `py -3`을 쓸 수 있습니다.

### LAB 01-1. 상품 종류만 지정하기

행사 도서를 찾았다면 첫 문서를 바로 인용해도 될까요?

```bash
python3 -B ai-agents/rag-evaluation/labs/policy_filter.py
```

<details class="lab-result" markdown="1">
<summary>예상 출력</summary>

<!-- lab: expect match=exact -->
```text
pool=3 hits=P2-v1,P2-v2 decision=review
```

두 문서의 반품 기한이 다릅니다. 첫 번째를 고르면 7일이 되므로 이 예제는 결정을 보류합니다.

</details>

### LAB 01-2. 버전이 있거나 존재하지 않을 때

버전 2를 찾은 뒤 목록에 없는 버전 3으로 한 번 더 실행합니다.

```bash
python3 -B ai-agents/rag-evaluation/labs/policy_filter.py --version 2
python3 -B ai-agents/rag-evaluation/labs/policy_filter.py --version 3
```

<details class="lab-result" markdown="1">
<summary>예상 출력</summary>

<!-- lab: expect match=exact -->
```text
pool=3 hits=P2-v2 decision=3d
pool=3 hits=- decision=review
```

버전 2에서는 P2-v2 한 건과 3일이 남습니다. 버전 3의 `hits=-`는 근거가 없다는 표시입니다. 필터를 풀고 다른 기한을 대신 안내하지 않습니다.

</details>

### 검색 요청에서 확인할 부분

두 번째 실습의 필터입니다. Bedrock Knowledge Bases의 검색 요청에서는 이 값을 `vectorSearchConfiguration.filter`에 넣습니다.

```json
{"andAll": [
  {"equals": {"key": "kind", "value": "sale"}},
  {"equals": {"key": "version", "value": 2}}
]}
```

[재순위 실습](../../ai-engineering/lessons/04-reranking.md)처럼 후보를 점수순으로 정렬하기 전, 정답 문서가 후보에 남았는지 먼저 확인합니다.

## 6. 제약사항과 주의점

| 제약 | 확인할 점 |
| --- | --- |
| 미리 고른 문서 세 건 | 벡터 검색을 실행하거나 실제 모델의 정답률을 측정하지 않습니다. |
| 한 건일 때만 안내 | 실제 규정이 여러 조항에 걸치면 조항 묶음과 예외 조건을 함께 검증합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 문서가 있는데 결과가 없음 | 자료형 또는 속성 누락 | 버전이 숫자로 들어갔는지 확인합니다. |
| 기한은 맞는데 근거가 틀림 | 같은 기한의 다른 규정 인용 | 기한 외에 상품 구분과 ID도 채점합니다. |

## 확인 문제

<details>
<summary>버전 1의 행사 주문은 며칠인가요?</summary>
<p>P2-v1의 7일입니다.</p>
</details>

<details>
<summary>버전 2만 걸면 충분할까요?</summary>
<p>일반과 행사 문서가 모두 남습니다.</p>
</details>

<details>
<summary>후보가 없을 때 첫 문서를 대신 쓰면 어떤 문제가 생길까요?</summary>
<p>다른 주문에 적용할 규정을 근거로 답할 수 있습니다.</p>
</details>

[AWS 20강](../../../managed-cloud/aws/lessons/20-bedrock-sagemaker.md)과 연결할 때는 검색 결과 ID와 최종 인용 ID를 따로 기록하세요.

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>주문서의 규정 버전에 따른 검색 결과</summary>

문서 세 건에서 행사 상품 조항을 고른 뒤 주문서에 적힌 버전까지 적용했습니다. hits는 남은 문서, decision은 기한을 안내할지에 대한 판단입니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 상품 종류만 확인 | `pool=3 hits=P2-v1,P2-v2 decision=review` | 과거 7일과 현행 3일이 모두 남아 결정을 보류합니다. |
| 버전 2 지정 | `pool=3 hits=P2-v2 decision=3d` | 이 주문에 맞는 P2-v2 한 건이 남습니다. 3d는 3일입니다. |
| 버전 3 지정 | `pool=3 hits=- decision=review` | 일치한 문서가 없습니다. 앞에서 본 3일로 대신 답하지 않습니다. |

버전을 1로 바꿔 실행하면 과거 규정 P2-v1과 7일을 확인할 수 있습니다.

[실습 코드로 돌아가기](#5-lab)

</details>

[실습 검증 기록](../labs/validation.md) · [← RAG 00](00-retrieval-and-answer.md) · [과정 안내](../README.md) · [검색 순위 →](../../ai-engineering/lessons/04-reranking.md)

**서점 챗봇으로 배우는 RAG · 10편**　[← 09편](../../rag/lessons/09-parent.md) · [RAG 60편 목차](../../rag/README.md) · [11편 →](../../rag/lessons/11-korean.md)
