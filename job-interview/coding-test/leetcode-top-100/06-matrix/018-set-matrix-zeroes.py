# Set Matrix Zeroes · https://leetcode.com/problems/set-matrix-zeroes/
# 제출 코드
class Solution:
    def setZeroes(self, matrix):
        m, n = len(matrix), len(matrix[0])
        top = 0 in matrix[0]
        left = any(row[0] == 0 for row in matrix)
        for i in range(1, m):
            for j in range(1, n):
                if matrix[i][j] == 0:
                    matrix[i][0] = matrix[0][j] = 0
        for i in range(1, m):
            for j in range(1, n):
                if matrix[i][0] == 0 or matrix[0][j] == 0:
                    matrix[i][j] = 0
        if top:
            for j in range(n):
                matrix[0][j] = 0
        if left:
            for row in matrix:
                row[0] = 0


# 로컬 검증
if __name__ == "__main__":
    s = Solution().setZeroes
    a = [[1,2,3],[4,0,6]]
    s(a)
    assert a == [[1,0,3],[0,0,0]]
    a = [[0,2],[3,4]]
    s(a)
    assert a == [[0,0],[0,4]]
    print("OK 73")
