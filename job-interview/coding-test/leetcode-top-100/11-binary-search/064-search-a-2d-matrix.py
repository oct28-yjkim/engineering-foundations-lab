# Search a 2D Matrix · https://leetcode.com/problems/search-a-2d-matrix/
# 제출 코드
class Solution:
    def searchMatrix(self, matrix, target):
        n = len(matrix[0])
        lo, hi = 0, len(matrix) * n - 1
        while lo <= hi:
            mid = (lo + hi) // 2
            v = matrix[mid // n][mid % n]
            if v == target:
                return True
            if v < target:
                lo = mid + 1
            else:
                hi = mid - 1
        return False


# 로컬 검증
if __name__ == "__main__":
    s = Solution().searchMatrix
    a = [[1,4,7],[9,11,15]]
    assert s(a,11)
    assert not s(a,8)
    assert s([[2]],2)
    print("OK 74")
