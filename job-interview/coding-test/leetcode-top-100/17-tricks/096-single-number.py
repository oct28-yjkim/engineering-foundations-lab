# Single Number · https://leetcode.com/problems/single-number/
# 제출 코드
class Solution:
    def singleNumber(self, nums):
        answer = 0
        for x in nums:
            answer ^= x
        return answer


# 로컬 검증
if __name__ == "__main__":
    s = Solution().singleNumber
    assert s([6,2,6]) == 2
    assert s([-1,2,2]) == -1
    assert s([0]) == 0
    print("OK 136")
