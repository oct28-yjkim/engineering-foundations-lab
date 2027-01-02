# First Missing Positive · https://leetcode.com/problems/first-missing-positive/
# 제출 코드
class Solution:
    def firstMissingPositive(self, nums):
        n = len(nums)
        for i in range(n):
            while 1 <= nums[i] <= n:
                j = nums[i] - 1
                if nums[j] == nums[i]:
                    break
                nums[i], nums[j] = nums[j], nums[i]
        for i, x in enumerate(nums, 1):
            if x != i:
                return i
        return n + 1


# 로컬 검증
if __name__ == "__main__":
    s = Solution().firstMissingPositive
    assert s([3,1,-2]) == 2
    assert s([1,1]) == 2
    assert s([2,1,3]) == 4
    print("OK 41")
