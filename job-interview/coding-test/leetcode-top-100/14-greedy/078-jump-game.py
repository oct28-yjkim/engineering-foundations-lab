# Jump Game · https://leetcode.com/problems/jump-game/
# 제출 코드
class Solution:
    def canJump(self, nums):
        far = 0
        for i, step in enumerate(nums):
            if i > far:
                return False
            far = max(far, i + step)
        return True


# 로컬 검증
if __name__ == "__main__":
    s = Solution().canJump
    assert s([2,0,2,0,1])
    assert not s([1,0,9])
    assert s([0])
    print("OK 55")
