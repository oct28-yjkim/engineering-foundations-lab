# 한 가지 조건만 바꿔 보는 코딩 에이전트 예제

- **목적** · 전체 실행기를 열기 전에 결과를 손으로 예측합니다.
- **관련 강의** · [코딩 에이전트와 음성 실습 12강](../README.md)
- **구조** · Bash에서 표준 입력으로 Python을 한 번씩 실행합니다. [파일 실습의 구조](../lessons/01-first-fix.md#2-구조)도 참고하세요.
- **제약** · 메모리에서 예시 값을 비교합니다. 실제 파일과 HTTP 요청은 본 실습과 테스트에서 확인합니다.

<a id="local-01"></a>

## 01. 경계 양옆에 주문 한 건씩 놓기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 경계 양옆에 주문 한 건씩 놓기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `29999 False False`부터 마지막 줄 `30001 True True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

왜 3만 원만 틀릴까요? [강의로 이동](../lessons/01-first-fix.md)

```bash
python3 - <<'PY'
for x in (29999, 30000, 30001):
    print(x, x > 30000, x >= 30000)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
29999 False False
30000 False True
30001 True True
```

<a id="local-02"></a>

## 02. 필드 이름을 집합으로 비교하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 필드 이름을 집합으로 비교하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `True`부터 마지막 줄 `False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

추가 인자 하나가 요청을 바꿉니다. [강의로 이동](../lessons/02-function-calling.md)

```bash
python3 - <<'PY'
for args in [{"path": "a.py"}, {"path": "a.py", "extra": 1}]:
    print(set(args) == {"path"})
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
True
False
```

<a id="local-03"></a>

## 03. 대화의 최근 두 건 꺼내기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 대화의 최근 두 건 꺼내기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `['read', 'patch']`부터 마지막 줄 `['failure', 'read', 'patch']`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

실패가 잘려 나가는 상황을 확인합니다. [강의로 이동](../lessons/03-context.md)

```bash
python3 - <<'PY'
events = ["failure", "search", "read", "patch"]
print(events[-2:])
print([events[0], *events[-2:]])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
['read', 'patch']
['failure', 'read', 'patch']
```

<a id="local-04"></a>

## 04. 단계 한도 정하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 단계 한도 정하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `4 patch`부터 마지막 줄 `5 test`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

마지막 단계가 무엇인지 봅니다. [강의로 이동](../lessons/04-loop.md)

```bash
python3 - <<'PY'
steps = ["test", "search", "read", "patch", "test"]
for n in (4, 5):
    print(n, steps[:n][-1])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
4 patch
5 test
```

<a id="local-05"></a>

## 05. 경로 이름 확인하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 경로 이름 확인하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `a.py True`부터 마지막 줄 `../a.py False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

두 경로에서 파일 이름은 같습니다. 전체 문자열로 비교해 보세요. [강의로 이동](../lessons/05-permissions.md)

```bash
python3 - <<'PY'
for path in ("a.py", "../a.py"):
    print(path, path in {"a.py", "b.py"})
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
a.py True
../a.py False
```

<a id="local-06"></a>

## 06. 회귀를 만든 주문 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 회귀를 만든 주문 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `[30001]`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

등호만 쓰면 놓치는 금액을 찾습니다. [강의로 이동](../lessons/06-repair.md)

```bash
python3 - <<'PY'
print([x for x in (29999, 30000, 30001) if (x == 30000) != (x >= 30000)])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
[30001]
```

<a id="local-07"></a>

## 07. 문자열 안에서 도구 인자 읽기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 문자열 안에서 도구 인자 읽기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `str can_return`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

파이썬에서 JSON 문자열을 해석합니다. [강의로 이동](../lessons/07-local-llm.md)

```bash
python3 - <<'PY'
import json
args = '{"query":"can_return"}'
print(type(args).__name__, json.loads(args)["query"])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
str can_return
```

<a id="local-08"></a>

## 08. 두 가지 승인 조건 결합하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 두 가지 승인 조건 결합하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `False`부터 마지막 줄 `True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

검증과 동의 두 값이 모두 참이어야 합니다. [강의로 이동](../lessons/08-review.md)

```bash
python3 - <<'PY'
for verified, decision in [(False, "accept"), (True, "return"), (True, "accept")]:
    print(verified and decision == "accept")
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
False
False
True
```

<a id="local-09"></a>

## 09. 거절도 포함해 비율 계산하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 거절도 포함해 비율 계산하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `33.3%`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

해결된 한 건을 전체 과제 수로 나눕니다. [강의로 이동](../lessons/09-evaluation.md)

```bash
python3 - <<'PY'
results = ["verified", "regression", "refused"]
print(f"{results.count('verified') / len(results):.1%}")
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
33.3%
```

<a id="local-10"></a>

## 10. 비교 방향 보존하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 비교 방향 보존하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `>=`부터 마지막 줄 `>`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

경계가 포함되는지에 따라 연산자를 결정합니다. [강의로 이동](../lessons/10-capstone.md)

```bash
python3 - <<'PY'
for old, include in [(">", True), ("<", True), (">=", False)]:
    print(old.rstrip("=") + ("=" if include else ""))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
>=
<=
>
```

<a id="local-11"></a>

## 11. 띄어쓰기를 채점에 포함할까요?

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 띄어쓰기를 채점에 포함할까요?

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `False`부터 마지막 줄 `True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

STT 전사문과 원문에서 공백 하나가 다르면 어떤 결과가 나오는지 확인합니다. [강의로 이동](../lessons/11-stt.md)

```bash
python3 - <<'PY'
reference, transcript = "알려 주세요", "알려주세요"
print(reference == transcript)
print(reference.replace(" ", "") == transcript.replace(" ", ""))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
False
True
```

<a id="local-12"></a>

## 12. 음성 파일의 길이를 초로 바꾸기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 음성 파일의 길이를 초로 바꾸기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `3.622`부터 마지막 줄 `2.995`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

두 TTS 파일에서 프레임 수를 읽었습니다. 초당 44,100프레임이면 각각 몇 초일까요? [강의로 이동](../lessons/12-tts.md)

```bash
python3 - <<'PY'
for frames in (159744, 132096):
    print(f"{frames / 44100:.3f}")
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
3.622
2.995
```
