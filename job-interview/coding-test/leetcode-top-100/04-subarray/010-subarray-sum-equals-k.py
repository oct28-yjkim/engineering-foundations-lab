# Subarray Sum Equals K · https://leetcode.com/problems/subarray-sum-equals-k/
# 제출 코드
class Solution:
    def subarraySum(self, nums, k):
        counts = {0: 1}
        total = answer = 0
        for x in nums:
            total += x
            answer += counts.get(total - k, 0)
            counts[total] = counts.get(total, 0) + 1
        return answer


# 로컬 검증
if __name__ == "__main__":
    s = Solution().subarraySum
    assert s([2,-2,2],2) == 3
    assert s([0,0],0) == 3
    assert s([-1,1],3) == 0
    print("OK 560")
