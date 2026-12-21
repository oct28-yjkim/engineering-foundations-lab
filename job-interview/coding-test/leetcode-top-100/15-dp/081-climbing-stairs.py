# Climbing Stairs · https://leetcode.com/problems/climbing-stairs/
# 제출 코드
class Solution:
    def climbStairs(self, n):
        prev, cur = 1, 1
        for _ in range(2, n+1):
            prev, cur = cur, prev + cur
        return cur


# 로컬 검증
if __name__ == "__main__":
    s = Solution().climbStairs
    assert s(1) == 1
    assert s(2) == 2
    assert s(4) == 5
    print("OK 70")
