# Longest Consecutive Sequence · https://leetcode.com/problems/longest-consecutive-sequence/
# 제출 코드
class Solution:
    def longestConsecutive(self, nums):
        pool = set(nums)
        best = 0
        for x in pool:
            if x - 1 in pool:
                continue
            end = x + 1
            while end in pool:
                end += 1
            best = max(best, end - x)
        return best


# 로컬 검증
if __name__ == "__main__":
    s = Solution().longestConsecutive
    assert s([8, 6, 6, 7, 2]) == 3
    assert s([]) == 0
    assert s([-1, 1, 0]) == 3
    print("OK 128")
