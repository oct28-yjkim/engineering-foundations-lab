# RAG 41. RAG를 제안한 논문은 검색과 생성을 어떻게 묶었을까요?

[← 40편](40-pages.md) · [RAG 60편 목차](../README.md) · [42편 →](42-negatives.md)

답변이 두 토큰이고 참고 문서가 두 개뿐이라고 해 봅시다. 첫 토큰은 A가, 다음 토큰은 B가 잘 설명합니다. 답변 전체의 확률을 구할 때 문서의 기여를 언제 합쳐야 할까요?

**9부 · 논문에서 에이전트까지　|　RAG-Sequence와 RAG-Token** · [실습 결과 바로 보기](#rag-results)

## 1. 문서를 확률 계산에 넣는 두 방법 { #1-쉬운-말로-먼저 }

2020년 RAG 논문은 검색한 문서를 관측되지 않은 변수로 다룹니다. 문서 z의 검색 가중치를 w(z), 앞 토큰들과 z를 조건으로 정답 토큰 i가 나올 확률을 p(i,z)라고 두겠습니다. 같은 정답 문자열을 두 방식으로 평가합니다.

## 2. 구조

물리 구조: 해당 없음. 두 확률식을 같은 입력으로 손계산합니다.

**그림 41-1. 논리 구조: 같은 문자열의 확률**

```mermaid
flowchart LR
    A["문서별 검색 가중치"] --> B["문서별로 곱한 뒤 합산"]
    A --> C["토큰마다 합산한 뒤 곱함"]
    B --> D["같은 문자열의 확률"]
    C --> D
```

## 3. 동작 흐름

RAG-Sequence는 문서마다 전체 토큰 확률을 먼저 곱하고 검색 가중치를 곱해 합칩니다. RAG-Token은 각 위치마다 문서별 조건부 확률의 가중합을 구하고 그 결과를 곱합니다. 토큰마다 검색 서버를 다시 호출해야 한다는 의미는 아닙니다.

**그림 41-2. 동작 흐름: 곱과 합의 순서를 바꿔 비교**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as RAG-Sequence와 RAG-Token
    participant C as 결과
    A->>B: 검색 가중치 고정
    B->>B: 문서별 조건부 확률 확인
    B->>C: 곱과 합의 순서를 바꿔 비교
```

## 4. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　문서별 검색 확률과 답변 확률 → 답변을 선택할 때의 결합 점수

1. **Skydive에 요청** “이 실습에서 ‘문서별 검색 확률과 답변 확률’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 Python 블록을 Bash에서 끝까지 실행하세요. 각 출력 옆에 사용한 입력을 적고 달라진 조건에 밑줄을 그으세요.
3. **결과 확인** 첫 블록의 예상 출력은 1줄입니다. 첫 줄이 `0.09 0.25`인지 확인하세요. “**답변을 선택할 때의 결합 점수**에 주목해서 실제 출력과 예상 출력을 줄마다 대조해 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** 문서를 한 개만 쓰고 가중치가 1이면요?

실행기 계획 · 출력 대조 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

문서 가중치는 각각 절반입니다. 두 번째 확률은 첫 정답 토큰이 주어진 상태의 값입니다.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
from math import prod

docs = [(.5, [.9, .1]), (.5, [.1, .9])]
sequence = sum(w * prod(ps) for w, ps in docs)
token = prod(sum(w * ps[i] for w, ps in docs) for i in range(2))
print(round(sequence, 3), round(token, 3))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
0.09 0.25
```

각 문서에서 두 토큰을 함께 설명할 확률은 0.09입니다. 위치마다 섞으면 0.5 × 0.5가 됩니다. 03편처럼 문장을 한 프롬프트에 붙이는 방식에는 이 문서별 주변화 계산이 명시적으로 들어 있지 않습니다.

</details>

## 5. 제약과 점검 방법

작은 표는 한 정답 문자열의 확률을 비교합니다. 어떤 문장이 생성될지나 실제 정확도를 비교한 결과는 아닙니다. 전체 문서 대신 검색 상위 문서를 사용한다는 근사도 남습니다.

## 확인 문제

<details>
<summary>문서를 한 개만 쓰고 가중치가 1이면요?</summary>
<p>두 식 모두 같은 문서에서 계산한 토큰 확률의 곱입니다.</p>
</details>

## 더 읽기

[RAG 원 논문](https://arxiv.org/abs/2005.11401)

<a id="rag-results"></a>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>문서 단위와 토큰 단위의 생성 확률 비교</summary>

문서 A는 첫 토큰, B는 다음 토큰을 잘 설명합니다. 두 문서에 같은 가중치를 주고, 한 문자열의 확률을 두 가지 순서로 계산했습니다.

| 확인 항목 | 실행 결과 | 해설 |
| --- | --- | --- |
| RAG-Sequence와 RAG-Token | `0.09 0.25` | 왼쪽은 문서별로 0.9 × 0.1을 계산한 뒤 평균한 값입니다. 오른쪽은 토큰마다 평균을 내고 0.5 × 0.5를 계산한 값입니다. |

두 문서의 토큰 확률을 모두 [0.9, 0.1]로 맞춰 보세요. 두 방식 모두 0.09를 냅니다.

[실습 코드로 돌아가기](#4-lab)

</details>

---

[← 40편](40-pages.md) · [RAG 60편 목차](../README.md) · [42편 →](42-negatives.md)
