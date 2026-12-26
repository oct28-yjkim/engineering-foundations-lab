# RAG 18. 정확한 규정이 뒤로 밀려도 검색 점수는 같을까요?

[← 17편](17-recall.md) · [RAG 60편 목차](../README.md) · [19편 →](19-claims.md)

두 검색기 모두 정확한 규정 한 건과 참고 공지 한 건을 찾았습니다. 그런데 한 검색기는 참고 공지만 맨 위에 올립니다. 둘 다 맞았다고 표시하면 어떤 차이가 사라질까요?

**4부 · 검색과 답변 평가　|　MRR과 nDCG** · [실습 결과 바로 보기](#rag-results)

## 1. 첫 유용한 결과와 전체 순서 { #1-쉬운-말로-먼저 }

첫 관련 결과 순위의 역수가 RR이고 이를 질문별로 평균하면 MRR입니다. 관련성 1점 이상을 전부 정답으로 정하면 1점짜리 참고 공지와 2점짜리 정확한 규정을 구별하지 못합니다. nDCG는 등급을 유지합니다.

## 2. 구조

물리 구조: 해당 없음. 이 예제는 한 프로세스 안에서 고정된 자료를 비교합니다.

**그림 18-1. 논리 구조: 순서 민감도 비교**

```mermaid
flowchart LR
    A["관련성 등급 목록"] --> B["첫 양수 위치"]
    A --> C["위치별 할인 이득"]
    B --> D["순서 민감도 비교"]
    C --> D
```

## 3. 동작 흐름

여기서는 i위의 등급 g에 대해 (2의 g제곱 − 1) / log₂(i + 1)을 더해 DCG를 계산합니다. 같은 질문의 전체 정답표에서 높은 등급부터 정렬한 이상적인 순서의 DCG로 나누면 nDCG가 됩니다.

**그림 18-2. 동작 흐름: 질문별 점수 평균**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as MRR과 nDCG
    participant C as 결과
    A->>B: 문서별 관련성 등급 기록
    B->>B: 첫 정답과 등급별 위치 계산
    B->>C: 질문별 점수 평균
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　정답 문서의 위치 → 순서를 반영하는 평가 점수

1. **Skydive에 요청** “이 실습에서 ‘정답 문서의 위치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `0.75 0.674`인지 확인하세요. “**순서를 반영하는 평가 점수**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 정확한 규정만 관련 있다고 바꾸면요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

이 예제의 후보 세 개가 전체 평가 대상입니다. 순서만 바꿉니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
from math import log2
from statistics import mean

def dcg(grades):
    return sum((2**g - 1) / log2(i+1) for i, g in enumerate(grades, 1))

for queries in [([1, 0, 2], [0, 2, 1]), ([2, 1, 0], [0, 2, 1])]:
    rr = [next((1/i for i, g in enumerate(q, 1) if g), 0) for q in queries]
    nd = [dcg(q) / dcg(sorted(q, reverse=True)) for q in queries]
    print(mean(rr), round(mean(nd), 3))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
0.75 0.674
0.75 0.83
```

첫 질문의 첫 양수 위치와 두 번째 질문은 그대로입니다. MRR은 같지만 첫 질문의 2점 문서가 맨 앞으로 오면서 평균 nDCG가 오릅니다.

</details>

## 5. 제약과 점검 방법

반환된 후보만 정렬해 이상적인 순위를 만들면 놓친 정답이 사라집니다. 실제 평가는 검색 결과 밖의 문서까지 포함한 정답표가 필요합니다. 이상적인 DCG가 0인 질문의 처리도 미리 정합니다.

## 확인 문제

<details>
<summary>정확한 규정만 관련 있다고 바꾸면요?</summary>
<p>RR 계산에서 등급 2만 인정하면 첫 질문의 첫 정답 위치가 3위에서 1위로 바뀝니다.</p>
</details>

## 더 읽기

[검색 평가 지표 정의](https://ir-measur.es/en/latest/measures.html) · [검색 순위와 인용 채점](../../ai-engineering/lessons/05-evaluation.md)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>정확한 규정을 1위로 올린 뒤의 MRR과 nDCG</summary>

첫 질문에서 관련성 2점짜리 정확한 규정을 3위에서 1위로 옮겼습니다. 두 번째 질문의 결과는 고정했습니다. 출력은 두 질문의 평균 MRR과 평균 nDCG 순입니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 참고 공지가 먼저 | `0.75 0.674` | 1점짜리 공지도 관련 결과이므로 첫 번째 질문의 역순위는 이미 1입니다. |
| 정확한 규정이 먼저 | `0.75 0.83` | 첫 관련 결과의 위치는 그대로입니다. 높은 등급을 앞에 둔 효과는 nDCG가 0.674에서 0.83으로 오르며 드러납니다. |

관련 결과를 2점 이상으로 한정해 보세요. 첫 질문의 역순위가 1/3에서 1로 오릅니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 17편](17-recall.md) · [RAG 60편 목차](../README.md) · [19편 →](19-claims.md)
