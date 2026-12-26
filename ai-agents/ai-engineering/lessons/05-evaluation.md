# 05. 반품 기한은 맞는데 왜 인용한 문장이 틀렸을까요?

[← 04강](04-reranking.md) · [과정 안내](../README.md) · [06강 →](06-agent-loop.md)

봇 두 개가 행사 도서 반품 기한을 모두 3일이라고 답했습니다. 한쪽은 **배송에 2일이 걸린다는 문장**을 인용했습니다. 정답률만 집계하면 이 차이가 보일까요?

[RAG 평가 입문](../../rag-evaluation/lessons/00-retrieval-and-answer.md)의 세 문서를 사용합니다. P1은 일반 상품 7일, P2는 행사 상품 3일, P3은 배송 2일입니다. 이번에는 정답 문서의 위치도 기록합니다.

[용어 사전](../glossary.md) · [AI Engineering from Scratch 19단계 68강](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/19-capstone-projects/68-rag-eval-precision-recall/docs/en.md) · [출처와 이용 조건](../sources.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 검색 성공 | 정답 카드가 있음 | 반환 목록에 P2가 있으면 1입니다. |
| 역순위 | 첫 정답까지의 거리 | 정답이 r번째면 1/r, 없으면 0입니다. |
| 인용 검증 | 답과 근거 대조 | 인용한 P2가 실제로 검색됐고, 답한 기한도 그 문장과 일치하는지 봅니다. |
| 정답 여부 | 정답표 대조 | 답이 행사 상품의 정답인 3일이면 1입니다. |

## 2. 구조

**그림 05-1. 물리 구조: 검색 목록과 고정 답변을 대조**

```mermaid
flowchart TB
    subgraph PC["로컬 PC · Python 프로세스"]
    S["shop.py"] -->|"호출"| M["policy.py"]
    M -->|"채점"| D[("정답과 인용 기록")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class S,M proc
    class D store
```

**그림 05-2. 논리 구조: 검색과 답변을 따로 채점**

```mermaid
flowchart LR
    D["검색 목록"] -->|"P2 위치"| R["검색 성공과 역순위"]
    D -->|"인용한 문서 포함 여부"| S["인용 검증"]
    A["답변과 인용"] -->|"기한과 문서 대조"| S
    A -->|"정답 3일과 비교"| C["정답 여부"]
```

P1·P2와 P2·P1은 모두 정답 문서를 포함합니다. 첫 번째 목록은 두 번째까지 읽어야 하므로 역순위가 0.5입니다. 두 번째 목록은 곧장 찾아 1입니다.

## 3. 동작 흐름

**그림 05-3. 동작 흐름: 숫자가 우연히 맞은 사례**

```mermaid
sequenceDiagram
    autonumber
    participant R as 검색
    participant A as 기록된 답변
    participant G as 평가기
    R->>G: P1과 P3을 반환
    A->>G: 3일이라고 답하고 P3을 인용
    G->>G: P2가 있는지 확인
    Note over G: 숫자는 맞지만 근거 없음
```

채점에는 순서가 있는 문서 목록, 답의 일수, 인용한 문서 ID 세 가지가 필요합니다. 앞 두 값만 저장하면 실제로 어떤 조항을 인용했는지 재구성하기 어렵습니다.

## 4. 기능 한눈에

| 실습 코드 | 확인할 내용 |
| --- | --- |
| `grade(ids, days, citation)` | 네 판정을 같은 입력에서 계산합니다. |
| `hit` · `RR` | 검색 성공과 역순위입니다. `RR`은 질문 한 개의 값입니다. |
| `support` · `correct` | 인용이 맞는지와 답의 숫자가 맞는지 비교합니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　답변에 붙인 문서 번호 → 기한이 맞는지와 인용문이 기한을 뒷받침하는지

1. **Skydive에 요청** “이 실습에서 ‘답변에 붙인 문서 번호’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 05-1. 정답이 두 번째에서 첫 번째로 바뀔 때’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 3줄입니다. 첫 줄이 `P1 days=7 cite=P1 hit=0 RR=0.00 support=0 correct=0`인지 확인하세요. “**기한이 맞는지와 인용문이 기한을 뒷받침하는지**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 정답이 네 번째면 RR은요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비](../README.md#실습-준비)를 마친 뒤 저장소 최상위 폴더에서 실행합니다. [명령을 처리하는 코드](../labs/shop.py) · [이번 강의의 함수](../labs/policy.py)

### LAB 05-1. 정답이 두 번째에서 첫 번째로 바뀔 때

세 목록 중 마지막 두 줄은 답변과 인용을 고정하고 검색 순서만 바꿉니다.

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py ranking
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
P1 days=7 cite=P1 hit=0 RR=0.00 support=0 correct=0
P1,P2 days=3 cite=P2 hit=1 RR=0.50 support=1 correct=1
P2,P1 days=3 cite=P2 hit=1 RR=1.00 support=1 correct=1
```

마지막 두 줄의 `hit`는 모두 1이지만 `RR`은 0.50에서 1.00으로 바뀝니다. 이 예제에서는 답을 3일로 고정했으므로 순서만으로 답변 자체가 개선됐다는 뜻은 아닙니다.

### LAB 05-2. 같은 기한과 다른 인용 대조하기

두 답변 모두 3일입니다. `correct`만 남기면 무엇을 놓칠까요?

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py citations
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
P1,P3 days=3 cite=P3 hit=0 RR=0.00 support=0 correct=1
P2,P3 days=3 cite=P2 hit=1 RR=1.00 support=1 correct=1
```

첫 줄은 정답 문서가 없고 배송 P3을 인용합니다. 숫자는 맞아도 근거가 없습니다. 두 번째 줄은 P2를 검색하고 실제로 인용해 네 항목을 모두 통과합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 한 질문에 정답 문서 한 개 | 근거를 여러 개 결합하는 질문은 다릅니다. | 필수 근거 목록을 정하고 몇 개가 빠졌는지 셉니다. |
| 고정 답변을 채점 | 확률적인 모델 출력과 문장 의미를 평가하지 않습니다. | 같은 질문 목록으로 생성한 실제 답과 인용도 보관합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| hit가 같은데 사용자가 자료를 못 찾음 | 첫 정답이 아래쪽으로 밀림 | 후보와 순위를 함께 보관하고 RR을 봅니다. |
| correct는 1인데 support는 0 | 엉뚱한 문장 인용 | 인용 ID, 검색 목록, 규정의 숫자를 대조합니다. |

## 확인 문제

<details>
<summary>정답이 네 번째면 RR은요?</summary>
<p>1을 4로 나눠 0.25입니다.</p>
</details>

<details>
<summary>여러 질문의 RR이 1, 0.5, 0이면요?</summary>
<p>평균 역순위 MRR은 세 값의 평균인 0.5입니다.</p>
</details>

<details>
<summary>문서가 있었지만 다른 문서를 인용하면요?</summary>
<p>검색 성공은 1일 수 있지만 인용 검증에는 실패합니다.</p>
</details>

문서의 규정은 찾았습니다. ‘지금 서울에 몇 권이 남았나요?’라는 질문에는 지금 동작하는 도구가 필요합니다.

---

[← 04강](04-reranking.md) · [과정 안내](../README.md) · [06강 →](06-agent-loop.md)
