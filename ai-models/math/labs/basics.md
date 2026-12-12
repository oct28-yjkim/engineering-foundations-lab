# ML·DL·LLM을 위한 수학 보충 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 벡터의 크기와 방향 분리하기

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
