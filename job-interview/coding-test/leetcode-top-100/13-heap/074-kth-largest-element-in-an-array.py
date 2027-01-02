# Kth Largest Element in an Array · https://leetcode.com/problems/kth-largest-element-in-an-array/
# 제출 코드
from heapq import heappush, heapreplace


class Solution:
    def findKthLargest(self, nums, k):
        heap = []
        for x in nums:
            if len(heap) < k:
                heappush(heap, x)
            elif x > heap[0]:
                heapreplace(heap, x)
        return heap[0]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().findKthLargest
    assert s([4,9,9,1],2) == 9
    assert s([-7,-2],2) == -7
    assert s([3],1) == 3
    print("OK 215")
