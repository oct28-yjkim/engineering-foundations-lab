# Maximum Subarray · https://leetcode.com/problems/maximum-subarray/
# 제출 코드
class Solution:
    def maxSubArray(self, nums):
        ending = best = nums[0]
        for i in range(1, len(nums)):
            ending = max(nums[i], ending + nums[i])
            best = max(best, ending)
        return best


# 로컬 검증
if __name__ == "__main__":
    s = Solution().maxSubArray
    assert s([3,-5,4,2]) == 6
    assert s([-7,-2]) == -2
    assert s([6,-8]) == 6
    print("OK 53")
