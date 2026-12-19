# Partition Equal Subset Sum · https://leetcode.com/problems/partition-equal-subset-sum/
# 제출 코드
class Solution:
    def canPartition(self, nums):
        total = sum(nums)
        if total % 2:
            return False
        target = total // 2
        ok = [True] + [False] * target
        for x in nums:
            for j in range(target, x-1, -1):
                ok[j] = ok[j] or ok[j-x]
        return ok[target]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().canPartition
    assert s([1,2,3,6])
    assert not s([1,2,5])
    assert not s([1,2])
    print("OK 416")
