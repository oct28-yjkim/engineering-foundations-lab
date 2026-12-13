# Next Permutation · https://leetcode.com/problems/next-permutation/
# 제출 코드
class Solution:
    def nextPermutation(self, nums):
        i = len(nums)-2
        while i >= 0 and nums[i] >= nums[i+1]:
            i -= 1
        if i >= 0:
            j = len(nums)-1
            while nums[j] <= nums[i]:
                j -= 1
            nums[i], nums[j] = nums[j], nums[i]
        left, right = i+1, len(nums)-1
        while left < right:
            nums[left], nums[right] = nums[right], nums[left]
            left += 1
            right -= 1


# 로컬 검증
if __name__ == "__main__":
    s = Solution().nextPermutation
    for a, b in [([1,4,3,2],[2,1,3,4]), ([2,1],[1,2]), ([1,2,2],[2,1,2])]:
        s(a)
        assert a == b
    print("OK 31")
