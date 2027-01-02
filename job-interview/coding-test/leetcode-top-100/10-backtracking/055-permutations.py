# Permutations · https://leetcode.com/problems/permutations/
# 제출 코드
class Solution:
    def permute(self, nums):
        out = []
        def visit(i):
            if i == len(nums):
                out.append(nums.copy())
                return
            for j in range(i, len(nums)):
                nums[i], nums[j] = nums[j], nums[i]
                visit(i + 1)
                nums[i], nums[j] = nums[j], nums[i]
        visit(0)
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().permute
    a = [2,5,8]
    assert len(set(map(tuple,s(a)))) == 6
    assert a == [2,5,8]
    assert s([1]) == [[1]]
    print("OK 46")
