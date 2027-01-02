# House Robber · https://leetcode.com/problems/house-robber/
# 제출 코드
class Solution:
    def rob(self, nums):
        two_back = best = 0
        for x in nums:
            two_back, best = best, max(best, two_back + x)
        return best


# 로컬 검증
if __name__ == "__main__":
    s = Solution().rob
    assert s([4,6,4]) == 8
    assert s([0]) == 0
    assert s([1,10,2,3]) == 13
    print("OK 198")
