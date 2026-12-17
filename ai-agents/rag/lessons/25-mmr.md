# RAG 25. 검색한 두 문장이 같은 공지의 사본이라면요?

[← 24편](24-cross.md) · [RAG 60편 목차](../README.md) · [26편 →](26-budget.md)

상위 두 문서가 ‘기한은 3일’이라는 같은 공지입니다. 고객이 같이 물어본 배송비는 3위입니다. 두 자리 중 하나를 배송비에 줄 방법이 있을까요?

**5부 · 검색어 개선과 재순위　|　다양성 · MMR**

## 1. 두 번째 자리를 고르는 기준 { #1-쉬운-말로-먼저 }

MMR은 질문과의 관련성에서 이미 고른 자료와의 중복을 뺍니다. 후보 d의 점수를 λ × 관련성 − (1 − λ) × 선택한 자료와의 최대 유사도로 둡니다. λ가 1이면 관련성만 남습니다.

## 2. 구조

물리 구조: 해당 없음. 이 예제는 한 프로세스 안에서 고정된 자료를 비교합니다.

**그림 25-1. 논리 구조: 남은 한 자리**

```mermaid
flowchart LR
    A["기한 공지를 먼저 선택"] --> B["같은 공지의 사본"]
    A --> C["배송비 조항"]
    B --> D["남은 한 자리"]
    C --> D
```

## 3. 동작 흐름

첫 자리는 관련성이 가장 높은 원문입니다. 다음에는 사본과 배송비 조항 각각에 대해 원문과의 유사도를 뺍니다. 세 번째부터는 이미 뽑은 모든 문서 중 가장 비슷한 것과의 유사도를 사용합니다.

**그림 25-2. 동작 흐름: 남은 한 자리의 점수 비교**

```mermaid
sequenceDiagram
    autonumber
    participant A as 입력
    participant B as 다양성
    participant C as 결과
    A->>B: 가장 관련 높은 자료 선택
    B->>B: 이미 고른 자료와 유사도 계산
    B->>C: 남은 한 자리의 점수 비교
```

## 4. LAB

관련성과 중복 유사도를 순서대로 넣었습니다. 가중치만 바꿔 보세요.

[실행 방법](../README.md#run) · Python 3.9 이상

```bash
python3 - <<'PY'
candidates = {"사본": (.94, .98), "배송비": (.78, .18)}
for w in (1, .6):
    scores = {k: round(w*r - (1-w)*dup, 3)
              for k, (r, dup) in candidates.items()}
    print(w, scores, max(scores, key=scores.get))
PY
```

**실행 결과**

<!-- lab: expect match=exact -->
```text
1 {'사본': 0.94, '배송비': 0.78} 사본
0.6 {'사본': 0.172, '배송비': 0.396} 배송비
```

관련성 차이는 0.16이지만 중복 차이는 0.80입니다. 가중치를 0.6으로 낮추면 배송비 조항이 선택됩니다. 질문에 필요한 두 사실을 모두 담을 기회가 생겼습니다.

## 5. 제약과 점검 방법

서로 다르기만 한 무관한 공지가 들어올 수도 있습니다. 최소 관련성 기준을 먼저 적용하고 관련성과 중복 점수의 범위를 맞추세요. 단순 사본은 ID나 내용 해시로 먼저 정리하는 편이 쉽습니다.

## 확인 문제

<details>
<summary>예외 규정이 본문과 매우 비슷하다면요?</summary>
<p>표현이 비슷해도 효력이 다릅니다. 반드시 필요한 예외를 별도 근거로 지정한 뒤 남는 자리만 다양화합니다.</p>
</details>

## 더 읽기

[검색과 재순위의 구현](https://www.sbert.net/examples/sentence_transformer/applications/retrieve_rerank/README.html) · [MMR 연구](https://www.cs.cmu.edu/~jgc/publication/The_Use_MMR_Diversity_Based_LTMIR_1998.pdf)

---

[← 24편](24-cross.md) · [RAG 60편 목차](../README.md) · [26편 →](26-budget.md)
