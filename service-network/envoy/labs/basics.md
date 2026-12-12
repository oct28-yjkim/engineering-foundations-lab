# Envoy 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-01"></a>

## 분배에서 비정상 백엔드 제외하기

정상인 대상 목록으로 라운드 로빈 순서를 만듭니다.

```bash
python3 - <<'PY'
from itertools import cycle, islice
for blocked in [set(),{"b"}]:
    targets = [x for x in "abc" if x not in blocked]
    print(" ".join(islice(cycle(targets),6)))
PY
```

<!-- lab: expect match=exact -->
```text
a b c a b c
a c a c a c
```

다시 b를 포함하면 분배 대상이 세 개로 늘어납니다. 실제 동시 연결에서는 이 순서를 고정값으로 기대하지 않습니다.

[01강에서 이어서 실습하기](../lessons/01-static-proxy.md)
