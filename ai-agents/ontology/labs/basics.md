# 온톨로지 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 직접 관계에서 상위 분류 찾기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 직접 관계에서 상위 분류 찾기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `['computer', 'device', 'mobile']`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

하나의 항목이 여러 경로로 같은 상위 분류에 닿을 때 결과가 중복되는지 확인합니다.

```bash
python3 - <<'PY'
parents = {"laptop": ["computer", "mobile"], "mobile": ["device"], "computer": ["device"]}
pending, seen = ["laptop"], set()
while pending:
    current = pending.pop()
    if current in seen:
        continue
    seen.add(current)
    pending.extend(parents.get(current, []))
print(sorted(seen - {"laptop"}))
PY
```

<!-- lab: expect match=exact -->
```text
['computer', 'device', 'mobile']
```

device에서 computer로 돌아가는 간선을 추가하세요. 방문 기록이 있어 순환해도 끝납니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-graph.md)
