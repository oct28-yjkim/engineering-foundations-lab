# Majority Element · https://leetcode.com/problems/majority-element/
# 제출 코드
class Solution:
    def majorityElement(self, nums):
        votes = 0
        for x in nums:
            if votes == 0:
                candidate = x
            votes += 1 if candidate == x else -1
        return candidate


# 로컬 검증
if __name__ == "__main__":
    s = Solution().majorityElement
    assert s([5,2,2,5,5]) == 5
    assert s([-1]) == -1
    assert s([1,2,1]) == 1
    print("OK 169")
