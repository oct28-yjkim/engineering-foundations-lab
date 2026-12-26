# RAG 평가 · 종이에 적은 답 확인하기

- **목적** · 본 실습에 앞서 작은 입력으로 계산을 검산합니다.
- **관련 강의** · [과정과 강의 목록](../README.md)
- **구조** · Bash에서 Python 한 번으로 실행합니다. 전체 실험은 각 강의의 구조 그림을 보세요.
- **제약** · 표준 라이브러리만 사용합니다. AWS 서비스에는 연결하지 않습니다.

<a id="local-00"></a>

## 00. 맞힌 숫자와 찾은 근거

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 맞힌 숫자와 찾은 근거

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `correct True`부터 마지막 줄 `has_rule False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

기한을 맞혔지만 상품의 반품 규정을 가져오지 못한 경우입니다. [강의로 이동](../lessons/00-retrieval-and-answer.md)

```bash
python3 - <<'PY'
retrieved = {"P1", "P3"}
answer = 3
print("correct", answer == 3)
print("has_rule", "P2" in retrieved)
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
correct True
has_rule False
```

<a id="local-01"></a>

## 01. 상품과 버전으로 후보 좁히기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 상품과 버전으로 후보 좁히기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `[('sale', 2)]`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[01강에서 이어서 실습하기](../lessons/01-metadata.md)

```bash
python3 - <<'PY'
docs = [('sale', 1), ('general', 2), ('sale', 2)]
print([x for x in docs if x == ('sale', 2)])
PY
```

**예상 출력**

<!-- lab: expect match=exact -->
```text
[('sale', 2)]
```
