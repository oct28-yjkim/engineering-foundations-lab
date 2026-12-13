# BFS와 DFS 중 무엇을 고를까?

A에서 D로 가는 길이 두 개입니다. B를 거치면 세 번, C를 거치면 두 번 이동합니다. 한 번 이동하는 비용이 같을 때 최소 이동 횟수를 구해 봅니다.

**그림 4-1. 논리 구조: A에서 D로 이어지는 두 경로**

```mermaid
flowchart LR
    A["A"] --> B["B"] --> E["E"] --> D["D"]
    A --> C["C"] --> D
```

## 탐색 순서가 중요한 이유

- **너비 우선 탐색(BFS)**은 한 번에 갈 수 있는 곳부터 확인합니다. D를 처음 찾았을 때 이동 횟수가 가장 적습니다.
- **깊이 우선 탐색(DFS)**은 한 갈래를 끝까지 따라갑니다. B부터 따라가면 더 긴 길을 먼저 찾을 수 있습니다. 도달할 수 있는지만 물을 때는 이 방법도 충분합니다.

## 풀이 코드

먼저 넣은 곳을 먼저 꺼내는 큐로 BFS를 구현합니다. 출발점과 목적지가 같으면 0을, 갈 수 없으면 -1을 반환합니다.

```python
from collections import deque

def distance(graph, start, goal):
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        here, steps = queue.popleft()
        if here == goal:
            return steps
        for nxt in graph.get(here, []):
            if nxt not in seen:
                seen.add(nxt)
                queue.append((nxt, steps + 1))
    return -1
```

## 시간과 공간

큐에 넣을 때 방문을 표시하면 같은 지점을 두 번 넣지 않습니다. 지점이 V개, 연결이 E개인 인접 리스트에서 시간은 `O(V + E)`, 추가 공간은 `O(V)`입니다.

## 반례로 확인하기

```python
graph = {"A": ["B", "C"], "B": ["E"], "C": ["D"], "E": ["D"]}
assert distance(graph, "A", "D") == 2
assert distance(graph, "A", "A") == 0
assert distance({"A": ["B"], "B": ["A"]}, "A", "D") == -1
```

## 면접에서 한 걸음 더

각 구간의 이동 시간이 다르면 어떻게 할까요? 두 번 이동하는 경로가 더 오래 걸릴 수도 있습니다. 모든 구간의 비용이 0 이상이면 누적 비용이 작은 곳부터 꺼내는 다익스트라 알고리즘을 고려합니다.

[기존 격자 탐색 풀이](../cording-test/hackerrank/interview-prepration-kit/castle-on-the-grid.py) · [Python deque](https://docs.python.org/3/library/collections.html#collections.deque) · [Coding Test](../README.md)
