# Nitro Enclaves 입문 · 한 가지 조건씩 바꾸는 12문제

- **목적** · 각 강의에서 쓰는 판단 하나를 따로 실행해 봅니다.
- **관련 강의** · [전체 학습 순서](../README.md)
- **구조** · Bash에 블록을 복사하면 Python 3 표준 기능만 사용합니다. 저장소 파일이 없어도 됩니다.
- **제약** · 숫자와 가상 필드를 비교합니다. 실제 AWS 자원은 만들지 않습니다.

<a id="local-01"></a>

## 01. 부모가 받은 값

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 부모가 받은 값

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `[]`부터 마지막 줄 `['amount']`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

응답에 금액을 추가하면 실제로 보이는 필드가 어떻게 바뀔까요? [01강 본문](../lessons/01-boundary.md)

```bash
python3 - <<'PY'
sensitive = {"memo", "amount"}
for fields in [{"days"}, {"days", "amount"}]:
    print(sorted(fields & sensitive))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
[]
['amount']
```

<a id="local-02"></a>

## 02. 어느 자원이 먼저 모자랄까요?

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 어느 자원이 먼저 모자랄까요?

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `2`부터 마지막 줄 `3`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

엔클레이브 한 개당 vCPU 2개와 1,024MiB가 필요합니다. 첫 줄에서는 CPU가, 다음 줄에서는 메모리가 먼저 소진됩니다. [02강 본문](../lessons/02-resources.md)

```bash
python3 - <<'PY'
for cpu, mib in [(4, 3072), (6, 2048), (6, 3072)]:
    print(min(4, cpu // 2, mib // 1024))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
2
2
3
```

<a id="local-03"></a>

## 03. 실행 목록과 파일 목록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 실행 목록과 파일 목록

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `['shop.eif']`부터 마지막 줄 `[]`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

종료한 뒤 다시 쓸 수 있는 대상을 구분합니다. [03강 본문](../lessons/03-image.md)

```bash
python3 - <<'PY'
files = ["shop.eif"]
running = ["example-run"]
running.clear()
print(files)
print(running)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
['shop.eif']
[]
```

<a id="local-04"></a>

## 04. 어디가 한 문장의 끝일까요?

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 어디가 한 문장의 끝일까요?

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `2`부터 마지막 줄 `B-102`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

두 요청이 한꺼번에 도착해도 끝 표시로 나눌 수 있습니다. [04강 본문](../lessons/04-vsock.md)

```bash
python3 - <<'PY'
stream = b"B-102\nB-101\n"
print(stream.count(b"\n"))
print(stream.splitlines()[0].decode())
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
2
B-102
```

<a id="local-05"></a>

## 05. 평문 확인

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 평문 확인

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `True False`부터 마지막 줄 `True True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

키 이름이 있어도 값이 비어 있을 수 있습니다. [05강 본문](../lessons/05-key.md)

```bash
python3 - <<'PY'
for reply in [{"Plaintext": None}, {"Plaintext": "example"}]:
    print("Plaintext" in reply, bool(reply.get("Plaintext")))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
True False
True True
```

<a id="local-06"></a>

## 06. 누가 어떤 이미지를 썼나요?

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 누가 어떤 이미지를 썼나요?

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `shop A True`부터 마지막 줄 `shop B False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

두 조건 중 하나만 맞으면 허용할까요? [06강 본문](../lessons/06-attestation.md)

```bash
python3 - <<'PY'
for role, image in [("shop","A"), ("other","A"), ("shop","B")]:
    print(role, image, role == "shop" and image == "A")
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
shop A True
other A False
shop B False
```

<a id="local-07"></a>

## 07. 이미 배정된 장치

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 이미 배정된 장치

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `2 True`부터 마지막 줄 `0 False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

같은 노드의 장치 총량이 2일 때 하나를 더 요청할 수 있는지 살펴봅니다. [07강 본문](../lessons/07-eks-node.md)

```bash
python3 - <<'PY'
for used in [0, 1, 2]:
    remaining = 2 - used
    print(remaining, remaining >= 1)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
2 True
1 True
0 False
```

<a id="local-08"></a>

## 08. 원본이 다른 경우

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 원본이 다른 경우

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `B-102 True`부터 마지막 줄 `B-101 False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

담당 주문이 맞아도 실제 주문이 다를 수 있습니다. [08강 본문](../lessons/08-eks-caller.md)

```bash
python3 - <<'PY'
assigned = requested = "B-102"
for actual in ["B-102", "B-101"]:
    print(actual, assigned == requested == actual)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
B-102 True
B-101 False
```

<a id="local-09"></a>

## 09. 기밀 모드 준비물

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 기밀 모드 준비물

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `False`부터 마지막 줄 `True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

Cedar 정책 항목의 존재만 봅니다. 내용이 유효한지 판정하는 예제는 아닙니다. [09강 본문](../lessons/09-sandboxes.md)

```bash
python3 - <<'PY'
key = "sandbox.amazonaws.com/policy"
for annotations in [{}, {key: "example"}]:
    print(bool(annotations.get(key)))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
False
True
```

<a id="local-10"></a>

## 10. 숫자 3의 형식

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 숫자 3의 형식

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `3 True True`부터 마지막 줄 `'3' False False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

실수와 정수를 구분합니다. [10강 본문](../lessons/10-order.md)

```bash
python3 - <<'PY'
for days in [3, 3.0, "3"]:
    print(repr(days), days == 3, type(days) is int)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
3 True True
3.0 True False
'3' False False
```

<a id="local-11"></a>

## 11. 한 주문에 대한 두 요청

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 한 주문에 대한 두 요청

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `1 2`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

동일한 주문을 두 번 조회한 사례입니다. [11강 본문](../lessons/11-bedrock.md)

```bash
python3 - <<'PY'
requests = [("B-102", "turn7"), ("B-102", "turn9")]
print(len({o for o, t in requests}), len({t for o, t in requests}))
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
1 2
```

<a id="local-12"></a>

## 12. 철회할 버전

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 철회할 버전

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `['A']`부터 마지막 줄 `True`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

동시 승인 구간을 끝내면 어느 버전이 빠질까요? [12강 본문](../lessons/12-release.md)

```bash
python3 - <<'PY'
during = {"A", "B"}
after = {"B"}
print(sorted(during - after))
print("B" in after)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
['A']
True
```
