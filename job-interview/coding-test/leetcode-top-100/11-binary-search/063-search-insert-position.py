# Search Insert Position · https://leetcode.com/problems/search-insert-position/
# 제출 코드
class Solution:
    def searchInsert(self, nums, target):
        lo, hi = 0, len(nums)
        while lo < hi:
            mid = (lo + hi) // 2
            if nums[mid] < target:
                lo = mid + 1
            else:
                hi = mid
        return lo


# 로컬 검증
if __name__ == "__main__":
    s = Solution().searchInsert
    assert s([2,5,9],6) == 2
    assert s([2,5,9],5) == 1
    assert s([1],7) == 1
    print("OK 35")
