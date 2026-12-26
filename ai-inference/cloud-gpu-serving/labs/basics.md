# 클라우드 GPU 서빙 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 한 번에 받을 수 있는 요청 수

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 한 번에 받을 수 있는 요청 수

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `512 16`부터 마지막 줄 `1024 8`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

GPU 한 장의 메모리에서 가중치와 여유분을 뺀 뒤 요청당 캐시 예산으로 나눕니다. 단위는 MiB입니다.

```bash
python3 - <<'PY'
total, weights, reserve = 24576, 14336, 2048
for cache in (512, 1024):
    print(cache, max(0, total - weights - reserve) // cache)
PY
```

<!-- lab: expect match=exact -->
```text
512 16
1024 8
```

출력은 메모리 기준 상한입니다. 실제 수용량을 정할 때는 서빙 지연도 확인합니다.

[00강에서 이어서 실습하기](../lessons/00-overview.md)

<a id="local-01"></a>

## GPU 요청을 받을 노드 골라내기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** GPU 요청을 받을 노드 골라내기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `1 ['c']`부터 마지막 줄 `2 []`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

노드별 할당 가능 수와 이미 요청된 수를 비교합니다. 준비되지 않은 노드는 후보에서 제외합니다.

```bash
python3 - <<'PY'
nodes = [("a", True, 1, 1), ("b", False, 4, 0), ("c", True, 2, 1)]
for demand in (1, 2):
    print(demand, [n for n, ready, total, busy in nodes if ready and total-busy >= demand])
PY
```

<!-- lab: expect match=exact -->
```text
1 ['c']
2 []
```

b를 준비 상태로 바꾸고 다시 실행합니다. 실제 클러스터에서는 taint와 노드 선택 조건도 봅니다.

[01강에서 이어서 실습하기](../lessons/01-eks-gpu-nodes.md)

<a id="local-03"></a>

## 접두사 재사용과 대기 시간 비교

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 접두사 재사용과 대기 시간 비교

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 2줄과 순서대로 대조하세요. 첫 줄 `cached 50`부터 마지막 줄 `new 200`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

같은 요청을 두 워커에 보낼 때 미리 계산해야 할 토큰 수와 큐 대기를 더합니다. 토큰당 2ms로 가정합니다.

```bash
python3 - <<'PY'
tokens = 100
for wait in (10, 180):
    latency = {"cached": wait + (tokens - 80) * 2, "new": tokens * 2}
    best = min(latency, key=latency.get)
    print(best, latency[best])
PY
```

<!-- lab: expect match=exact -->
```text
cached 50
new 200
```

대기 160ms에서 예상 시간이 같아집니다. 이 경계가 입력 길이에 따라 어떻게 달라지는지 확인하세요.

[03강에서 이어서 실습하기](../lessons/03-dynamo-kv-routing.md)
