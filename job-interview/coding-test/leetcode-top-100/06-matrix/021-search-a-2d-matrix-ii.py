# Search a 2D Matrix II · https://leetcode.com/problems/search-a-2d-matrix-ii/
# 제출 코드
class Solution:
    def searchMatrix(self, matrix, target):
        i, j = 0, len(matrix[0]) - 1
        while i < len(matrix) and j >= 0:
            value = matrix[i][j]
            if value == target:
                return True
            if value > target:
                j -= 1
            else:
                i += 1
        return False


# 로컬 검증
if __name__ == "__main__":
    s = Solution().searchMatrix
    a = [[1,5,8],[2,6,9]]
    assert s(a,6)
    assert not s(a,4)
    assert s([[3]],3)
    print("OK 240")
