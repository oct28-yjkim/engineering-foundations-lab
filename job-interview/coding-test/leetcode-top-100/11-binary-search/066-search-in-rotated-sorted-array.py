# Search in Rotated Sorted Array · https://leetcode.com/problems/search-in-rotated-sorted-array/
# 제출 코드
class Solution:
    def search(self, nums, target):
        lo, hi = 0, len(nums) - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            x = nums[mid]
            if x == target:
                return mid
            if nums[lo] <= x:
                go_left = nums[lo] <= target < x
            else:
                go_left = not (x < target <= nums[hi])
            if go_left:
                hi = mid - 1
            else:
                lo = mid + 1
        return -1


# 로컬 검증
if __name__ == "__main__":
    s = Solution().search
    assert s([6,8,1,3,5],8) == 1
    assert s([2,1],1) == 1
    assert s([1],3) == -1
    print("OK 33")
