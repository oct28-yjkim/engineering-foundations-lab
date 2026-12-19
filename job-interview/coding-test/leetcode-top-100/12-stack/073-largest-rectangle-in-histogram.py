# Largest Rectangle in Histogram · https://leetcode.com/problems/largest-rectangle-in-histogram/
# 제출 코드
class Solution:
    def largestRectangleArea(self, heights):
        stack = []
        best = 0
        for i in range(len(heights) + 1):
            h = heights[i] if i < len(heights) else 0
            start = i
            while stack and stack[-1][1] > h:
                start, old = stack.pop()
                best = max(best, old * (i - start))
            if not stack or stack[-1][1] < h:
                stack.append((start, h))
        return best


# 로컬 검증
if __name__ == "__main__":
    s = Solution().largestRectangleArea
    assert s([3,2,4]) == 6
    assert s([2,2,2]) == 6
    assert s([1,2,3]) == 4
    assert s([0]) == 0
    print("OK 84")
