# Jump Game II · https://leetcode.com/problems/jump-game-ii/
# 제출 코드
class Solution:
    def jump(self, nums):
        end = far = jumps = 0
        for i in range(len(nums)-1):
            far = max(far, i + nums[i])
            if i == end:
                end = far
                jumps += 1
        return jumps


# 로컬 검증
if __name__ == "__main__":
    s = Solution().jump
    assert s([2,3,0,1,4]) == 2
    assert s([0]) == 0
    assert s([1,1,1]) == 2
    print("OK 45")
