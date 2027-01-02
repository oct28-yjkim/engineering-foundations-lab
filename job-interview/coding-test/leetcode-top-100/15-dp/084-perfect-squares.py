# Perfect Squares · https://leetcode.com/problems/perfect-squares/
# 제출 코드
from math import isqrt


class Solution:
    def numSquares(self, n):
        dp = [0] + [n] * n
        for x in range(1, n+1):
            for root in range(1, isqrt(x)+1):
                dp[x] = min(dp[x], dp[x-root*root] + 1)
        return dp[n]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().numSquares
    assert s(12) == 3
    assert s(16) == 1
    assert s(13) == 2
    print("OK 279")
