# Top K Frequent Elements · https://leetcode.com/problems/top-k-frequent-elements/
# 제출 코드
from collections import Counter


class Solution:
    def topKFrequent(self, nums, k):
        buckets = [[] for _ in range(len(nums) + 1)]
        for x, count in Counter(nums).items():
            buckets[count].append(x)
        out = []
        for group in reversed(buckets):
            for x in group:
                out.append(x)
                if len(out) == k:
                    return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().topKFrequent
    assert set(s([4,4,8,8,8,2],2)) == {4,8}
    assert set(s([2,3],2)) == {2,3}
    assert s([-5],1) == [-5]
    print("OK 347")
