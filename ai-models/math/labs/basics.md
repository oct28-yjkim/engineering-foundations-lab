# ML·DL·LLM을 위한 수학 보충 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 벡터의 크기와 방향 분리하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 벡터의 크기와 방향 분리하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `25 1.0`부터 마지막 줄 `0 0.0`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

한 벡터를 두 배로 늘리고 내적과 코사인 유사도를 비교합니다.

```bash
python3 - <<'PY'
from math import hypot
a = [3,4]
for b in ([3,4],[6,8],[-4,3]):
    dot = sum(x*y for x,y in zip(a,b))
    print(dot, dot/(hypot(*a)*hypot(*b)))
PY
```

<!-- lab: expect match=exact -->
```text
25 1.0
50 1.0
0 0.0
```

마지막 벡터를 반대 방향인 [-3,-4]로 바꾸면 유사도 부호가 달라집니다.

[01강에서 이어서 실습하기](../lessons/01-vectors-matrices.md)
