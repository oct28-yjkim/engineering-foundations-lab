# Rotate Image · https://leetcode.com/problems/rotate-image/
# 제출 코드
class Solution:
    def rotate(self, matrix):
        n = len(matrix)
        for i in range(n):
            for j in range(i + 1, n):
                matrix[i][j], matrix[j][i] = matrix[j][i], matrix[i][j]
        for row in matrix:
            row.reverse()


# 로컬 검증
if __name__ == "__main__":
    s = Solution().rotate
    a = [[1,2],[3,4]]
    s(a)
    assert a == [[3,1],[4,2]]
    b = [[1,2,3],[4,5,6],[7,8,9]]
    s(b)
    assert b == [[7,4,1],[8,5,2],[9,6,3]]
    print("OK 48")
