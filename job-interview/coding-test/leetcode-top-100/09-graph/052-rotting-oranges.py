# Rotting Oranges · https://leetcode.com/problems/rotting-oranges/
# 제출 코드
from collections import deque


class Solution:
    def orangesRotting(self, grid):
        q = deque()
        fresh = minutes = 0
        for r, row in enumerate(grid):
            for c, x in enumerate(row):
                if x == 2:
                    q.append((r, c, 0))
                fresh += x == 1
        while q:
            r, c, minutes = q.popleft()
            for i, j in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                if 0 <= i < len(grid) and 0 <= j < len(grid[0]) and grid[i][j] == 1:
                    grid[i][j] = 2
                    fresh -= 1
                    q.append((i, j, minutes + 1))
        return -1 if fresh else minutes


# 로컬 검증
if __name__ == "__main__":
    s = Solution().orangesRotting
    assert s([[2,1,1,1,2]]) == 2
    assert s([[2,0,1]]) == -1
    assert s([[0,2]]) == 0
    print("OK 994")
