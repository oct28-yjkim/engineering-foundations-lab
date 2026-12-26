# LiteLLM 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 두 제공자의 사용량을 같은 단위로 합산하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 두 제공자의 사용량을 같은 단위로 합산하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `0.41 cents`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

응답 두 건의 토큰 수를 비용으로 환산합니다. 예시 단가는 백만 토큰당 센트입니다.

```bash
python3 - <<'PY'
from decimal import Decimal
calls = [("a", 1200, 200), ("b", 400, 300)]
rates = {"a": (100, 300), "b": (200, 500)}
cost = 0
for model, inp, out in calls:
    ri, ro = rates[model]
    cost += inp*ri + out*ro
print(Decimal(cost) / 1000000, "cents")
PY
```

<!-- lab: expect match=exact -->
```text
0.41 cents
```

두 번째 응답의 출력 토큰을 0으로 바꿔 0.15센트가 줄어드는지 확인합니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-request.md)
