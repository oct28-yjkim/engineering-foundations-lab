# Sliding Window Maximum · https://leetcode.com/problems/sliding-window-maximum/
# 제출 코드
from collections import deque


class Solution:
    def maxSlidingWindow(self, nums, k):
        q = deque()
        out = []
        for i, x in enumerate(nums):
            while q and q[0] <= i - k:
                q.popleft()
            while q and nums[q[-1]] <= x:
                q.pop()
            q.append(i)
            if i >= k - 1:
                out.append(nums[q[0]])
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().maxSlidingWindow
    assert s([5,2,4,1],2) == [5,4,4]
    assert s([3,3,1],2) == [3,3]
    assert s([-4],1) == [-4]
    print("OK 239")
