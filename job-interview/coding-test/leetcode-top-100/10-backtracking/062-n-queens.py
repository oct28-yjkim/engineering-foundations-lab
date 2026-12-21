# N-Queens · https://leetcode.com/problems/n-queens/
# 제출 코드
class Solution:
    def solveNQueens(self, n):
        cols, diff, total = set(), set(), set()
        path, out = [], []
        def visit(r):
            if r == n:
                out.append(['.'*c + 'Q' + '.'*(n-1-c) for c in path])
                return
            for c in range(n):
                if c in cols or r-c in diff or r+c in total:
                    continue
                path.append(c)
                cols.add(c)
                diff.add(r-c)
                total.add(r+c)
                visit(r+1)
                total.remove(r+c)
                diff.remove(r-c)
                cols.remove(c)
                path.pop()
        visit(0)
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().solveNQueens
    assert s(1) == [['Q']]
    assert s(3) == []
    assert len(s(4)) == 2
    assert ['.Q..','...Q','Q...','..Q.'] in s(4)
    print("OK 51")
