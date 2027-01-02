# Subsets · https://leetcode.com/problems/subsets/
# 제출 코드
class Solution:
    def subsets(self, nums):
        out = [[]]
        for x in nums:
            additions = [part + [x] for part in out]
            out.extend(additions)
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().subsets
    assert s([2,5]) == [[],[2],[5],[2,5]]
    assert s([0]) == [[],[0]]
    assert len(s([1,2,3])) == 8
    print("OK 78")
