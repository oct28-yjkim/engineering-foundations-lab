# Rotate Array · https://leetcode.com/problems/rotate-array/
# 제출 코드
class Solution:
    def rotate(self, nums, k):
        def reverse(i, j):
            while i < j:
                nums[i], nums[j] = nums[j], nums[i]
                i += 1
                j -= 1

        k %= len(nums)
        reverse(0, len(nums) - 1)
        reverse(0, k - 1)
        reverse(k, len(nums) - 1)


# 로컬 검증
if __name__ == "__main__":
    s = Solution().rotate
    for arr, k, goal in [([1,2,3,4,5],2,[4,5,1,2,3]), ([1,2],3,[2,1]), ([1,2],0,[1,2])]:
        assert s(arr, k) is None
        assert arr == goal
    print("OK 189")
