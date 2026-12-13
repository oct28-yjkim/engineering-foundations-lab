# Find Minimum in Rotated Sorted Array · https://leetcode.com/problems/find-minimum-in-rotated-sorted-array/
# 제출 코드
class Solution:
    def findMin(self, nums):
        lo, hi = 0, len(nums) - 1
        while lo < hi:
            mid = (lo + hi) // 2
            if nums[mid] > nums[hi]:
                lo = mid + 1
            else:
                hi = mid
        return nums[lo]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().findMin
    assert s([7,9,2,4,5]) == 2
    assert s([1,2,3]) == 1
    assert s([4]) == 4
    print("OK 153")
