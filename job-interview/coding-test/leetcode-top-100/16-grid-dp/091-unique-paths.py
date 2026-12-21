# Unique Paths · https://leetcode.com/problems/unique-paths/
# 제출 코드
class Solution:
    def uniquePaths(self, m, n):
        row = [1] * n
        for _ in range(1,m):
            for j in range(1,n):
                row[j] += row[j-1]
        return row[-1]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().uniquePaths
    assert s(3,3) == 6
    assert s(1,7) == 1
    assert s(3,2) == 3
    print("OK 62")
