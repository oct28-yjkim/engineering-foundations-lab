# LRU Cache · https://leetcode.com/problems/lru-cache/
# 제출 코드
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


# 로컬 검증
if __name__ == "__main__":
    c = LRUCache(2)
    c.put(1,10)
    c.put(2,20)
    assert c.get(1) == 10
    c.put(3,30)
    assert c.get(2) == -1
    c.put(1,11)
    c.put(4,40)
    assert c.get(1) == 11 and c.get(3) == -1
    print("OK 146")
