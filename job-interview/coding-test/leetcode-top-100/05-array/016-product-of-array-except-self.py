# Product of Array Except Self · https://leetcode.com/problems/product-of-array-except-self/
# 제출 코드
class Solution:
    def productExceptSelf(self, nums):
        out = [1] * len(nums)
        prefix = 1
        for i, x in enumerate(nums):
            out[i] = prefix
            prefix *= x
        suffix = 1
        for i in range(len(nums) - 1, -1, -1):
            out[i] *= suffix
            suffix *= nums[i]
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().productExceptSelf
    assert s([2,0,4]) == [0,8,0]
    assert s([0,1,0]) == [0,0,0]
    assert s([-2,3,4]) == [12,-8,-6]
    print("OK 238")
