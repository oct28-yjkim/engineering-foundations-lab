# Sort Colors · https://leetcode.com/problems/sort-colors/
# 제출 코드
class Solution:
    def sortColors(self, nums):
        low = i = 0
        high = len(nums)-1
        while i <= high:
            if nums[i] == 2:
                nums[i], nums[high] = nums[high], nums[i]
                high -= 1
            else:
                if nums[i] == 0:
                    nums[i], nums[low] = nums[low], nums[i]
                    low += 1
                i += 1


# 로컬 검증
if __name__ == "__main__":
    s = Solution().sortColors
    for a in [[2,1,0],[1,2,0],[2,0,2,1,1],[2]]:
        expected = sorted(a)
        assert s(a) is None
        assert a == expected
    print("OK 75")
