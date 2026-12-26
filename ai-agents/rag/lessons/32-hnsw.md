# RAG 32. 전체를 보지 않고도 가까운 문서를 찾는 HNSW의 원리

[← 31편](31-exact.md) · [RAG 60편 목차](../README.md) · [33편 →](33-compression.md)

검색 지점 바로 옆에 정답이 있는데 가까워지는 길만 골라 가다 보니 찾지 못했습니다. 한 번 멀어지는 이웃도 잠시 남겨 두면 어떤 일이 달라질까요?

**7부 · 벡터 검색의 내부 구조　|　HNSW 그래프 탐색** · [실습 결과 바로 보기](#rag-results)

## 1. 위층에서는 멀리, 아래층에서는 촘촘하게 { #1-쉬운-말로-먼저 }

HNSW는 벡터를 여러 층의 이웃 그래프로 연결합니다. 드문드문한 위층에서 가까운 진입점을 찾고 아래층으로 내려갑니다. 가장 아래에서는 다음에 살펴볼 후보들과 지금까지 찾은 가까운 결과를 관리합니다. 연결 수를 조절하는 M, 삽입 시 탐색 폭인 efConstruction, 검색 시 탐색 폭인 efSearch는 서로 다른 비용에 작용합니다.

## 2. 구조

물리 구조: 해당 없음. 이 예제는 한 프로세스 안에서 고정된 자료를 비교합니다.

**그림 32-1. 논리 구조: 목표 T 방문 여부**

```mermaid
flowchart LR
    A["진입점 S"] --> B["당장 가까운 A만 유지"]
    A --> C["조금 먼 B도 유지"]
    B --> D["목표 T 방문 여부"]
    C --> D
```

## 3. 동작 흐름

한 층만 떼어 S의 이웃을 A와 B로 둡니다. A는 질문에서 거리 2인 막다른 길입니다. 거리 3인 B 뒤에는 거리 0인 T가 있습니다. 후보를 너무 일찍 버리는 효과를 보기 위해 여기서는 층마다 상위 몇 개만 남기는 단순 탐색을 씁니다.

**그림 32-2. 동작 흐름: 방문한 점 중 가까운 이웃 반환**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as HNSW 그래프 탐색
    participant C as 결과
    A->>B: 위층에서 진입점 선택
    B->>B: 아래층의 후보 탐색
    B->>C: 방문한 점 중 가까운 이웃 반환
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　그래프를 탐색하는 범위 → 방문한 노드와 찾은 이웃

1. **Skydive에 요청** “이 실습에서 ‘그래프를 탐색하는 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `['S', 'A'] A`인지 확인하세요. “**방문한 노드와 찾은 이웃**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 검색 폭을 키워도 연결되지 않은 영역에 갈 수 있을까요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

남길 이웃 수를 1에서 2로 늘립니다. 실제 HNSW 라이브러리의 내부 구현을 재현하는 코드는 아닙니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
edges = {"S": ["A", "B"], "A": [], "B": ["T"], "T": []}
distance = {"S": 8, "A": 2, "B": 3, "T": 0}
for width in (1, 2):
    todo, visited = ["S"], []
    while todo:
        visited.extend(todo)
        nxt = [v for u in todo for v in edges[u]]
        todo = sorted(nxt, key=distance.get)[:width]
    print(visited, min(visited, key=distance.get))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
['S', 'A'] A
['S', 'A', 'B', 'T'] T
```

두 번째 실행은 더 많은 점을 방문해 T까지 갑니다. 실제 엔진에서는 같은 그래프에서 검색 폭만 먼저 바꾸고, 다음에 M이나 구축 폭을 바꿔 새 그래프를 만들어 비교합니다.

</details>

## 5. 제약과 점검 방법

단순 예제의 width와 엔진의 efSearch는 일대일로 대응하지 않습니다. 결과 수 k, 거리 함수, 캐시 예열 상태를 고정하고 전수 검색 대비 재현율과 p95 지연을 쌍으로 기록하세요.

## 확인 문제

<details>
<summary>검색 폭을 키워도 연결되지 않은 영역에 갈 수 있을까요?</summary>
<p>현재 진입점에서 도달할 경로가 없다면 탐색 폭만으로 해결되지 않습니다. 그래프 구축과 필터가 후보를 어떻게 제한하는지 봅니다.</p>
</details>

## 더 읽기

[HNSW 원 논문](https://arxiv.org/abs/1603.09320) · [Qdrant의 HNSW와 양자화](../../../search/qdrant/lessons/04-hnsw-quantization.md)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>탐색 범위에 따른 방문 경로와 도착점</summary>

진입점 S에서 A는 가깝지만 막다른 길이고 조금 더 먼 B를 지나야 목표 T가 나옵니다. 단순화한 그래프에서 후보 폭만 바꿨습니다. 목록은 방문 순서이고 끝 글자는 가장 가까운 점입니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 후보 한 개 유지 | `['S', 'A'] A` | A를 선택하면서 B로 가는 길을 버려 목표에 닿지 못합니다. |
| 후보 두 개 유지 | `['S', 'A', 'B', 'T'] T` | B에서도 다음 이웃을 탐색해 거리 0인 T를 발견합니다. |

두 번째 실행에서는 B와 T를 추가로 방문합니다. 더 찾아본 대가와 얻은 결과를 함께 비교하세요.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 31편](31-exact.md) · [RAG 60편 목차](../README.md) · [33편 →](33-compression.md)
