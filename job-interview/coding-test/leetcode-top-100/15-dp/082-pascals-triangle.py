# Pascal's Triangle · https://leetcode.com/problems/pascals-triangle/
# 제출 코드
class Solution:
    def generate(self, numRows):
        rows = []
        for i in range(numRows):
            row = [1] * (i+1)
            for j in range(1, i):
                row[j] = rows[-1][j-1] + rows[-1][j]
            rows.append(row)
        return rows


# 로컬 검증
if __name__ == "__main__":
    s = Solution().generate
    assert s(1) == [[1]]
    assert s(4)[-1] == [1,3,3,1]
    assert sum(s(6)[-1]) == 32
    print("OK 118")
