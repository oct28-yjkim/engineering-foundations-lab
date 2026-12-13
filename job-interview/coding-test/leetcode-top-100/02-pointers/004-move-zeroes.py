# Move Zeroes · https://leetcode.com/problems/move-zeroes/
# 제출 코드
class Solution:
    def moveZeroes(self, nums):
        write = 0
        for i, value in enumerate(nums):
            if value:
                nums[write], nums[i] = value, nums[write]
                write += 1


# 로컬 검증
if __name__ == "__main__":
    s = Solution().moveZeroes
    for before, after in [([0,4,0,2], [4,2,0,0]), ([0], [0]), ([-1,0,0,3], [-1,3,0,0])]:
        assert s(before) is None
        assert before == after
    print("OK 283")
