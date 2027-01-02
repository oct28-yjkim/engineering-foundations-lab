# Container With Most Water · https://leetcode.com/problems/container-with-most-water/
# 제출 코드
class Solution:
    def maxArea(self, height):
        left, right = 0, len(height) - 1
        best = 0
        while left < right:
            area = (right - left) * min(height[left], height[right])
            best = max(best, area)
            if height[left] <= height[right]:
                left += 1
            else:
                right -= 1
        return best


# 로컬 검증
if __name__ == "__main__":
    s = Solution().maxArea
    assert s([2,6,1,5]) == 10
    assert s([5,5]) == 5
    assert s([0,2,0]) == 0
    print("OK 11")
