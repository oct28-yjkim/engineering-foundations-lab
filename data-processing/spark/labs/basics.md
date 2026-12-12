# Spark 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 키가 한 파티션에 몰리는 경우 재현하기

정수 키를 나머지 연산으로 4개 파티션에 배정합니다. 두 번째 실행에서는 반복 키를 분할합니다.

```bash
python3 - <<'PY'
from collections import Counter
keys = [0]*8 + [1,2,3]
for salt in (False,True):
    counts = Counter((k + (i%4 if salt and k==0 else 0)) % 4 for i,k in enumerate(keys))
    print([counts[i] for i in range(4)])
PY
```

<!-- lab: expect match=exact -->
```text
[8, 1, 1, 1]
[2, 3, 3, 3]
```

중간 집계 후 원래 키로 다시 합쳐야 합니다. 실제 Spark 파티셔너와 같은 해시를 가정하지 않습니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-job.md)
