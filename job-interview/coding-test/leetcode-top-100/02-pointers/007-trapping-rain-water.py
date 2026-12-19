# Trapping Rain Water · https://leetcode.com/problems/trapping-rain-water/
# 제출 코드
class Solution:
    def trap(self, height):
        i, j = 0, len(height) - 1
        left = right = water = 0
        while i <= j:
            if left <= right:
                left = max(left, height[i])
                water += left - height[i]
                i += 1
            else:
                right = max(right, height[j])
                water += right - height[j]
                j -= 1
        return water


# 로컬 검증
if __name__ == "__main__":
    s = Solution().trap
    assert s([4,1,3,0,5]) == 8
    assert s([1,2,3]) == 0
    assert s([3,0,1]) == 1
    print("OK 42")
