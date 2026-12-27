# Two Sum · https://leetcode.com/problems/two-sum/
# 제출 코드
class Solution:
    def twoSum(self, nums, target):
        seen = {}
        for i, x in enumerate(nums):
            if target - x in seen:
                return [seen[target - x], i]
            seen[x] = i
        return []


# 로컬 검증
if __name__ == "__main__":
    s = Solution().twoSum
    assert s([5, 1, 5], 10) == [0, 2]
    assert s([-4, 6, 9], 5) == [0, 2]
    assert s([3, 3], 6) == [0, 1]
    assert s([3], 6) == []
    assert s([], 6) == []
    print("OK 1")
