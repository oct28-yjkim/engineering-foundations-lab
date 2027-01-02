# Longest Increasing Subsequence · https://leetcode.com/problems/longest-increasing-subsequence/
# 제출 코드
from bisect import bisect_left


class Solution:
    def lengthOfLIS(self, nums):
        tails = []
        for x in nums:
            i = bisect_left(tails, x)
            if i == len(tails):
                tails.append(x)
            else:
                tails[i] = x
        return len(tails)


# 로컬 검증
if __name__ == "__main__":
    s = Solution().lengthOfLIS
    assert s([4,7,2,5,6]) == 3
    assert s([2,2,2]) == 1
    assert s([5,4,3]) == 1
    print("OK 300")
