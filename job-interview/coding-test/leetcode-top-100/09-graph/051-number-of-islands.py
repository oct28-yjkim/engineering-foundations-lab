# Number of Islands · https://leetcode.com/problems/number-of-islands/
# 제출 코드
class Solution:
    def numIslands(self, grid):
        m, n = len(grid), len(grid[0])
        count = 0
        for i in range(m):
            for j in range(n):
                if grid[i][j] != '1':
                    continue
                count += 1
                grid[i][j] = '0'
                stack = [(i, j)]
                while stack:
                    r, c = stack.pop()
                    for x, y in ((r-1,c),(r+1,c),(r,c-1),(r,c+1)):
                        if 0 <= x < m and 0 <= y < n and grid[x][y] == '1':
                            grid[x][y] = '0'
                            stack.append((x, y))
        return count


# 로컬 검증
if __name__ == "__main__":
    s = Solution().numIslands
    assert s([list('110'),list('001')]) == 2
    assert s([list('00')]) == 0
    assert s([list('11'),list('11')]) == 1
    print("OK 200")
