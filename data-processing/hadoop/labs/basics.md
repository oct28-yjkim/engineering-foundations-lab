# Hadoop 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 중간 집계로 전송 레코드 수 줄이기

두 입력 조각에서 단어 수를 먼저 센 뒤 결과를 합칩니다.

```bash
python3 - <<'PY'
from collections import Counter
parts = ["a a b", "a c c c"]
local = [Counter(x.split()) for x in parts]
print(sum(len(x.split()) for x in parts), sum(map(len,local)))
print(sorted(sum(local,Counter()).items()))
PY
```

<!-- lab: expect match=exact -->
```text
7 4
[('a', 3), ('b', 1), ('c', 3)]
```

각 조각의 단어를 모두 다르게 바꾸면 전송 건수가 줄지 않습니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-job.md)
