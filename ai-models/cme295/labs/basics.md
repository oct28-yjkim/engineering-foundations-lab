# CME295 트랜스포머·LLM 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 미래 토큰을 가리는 어텐션 계산

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 미래 토큰을 가리는 어텐션 계산

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `[0.269, 0.731, 0]`부터 마지막 줄 `[0.007, 0.018, 0.976]`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

점수에서 최댓값을 뺀 뒤 현재 위치까지의 확률만 정규화합니다.

```bash
python3 - <<'PY'
from math import exp
scores = [0, 1, 5]
for pos in (1,2):
    row = scores[:pos+1]
    weights = [exp(x-max(row)) for x in row]
    print([round(w/sum(weights),3) for w in weights]+[0]*(2-pos))
PY
```

<!-- lab: expect match=exact -->
```text
[0.269, 0.731, 0]
[0.007, 0.018, 0.976]
```

마지막 점수를 50으로 키워도 첫 출력이 변하지 않아야 합니다.

[01강에서 이어서 실습하기](../lessons/01-transformers.md)
