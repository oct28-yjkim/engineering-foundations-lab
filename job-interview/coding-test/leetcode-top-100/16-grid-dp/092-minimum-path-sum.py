# Minimum Path Sum · https://leetcode.com/problems/minimum-path-sum/
# 제출 코드
class Solution:
    def minPathSum(self, grid):
        dp = [float('inf')] * len(grid[0])
        dp[0] = 0
        for row in grid:
            for j, cost in enumerate(row):
                left = dp[j-1] if j else float('inf')
                dp[j] = cost + min(dp[j], left)
        return dp[-1]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().minPathSum
    assert s([[1,2,9],[4,1,1]]) == 5
    assert s([[8]]) == 8
    assert s([[1],[3],[2]]) == 6
    print("OK 64")
