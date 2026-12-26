# 04. 정답이 검색됐는데 왜 두 번째 줄에 있을까요?

**서점 챗봇으로 배우는 RAG · 23편**　[← 22편](../../rag/lessons/22-hyde.md) · [RAG 60편 목차](../../rag/README.md) · [24편 →](../../rag/lessons/24-cross.md) · [실습 결과 바로 보기](#rag-results)

[← 03강](03-chunking.md) · [과정 안내](../README.md) · [05강 →](05-evaluation.md)

‘행사 상품 반품 신청 기한’으로 검색했더니 일반 상품 7일이 먼저 나왔습니다. 행사 상품 3일도 바로 아래에 있습니다. 두 조항이 **질문과 몇 단어씩 겹치는지** 손으로 세어 보세요.

| 문서 | 내용 |
| --- | --- |
| P1 | 일반 상품 반품 신청 기한 7일 |
| P2 | 행사 상품 반품 기한 3일 |
| P3 | 일반 택배 배송 기간 2일 |

[용어 사전](../glossary.md) · [AI Engineering from Scratch 11단계 07강](https://github.com/rohitg00/ai-engineering-from-scratch/blob/26278652ecb355040722506d4dfa4a38f38d6392/phases/11-llm-engineering/07-advanced-rag/docs/en.md) · [출처와 이용 조건](../sources.md)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 후보 | 검토할 카드 | 첫 검색에서 남긴 문서입니다. |
| 상위 k개 | 먼저 꺼낼 장수 | 두 번째 단계에 넘기는 최대 문서 수입니다. |
| 재순위 | 카드 순서 다시 정하기 | 이미 남은 문서에 추가 기준을 적용해 순서를 정합니다. |

## 2. 구조

**그림 04-1. 물리 구조: 세 문서의 점수와 순서를 계산**

```mermaid
flowchart TB
    subgraph PC["로컬 PC · Python 프로세스"]
    S["shop.py"] -->|"호출"| M["policy.py"]
    M -->|"단어 대조"| D[("질문과 조항 세 개")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class S,M proc
    class D store
```

**그림 04-2. 논리 구조: 후보를 남기는 결정과 순서를 바꾸는 결정**

```mermaid
flowchart LR
    D["P1 · P2 · P3"] -->|"단어 겹침 계산"| C["P1과 P2가 동점"]
    C -->|"두 개 유지"| A["P1 · P2"]
    A -->|"행사 조건 우선"| B["P2 · P1"]
    C -->|"한 개만 유지"| X["P1만 남음"]
```

P1은 ‘상품·반품·신청·기한’, P2는 ‘행사·상품·반품·기한’이 일치해 모두 4점입니다. 동점일 때 문서 번호가 작은 P1을 먼저 둡니다. 두 번째 단계는 상품 종류가 질문에 들어 있는지를 봅니다.

## 3. 동작 흐름

**그림 04-3. 동작 흐름: 후보 두 개를 전달한 경우**

```mermaid
sequenceDiagram
    autonumber
    participant Q as 검색 요청
    participant R as 첫 검색
    participant S as 재순위
    Q->>R: 행사 상품 반품 신청 기한
    R->>S: P1과 P2 전달
    Note over S: 행사 조건이 일치하는 P2 우선
    S-->>Q: P2 다음 P1
```

`rank`는 공통 단어 수로 정렬한 뒤 후보 수를 제한합니다. 그 다음에만 조건을 비교합니다. 후보 두 개를 받아 하나를 고르는 일과 처음부터 하나만 받는 일의 차이를 관찰합니다.

## 4. 기능 한눈에

| 실습 코드 | 확인할 내용 |
| --- | --- |
| `rank(2)` | 상위 두 문서의 ID를 반환합니다. |
| `rank(2, True)` | 같은 후보 안에서 상품 종류를 확인합니다. |
| `rank(1, True)` | 후보를 하나로 줄였을 때의 결과입니다. |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　검색 후보 수와 재정렬 순서 → 정답 문서의 순위

1. **Skydive에 요청** “이 실습에서 ‘검색 후보 수와 재정렬 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 04-1. 두 후보를 받아 순서 바꾸기’입니다.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `before P1 P2`인지 확인하세요. “**정답 문서의 순위**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** P1과 P2가 동점인 이유는요?

실행기 계획 · 출력 대조 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[실습 준비](../README.md#실습-준비)를 마친 뒤 저장소 최상위 폴더에서 실행합니다. [명령을 처리하는 코드](../labs/shop.py) · [이번 강의의 함수](../labs/policy.py)

### LAB 04-1. 두 후보를 받아 순서 바꾸기

전후 문서 집합과 첫 번째 문서가 각각 어떻게 바뀔지 적어 보세요.

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py rank
```

<details class="lab-result" markdown="1">
<summary>예상 출력</summary>

<!-- lab: expect match=exact -->
```text
before P1 P2
after P2 P1
```

P1과 P2는 모두 남았고 P2가 맨 앞으로 옮겨졌습니다. 한 문서만 답변에 쓴다면 이 순서가 결과를 바꿉니다.

</details>

### LAB 04-2. 후보를 하나로 줄이기

두 번째 단계가 P2를 새로 찾아올 수 있을까요?

```bash
python3 -B ai-agents/ai-engineering/labs/shop.py narrow
```

<details class="lab-result" markdown="1">
<summary>예상 출력</summary>

<!-- lab: expect match=exact -->
```text
before P1
after P1
```

첫 검색이 넘긴 목록에는 P1만 남았습니다. 이 경우에는 재순위보다 후보 생성 방식을 먼저 점검합니다.

</details>

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 단어 겹침과 수동 규칙 | 동의어나 상품 조건의 부정을 일반화하지 않습니다. | 실제 데이터에서는 여러 표현을 가진 질문으로 비교합니다. |
| 세 문서만 사용 | 후보 확대 비용을 추정할 수 없습니다. | 후보 수를 바꿀 때 응답 시간과 검색 품질을 같이 기록합니다. |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 재순위 후에도 일반 상품이 맨 앞 | P2가 후보에서 제외됨 | `before`에 P2가 있는지 봅니다. |
| 표현을 바꾸면 순서가 달라짐 | 공백과 단어 일치에 민감 | 겹친 단어 목록과 동점 규칙을 대조합니다. |

## 확인 문제

<details>
<summary>P1과 P2가 동점인 이유는요?</summary>
<p>P1에는 신청이, P2에는 행사가 더 들어가 둘 다 네 단어가 일치합니다.</p>
</details>

<details>
<summary>정답이 없다면 어디부터 확인할까요?</summary>
<p>원문, 분할 결과, 첫 검색 후보를 차례대로 확인합니다.</p>
</details>

<details>
<summary>재순위가 정답을 보장하나요?</summary>
<p>아닙니다. 후보에 정답이 있는지와 선택 기준이 질문을 제대로 반영하는지 따로 확인합니다.</p>
</details>

[Qdrant Query API](../../../search/qdrant/lessons/05-query-api.md)로 확장해 볼 수 있습니다. 다음 강의에서는 이 두 목록을 숫자로 비교합니다.

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>후보가 한 건일 때와 두 건일 때의 재순위</summary>

일반 상품 P1과 행사 상품 P2가 처음에는 동점입니다. 검색기가 후보를 몇 건 넘기는지에 따라 상품 조건을 적용한 뒤의 순서가 어떻게 달라지는지 비교합니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 두 건을 넘김 | `before P1 P2`<br>`after P2 P1` | P2가 후보에 남아 있어 두 번째 검토에서 1위가 됩니다. |
| 한 건만 넘김 | `before P1`<br>`after P1` | P1만 남습니다. 순서를 다시 매겨도 목록에 없던 P2는 돌아오지 않습니다. |

실행 결과의 before부터 보세요. P2가 없으면 검색 범위를, 있는데도 1위가 아니면 재순위 기준을 확인합니다.

[실습 코드로 돌아가기](#5-lab)

</details>

---

[← 03강](03-chunking.md) · [과정 안내](../README.md) · [05강 →](05-evaluation.md)

**서점 챗봇으로 배우는 RAG · 23편**　[← 22편](../../rag/lessons/22-hyde.md) · [RAG 60편 목차](../../rag/README.md) · [24편 →](../../rag/lessons/24-cross.md)
