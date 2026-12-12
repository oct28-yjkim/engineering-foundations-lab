# IaC 공통 실습

[과정 목차](README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-readme"></a>

## 의존하는 리소스를 먼저 준비하기

표준 라이브러리의 위상 정렬로 생성 순서를 구하고 순환 의존성을 검출합니다.

```bash
python3 - <<'PY'
from graphlib import TopologicalSorter, CycleError
deps = {"app":["db"],"db":["net"]}
print(list(TopologicalSorter(deps).static_order()))
deps["net"] = ["app"]
try:
    list(TopologicalSorter(deps).static_order())
except CycleError:
    print("cycle")
PY
```

<!-- lab: expect match=exact -->
```text
['net', 'db', 'app']
cycle
```

net이 app의 출력을 참조하지 않도록 입력을 분리한 뒤 순서를 다시 확인합니다.

[강의에서 이어서 실습하기](README.md)
