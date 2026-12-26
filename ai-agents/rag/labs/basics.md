# RAG 실습 · 문장 세 개로 확인하는 검색과 답변

[전체 60편](../README.md) · [검증 기록](validation.md)

## 작은 입력으로 먼저 계산하기

일반 상품 반품은 P1에 7일, 행사 상품 반품은 P2에 3일, 배송 안내는 P3에 2일이라고 적었습니다. 고객이 행사 상품을 반품하려고 합니다. 아래 예제는 각각 독립적으로 실행할 수 있습니다.

<a id="local-01"></a>

## 01. 기한은 맞고 출처는 틀린 답

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 기한은 맞고 출처는 틀린 답

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `correct True`부터 마지막 줄 `supported False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[첫 질문과 근거](../lessons/01-first.md)에서 답변에 적힌 3일과 P3에 적힌 숫자를 비교해 보세요.

```bash
python3 - <<'PY'
days = {"P1": 7, "P2": 3, "P3": 2}
answer, cited = 3, "P3"
print("correct", answer == days["P2"])
print("supported", cited == "P2" and days[cited] == answer)
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
correct True
supported False
```

인용 문서만 P2로 바꾸면 두 값이 모두 참입니다.

</details>

<a id="local-15"></a>

## 15. 두 목록에 함께 나타난 후보

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 두 목록에 함께 나타난 후보

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `P2`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[순위 합치기](../lessons/15-rrf.md)에서 P1은 한 목록에서 1위, P2는 두 목록에서 모두 2위입니다. 순위에 더할 상수를 10으로 놓습니다.

```bash
python3 - <<'PY'
scores = {"P1": 1/11, "P2": 1/12 + 1/12}
print(max(scores, key=scores.get))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
P2
```

각 검색기에서 1위만 가져오면 P2가 계산 대상에서 빠집니다.

</details>

<a id="local-17"></a>

## 17. 적중과 재현율

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 적중과 재현율

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `True 0.5`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[필수 조항 둘 중 하나만 찾은 경우](../lessons/17-recall.md)입니다. 배송비 조항 P4가 추가됐습니다.

```bash
python3 - <<'PY'
required = {"P2", "P4"}
hits = ["P1", "P2", "P3"]
found = required.intersection(hits)
print(bool(found), len(found) / len(required))
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
True 0.5
```

정답이 하나 이상 있다는 사실과 모든 근거가 있다는 사실은 다릅니다.

</details>

<a id="local-29"></a>

## 29. 사본과 충돌 구분하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 사본과 충돌 구분하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `answer`부터 마지막 줄 `review`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[답변을 보류해야 하는 경우](../lessons/29-abstain.md)에서 같은 조건의 조항 두 개를 비교합니다.

```bash
python3 - <<'PY'
for values in ([3, 3], [7, 3], []):
    print("answer" if len(set(values)) == 1 else "review")
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
answer
review
review
```

숫자가 같더라도 실제 답변 전에는 기간을 세는 기준일과 예외를 다시 확인합니다.

</details>

<a id="local-60"></a>

## 60. 정답 숫자로는 구별할 수 없는 두 실패

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 정답 숫자로는 구별할 수 없는 두 실패

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `version`부터 마지막 줄 `match`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[마지막 실험](../lessons/60-finale.md)에서 7일이라는 오답이 어디에서 왔는지 확인합니다.

```bash
python3 - <<'PY'
for item, version in [("sale", 1), ("general", 2), ("sale", 2)]:
    if version != 2:
        print("version")
    elif item != "sale":
        print("item")
    else:
        print("match")
PY
```

<details class="lab-result" markdown="1">
<summary>실행 결과</summary>

<!-- lab: expect match=exact -->
```text
version
item
match
```

과거 행사 규정은 버전을, 일반 규정은 상품 종류를 바로잡아야 합니다. 결과가 똑같이 틀려도 처음 잘못된 단계가 다릅니다.

</details>

## 실습 설명과 실행 결과

<details class="lab-result" markdown="1">
<summary>다섯 가지 예제의 출력과 해설</summary>

다섯 예제에서 확인한 값을 한 표에 모았습니다. 편 번호를 누르면 해당 글의 실습 해설로 이동합니다.

| 예제 | 실행 결과 | 해설 |
| --- | --- | --- |
| [01 · 인용](../lessons/01-first.md#rag-results) | `correct True`, `supported False` | 3일은 맞혔지만 출처가 배송 안내입니다. |
| [15 · 순위 결합](../lessons/15-rrf.md#rag-results) | `P2` | 두 목록의 2위를 합친 점수가 한 목록의 1위보다 높습니다. |
| [17 · 재현율](../lessons/17-recall.md#rag-results) | `True 0.5` | 검색한 필수 조항은 두 개 중 하나입니다. |
| [29 · 보류](../lessons/29-abstain.md#rag-results) | `answer`, `review`, `review` | 기한이 같을 때만 답하고, 충돌하거나 자료가 없으면 검토합니다. |
| [60 · 원인 구분](../lessons/60-finale.md#rag-results) | `version`, `item`, `match` | 버전 오류와 상품 오류를 구별한 뒤 두 조건이 모두 맞는지 봅니다. |

</details>
