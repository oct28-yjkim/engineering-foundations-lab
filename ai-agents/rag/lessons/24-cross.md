# RAG 24. 후보 50개를 다시 읽히는 비용을 들일 만할까요?

[← 23편](../../ai-engineering/lessons/04-reranking.md) · [RAG 60편 목차](../README.md) · [25편 →](25-mmr.md)

‘행사 상품 반품 불가’와 ‘행사 상품 반품 가능’에는 같은 단어가 많습니다. 검색 후보가 50개라면 질문과 각 문서를 다시 짝지어 읽을 만한 가치가 있을까요?

**5부 · 검색어 개선과 재순위　|　교차 인코더** · [실습 결과 바로 보기](#rag-results)

## 1. 두 문장을 언제 만나게 할까요? { #1-쉬운-말로-먼저 }

두 인코더로 질문과 문서를 따로 표현하면 문서 벡터를 미리 계산할 수 있습니다. 교차 인코더는 질문과 후보를 함께 입력해 관련성을 매깁니다. 질문이 바뀔 때마다 쌍을 다시 평가하므로 보통 앞단 검색으로 후보 수를 줄입니다.

## 2. 구조

**그림 24-1. 물리 구조: 서비스에서 각 역할을 맡는 구성 요소**

```mermaid
flowchart TB
    subgraph SYS["서비스 구성 예시"]
    X["후보 검색기"] --- Y["재순위 모델 서버"]
    Y --- Z["답변 생성기"]
    end
```

**그림 24-2. 논리 구조: 정답 위치와 처리 묶음**

```mermaid
flowchart LR
    A["후보 50건"] --> B["상위 10건만 재평가"]
    A --> C["50건 모두 재평가"]
    B --> D["정답 위치와 처리 묶음"]
    C --> D
```

## 3. 동작 흐름

정답이 원래 17위라면 10개만 다시 읽는 방식은 해당 정답을 볼 수 없습니다. 후보별 점수가 이미 기록돼 있다고 가정하고 깊이를 바꿔 재생합니다. 한 번에 여덟 쌍씩 처리할 때의 묶음 수도 셉니다.

**그림 24-3. 동작 흐름: 다시 매긴 상위 다섯 개 확인**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 교차 인코더
    participant C as 결과
    A->>B: 후보를 지정 깊이까지 선택
    B->>B: 질문과 문서 쌍을 묶어 평가
    B->>C: 다시 매긴 상위 다섯 개 확인
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　다시 읽힐 후보 수 → 정답 순위와 추가 비용

1. **Skydive에 요청** “이 실습에서 ‘다시 읽힐 후보 수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 2줄입니다. 첫 줄이 `10 [1, 2, 3, 4, 5] False 2`인지 확인하세요. “**정답 순위와 추가 비용**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 50개를 봐도 후보에 정답이 없으면요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

같은 점수표를 앞에서 잘랐을 때 무엇이 달라질까요?

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
from math import ceil

scores = {i: 1/i for i in range(1, 51)}
scores[17] = 1.5
for n in (10, 50):
    ranked = sorted(range(1, n+1), key=scores.get, reverse=True)
    print(n, ranked[:5], 17 in ranked[:5], ceil(n/8))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
10 [1, 2, 3, 4, 5] False 2
50 [17, 1, 2, 3, 4] True 7
```

첫 실행은 두 묶음이지만 정답이 없습니다. 두 번째는 일곱 묶음에서 17번이 맨 위로 올라옵니다. 묶음 수는 모델 처리 시간의 실측값이 아닙니다.

</details>

## 5. 제약과 점검 방법

실제 비교에서는 같은 질문으로 후보를 저장한 다음 모델에 넣는 길이와 배치 크기를 고정합니다. 입력 잘림으로 뒤쪽 예외가 사라질 수 있으므로 점수와 마지막으로 읽힌 문장도 함께 기록하세요.

## 확인 문제

<details>
<summary>50개를 봐도 후보에 정답이 없으면요?</summary>
<p>첫 단계의 필터와 검색어부터 고칩니다. 재순위 모델의 크기를 바꿔도 없는 후보는 추가되지 않습니다.</p>
</details>

## 더 읽기

[BERT로 문서 재정렬하기](https://arxiv.org/abs/1901.04085) · [검색과 재순위의 구현](https://www.sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>후보 10건과 50건의 검색 품질과 처리 횟수</summary>

처음에 17위였던 정답을 다시 평가하면 가장 높은 점수를 받도록 만든 예제입니다. 각 줄은 후보 수, 최종 상위 5개 ID, 정답 포함 여부, 여덟 쌍씩 묶은 처리 횟수입니다.

| 실행 조건 | 실행 결과 | 해설 |
| --- | --- | --- |
| 10건을 다시 평가 | `10 [1, 2, 3, 4, 5] False 2` | 두 묶음이면 충분하지만 17번 문서는 평가 대상에 들지 못합니다. |
| 50건을 다시 평가 | `50 [17, 1, 2, 3, 4] True 7` | 17번이 첫 번째로 올라옵니다. 마지막 두 쌍까지 처리하려면 일곱 묶음이 필요합니다. |

후보 수를 16과 17로 바꿔 보세요. 정답이 처음 포함되는 시점과 처리 묶음이 늘어나는 시점이 일치합니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 23편](../../ai-engineering/lessons/04-reranking.md) · [RAG 60편 목차](../README.md) · [25편 →](25-mmr.md)
