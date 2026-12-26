# IaC 공통 실습

[과정 목차](README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-readme"></a>

## 의존하는 리소스를 먼저 준비하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 의존하는 리소스를 먼저 준비하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `['net', 'db', 'app']`부터 마지막 줄 `cycle`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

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
