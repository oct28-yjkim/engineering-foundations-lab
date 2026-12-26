# Neo4j 실습

[과정 목차](../README.md) · [실습 환경](README.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 친구의 친구에서 본인과 기존 친구 제외하기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 친구의 친구에서 본인과 기존 친구 제외하기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `['d', 'e']`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

순환 경로가 있는 그래프에서 두 단계로만 연결되는 사람을 찾습니다.

```bash
python3 - <<'PY'
edges = {"a":{"b","c"}, "b":{"a","c","d"}, "c":{"d","e"}}
friends = edges["a"]
two = set().union(*(edges[x] for x in friends))
print(sorted(two - friends - {"a"}))
PY
```

<!-- lab: expect match=exact -->
```text
['d', 'e']
```

d로 가는 경로가 두 개여도 결과에 한 번만 등장합니다. 경로 수와 사람 수를 구분하세요.

[00강에서 이어서 실습하기](../lessons/00-overview-first-graph.md)
