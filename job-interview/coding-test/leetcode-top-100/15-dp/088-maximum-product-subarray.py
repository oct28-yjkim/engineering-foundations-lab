# Maximum Product Subarray · https://leetcode.com/problems/maximum-product-subarray/
# 제출 코드
class Solution:
    def maxProduct(self, nums):
        lo = hi = best = nums[0]
        for i in range(1, len(nums)):
            x = nums[i]
            choices = (x, x*lo, x*hi)
            lo, hi = min(choices), max(choices)
            best = max(best, hi)
        return best


# 로컬 검증
if __name__ == "__main__":
    s = Solution().maxProduct
    assert s([-2,3,-4]) == 24
    assert s([-2,0,-1]) == 0
    assert s([-7]) == -7
    print("OK 152")
