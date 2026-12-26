# Bedrock 입문 · 서점 질문으로 확인하는 8가지 조건

- **목적** · 강의에서 사용하는 판단 조건을 작은 입력으로 먼저 확인합니다.
- **관련 강의** · [전체 목차](../README.md)
- **구조** · Bash에서 Python 표준 라이브러리만 사용합니다.
- **제약** · 고정된 예시를 계산하며 실제 브라우저와 AWS를 호출하지 않습니다.

<a id="local-05"></a>

## 05. 형식과 정답 비교

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 형식과 정답 비교

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `3 True True`부터 마지막 줄 `'3' False False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

정수만 허용하면 문자열은 거를 수 있습니다. 숫자 7은 여전히 통과합니다. [05강으로 이동](../lessons/05-schema.md)

```bash
python3 - <<'PY'
for days in (3, 7, "3"):
    print(repr(days), type(days) is int, days == 3)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
3 True True
7 True False
'3' False False
```

<a id="local-09"></a>

## 09. 상품 종류와 버전

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 상품 종류와 버전

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `2`부터 마지막 줄 `1`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

버전 2만 선택하면 일반 도서도 남습니다. [09강으로 이동](../lessons/09-filter.md)

```bash
python3 - <<'PY'
docs = [("sale", 1), ("general", 2), ("sale", 2)]
print(sum(v == 2 for kind, v in docs))
print(sum(kind == "sale" and v == 2 for kind, v in docs))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
2
1
```

<a id="local-10"></a>

## 10. 후보 수

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 후보 수

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `[False, True]`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

정답 문서가 두 번째인 상황입니다. [10강으로 이동](../lessons/10-retrieve.md)

```bash
python3 - <<'PY'
ids = ["P2-v1", "P2-v2"]
print(["P2-v2" in ids[:k] for k in (1, 2)])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
[False, True]
```

<a id="local-11"></a>

## 11. 답과 출처

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 답과 출처

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `P3 False`부터 마지막 줄 `P2-v2 True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

기한을 맞혀도 근거 문서를 놓칠 수 있습니다. [11강으로 이동](../lessons/11-citations.md)

```bash
python3 - <<'PY'
for source in ("P3", "P2-v2"):
    print(source, (3, source) == (3, "P2-v2"))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
P3 False
P2-v2 True
```

<a id="local-20"></a>

## 20. 정책 판정 누락

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 정책 판정 누락

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `continue`부터 마지막 줄 `hold`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

응답이 오지 않은 경우까지 비교합니다. [20강으로 이동](../lessons/20-apply.md)

```bash
python3 - <<'PY'
for action in ("NONE", "GUARDRAIL_INTERVENED", None):
    print("continue" if action == "NONE" else "hold")
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
continue
hold
hold
```

<a id="local-21"></a>

## 21. 문서와 주문

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 문서와 주문

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `supports True`부터 마지막 줄 `applies False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

옛 문서에는 맞는 7일이 현재 주문에는 맞지 않습니다. [21강으로 이동](../lessons/21-grounding.md)

```bash
python3 - <<'PY'
document, order = (1, 7), (2, 3)
print("supports", document[1] == 7)
print("applies", document[0] == order[0])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
supports True
applies False
```

<a id="local-25"></a>

## 25. 입력 단위 비용

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 입력 단위 비용

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `saved -5`부터 마지막 줄 `saved 3`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

1,000토큰을 쓸 때 일반 10점, 캐시 쓰기 15점, 캐시 읽기 2점을 가정합니다. [25강으로 이동](../lessons/25-cache.md)

```bash
python3 - <<'PY'
for hits in (0, 1):
    print("saved", (1 + hits) * 10 - (15 + hits * 2))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
saved -5
saved 3
```

<a id="local-37"></a>

## 37. 허용된 조합

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 허용된 조합

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `True`부터 마지막 줄 `False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

도구 이름과 주문 번호를 함께 대조합니다. [37강으로 이동](../lessons/37-tools.md)

```bash
python3 - <<'PY'
allowed = ("lookup_order", "B-102")
for pair in [allowed, ("lookup_order", "B-101"), ("refund", "B-102")]:
    print(pair == allowed)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
True
False
False
```
