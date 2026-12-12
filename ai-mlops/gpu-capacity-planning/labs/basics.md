# GPU 용량 계획 실습

[과정 목차](../README.md) · [실습 환경](../README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 피크와 예비 용량을 반영해 GPU 수 정하기

GPU당 초당 20건을 처리하고 운영 목표 사용률을 75%로 잡습니다. 한 장이 빠져도 버틸 수 있게 계산합니다.

```bash
python3 - <<'PY'
from math import ceil
for peak in (30, 31, 60):
    serving = ceil(peak/(20*.75))
    print(peak, serving, serving+1)
PY
```

<!-- lab: expect match=exact -->
```text
30 2 3
31 3 4
60 4 5
```

30에서 31로 늘 때 필요한 장수가 바뀝니다. 목표 사용률을 80%로 바꾸고 다시 계산하세요.

[00강에서 이어서 실습하기](../lessons/00-overview.md)
