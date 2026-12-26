# ML 시스템 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-readme"></a>

## 입력 분포가 이동한 구간 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 입력 분포가 이동한 구간 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `[0.5, 0.25, 0.25] [0.25, 0.25, 0.5]`부터 마지막 줄 `TV 0.25`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

같은 경계값으로 두 시기의 입력을 세 구간에 배치합니다.

```bash
python3 - <<'PY'
from bisect import bisect_right
from collections import Counter
def hist(xs):
    counts = Counter(bisect_right([10, 20], x) for x in xs)
    return [counts[i]/len(xs) for i in range(3)]
a, b = hist([3,7,13,26]), hist([3,15,23,26])
print(a, b)
print("TV", sum(abs(x-y) for x,y in zip(a,b))/2)
PY
```

<!-- lab: expect match=exact -->
```text
[0.5, 0.25, 0.25] [0.25, 0.25, 0.5]
TV 0.25
```

두 시기의 값 순서만 섞으면 거리는 그대로여야 합니다. 이동을 확인한 다음 구간별 성능을 따로 비교하세요.

[강의에서 이어서 실습하기](README.md)
