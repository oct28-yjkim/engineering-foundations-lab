# Spiral Matrix · https://leetcode.com/problems/spiral-matrix/
# 제출 코드
class Solution:
    def spiralOrder(self, matrix):
        top, bottom = 0, len(matrix) - 1
        left, right = 0, len(matrix[0]) - 1
        out = []
        while top <= bottom and left <= right:
            for j in range(left, right + 1):
                out.append(matrix[top][j])
            top += 1
            for i in range(top, bottom + 1):
                out.append(matrix[i][right])
            right -= 1
            if top <= bottom:
                for j in range(right, left - 1, -1):
                    out.append(matrix[bottom][j])
                bottom -= 1
            if left <= right:
                for i in range(bottom, top - 1, -1):
                    out.append(matrix[i][left])
                left += 1
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().spiralOrder
    assert s([[1,2,3],[4,5,6]]) == [1,2,3,6,5,4]
    assert s([[1],[2]]) == [1,2]
    assert s([[1,2]]) == [1,2]
    print("OK 54")
