# LRU Cache에서 가장 오래된 항목 찾기

두 칸짜리 캐시에 A와 B를 넣고 A를 다시 읽었습니다. 이제 C를 넣으려면 **B**를 뺍니다. 마지막으로 사용한 지 가장 오래됐기 때문입니다.

## 문제와 조건

`get`은 값을 읽고, 없는 키에는 `-1`을 돌려줍니다. `put`은 값을 쓰거나 갱신합니다. 읽기에 성공하거나 값을 쓸 때마다 사용 순서가 바뀝니다. 용량은 양수이고 값은 0 이상의 정수입니다.

## 조회와 순서 관리

일반 목록에서 B를 찾으려면 앞에서부터 훑을 수 있습니다. 키로 바로 찾고 순서도 바꿀 수 있는 Python의 `OrderedDict`를 씁니다. 왼쪽은 가장 오래된 항목, 오른쪽은 방금 사용한 항목입니다.

| 동작 | 오래된 순서대로 |
| --- | --- |
| A, B 저장 | A, B |
| A 조회 | B, A |
| C 저장 | A, C |

## 풀이 코드

```python
from collections import OrderedDict

class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.data = OrderedDict()

    def get(self, key):
        if key not in self.data:
            return -1
        self.data.move_to_end(key)
        return self.data[key]

    def put(self, key, value):
        self.data[key] = value
        self.data.move_to_end(key)
        if len(self.data) > self.capacity:
            self.data.popitem(last=False)
```

## 시간과 공간

키 조회와 순서 변경은 평균 `O(1)`입니다. 용량이 `k`이면 저장 공간은 `O(k)`입니다.

## 반례로 확인하기

```python
cache = LRUCache(2)
cache.put("A", 1)
cache.put("B", 2)
assert cache.get("A") == 1
cache.put("C", 3)
assert cache.get("B") == -1
cache.put("A", 4)
cache.put("D", 5)
assert cache.get("C") == -1
assert cache.get("A") == 4
```

## 면접에서 한 걸음 더

순서를 관리하는 내장 도구를 쓸 수 없다면 어떻게 할까요? 해시 테이블에 각 키의 노드 위치를 저장합니다. 노드는 앞뒤 이웃을 가리키게 만들어 중간에서 빼고 맨 뒤에 붙일 때 이웃만 바꿉니다.

[LeetCode 원문](https://leetcode.com/problems/lru-cache/) · [Python OrderedDict](https://docs.python.org/3/library/collections.html#collections.OrderedDict) · [Coding Test](../README.md)
