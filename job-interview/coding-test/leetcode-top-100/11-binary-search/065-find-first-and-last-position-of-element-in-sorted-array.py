# Find First and Last Position of Element in Sorted Array · https://leetcode.com/problems/find-first-and-last-position-of-element-in-sorted-array/
# 제출 코드
from bisect import bisect_left, bisect_right


class Solution:
    def searchRange(self, nums, target):
        start = bisect_left(nums, target)
        if start == len(nums) or nums[start] != target:
            return [-1, -1]
        return [start, bisect_right(nums, target) - 1]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().searchRange
    assert s([1,4,4,4,8],4) == [1,3]
    assert s([],1) == [-1,-1]
    assert s([2,2],3) == [-1,-1]
    print("OK 34")
