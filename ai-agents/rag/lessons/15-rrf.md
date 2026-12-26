# RAG 15. 상품 코드는 정확히, 고객 말투는 유연하게 찾을 수 있을까요?

[← 14편](14-model.md) · [RAG 60편 목차](../README.md) · [16편 →](16-dataset.md)

‘BK-031 돌려보낼 수 있나요?’에서 상품 코드는 키워드 검색이, ‘돌려보낼’은 의미 검색이 잘 찾았습니다. 한쪽의 12점과 다른 쪽의 0.86점을 더하지 않고 두 목록을 합쳐 보겠습니다.

**3부 · 한국어 검색과 임베딩　|　하이브리드 검색 · RRF** · [실습 결과 바로 보기](#rag-results)

## 1. 순위에 표를 주는 방법 { #1-쉬운-말로-먼저 }

RRF는 Reciprocal Rank Fusion의 약자입니다. 각 목록에서 1위부터 순위를 매기고 문서별로 1 / (상수 + 순위)를 더합니다. 목록에 없으면 그 목록에서 0점을 받습니다. 서로 다른 검색기의 점수 단위를 몰라도 계산할 수 있습니다.

## 2. 구조

**그림 15-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["질문 API"] --- Y["키워드와 벡터 인덱스"]
    Y --- Z["순위 통합기"]
    end
```

**그림 15-2. 논리 구조: 문서별 역순위 합**

```mermaid
flowchart LR
    A["같은 질문"] --> B["키워드 순위"]
    A --> C["벡터 순위"]
    B --> D["문서별 역순위 합"]
    C --> D
```

## 3. 동작 흐름

작은 예로 상수를 10으로 놓습니다. P2가 양쪽에서 2위라면 1/12를 두 번 받습니다. 한쪽에서만 1위인 P1은 1/11을 받습니다. 두 검색 결과를 몇 개까지 가져왔는지가 중요한 이유입니다.

**그림 15-3. 동작 흐름: 점수순으로 다시 정렬**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 하이브리드 검색
    participant C as 결과
    A->>B: 각 경로의 순위 수집
    B->>B: 순위 역수를 문서별로 더함
    B->>C: 점수순으로 다시 정렬
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　정확 일치와 의미 검색의 결합 → 상위 결과에 남은 상품 코드

1. **Skydive에 요청** “이 실습에서 ‘정확 일치와 의미 검색의 결합’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `1 ['P1', 'P3']`인지 확인하세요. “**상위 결과에 남은 상품 코드**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 상수를 크게 하면 무엇이 바뀔까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

각 목록의 첫 항목만 합칠 때와 두 개씩 합칠 때를 비교하세요.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
from collections import defaultdict

lists = [["P1", "P2"], ["P3", "P2"]]
for depth in (1, 2):
    score = defaultdict(float)
    for ranking in lists:
        for rank, key in enumerate(ranking[:depth], 1):
            score[key] += 1 / (10 + rank)
    print(depth, sorted(score, key=lambda k: (-score[k], k)))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
1 ['P1', 'P3']
2 ['P2', 'P1', 'P3']
```

한 개씩만 가져오면 P2는 계산에 참여하지 못합니다. 두 개씩 가져오면 P2가 선두입니다. 첫 줄의 동점은 ID순으로 정리했습니다.

</details>

## 5. 제약과 점검 방법

버전이 다른 문서에 같은 집계 ID를 쓰면 서로 다른 근거가 한 문서처럼 가산됩니다. 합치기 전에 ID의 단위와 허용 범위를 맞추세요. 상품 코드가 필수 조건이라면 필터로 먼저 적용해야 합니다.

## 확인 문제

<details>
<summary>상수를 크게 하면 무엇이 바뀔까요?</summary>
<p>1위와 2위의 점수 차이가 상대적으로 작아집니다. 여러 목록에 등장하는 효과가 더 두드러집니다.</p>
</details>

## 더 읽기

[RRF 계산 방식](https://www.elastic.co/docs/reference/elasticsearch/rest-apis/reciprocal-rank-fusion) · [OpenSearch 하이브리드 검색](../../../search/opensearch/lessons/06-vector-hybrid.md)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>두 검색 순위를 합친 뒤의 1위</summary>

키워드 검색은 P1, 벡터 검색은 P3를 1위로 뽑았습니다. P2는 양쪽 모두 2위입니다. 첫 숫자는 검색기마다 가져온 후보 수입니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 한 건씩 가져옴 | `1 ['P1', 'P3']` | P2는 합산 대상에서 빠집니다. 같은 점수의 P1과 P3는 ID순으로 나옵니다. |
| 두 건씩 가져옴 | `2 ['P2', 'P1', 'P3']` | P2가 받은 점수는 1/12 + 1/12입니다. 한쪽에서만 1위인 문서의 점수 1/11보다 큽니다. |

P2가 한쪽 목록에만 남도록 바꿔 보세요. 둘 다 2위일 때의 이점이 사라집니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 14편](14-model.md) · [RAG 60편 목차](../README.md) · [16편 →](16-dataset.md)
