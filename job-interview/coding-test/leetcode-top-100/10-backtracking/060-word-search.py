# Word Search · https://leetcode.com/problems/word-search/
# 제출 코드
class Solution:
    def exist(self, board, word):
        m, n = len(board), len(board[0])
        def visit(i, j, k):
            if not (0 <= i < m and 0 <= j < n) or board[i][j] != word[k]:
                return False
            if k == len(word) - 1:
                return True
            board[i][j] = None
            found = any(visit(i+x, j+y, k+1) for x,y in ((1,0),(-1,0),(0,1),(0,-1)))
            board[i][j] = word[k]
            return found
        return any(visit(i,j,0) for i in range(m) for j in range(n))


# 로컬 검증
if __name__ == "__main__":
    s = Solution().exist
    b = [list('AB'),list('DC')]
    assert s(b,'ABC')
    assert not s(b,'ABA')
    assert b == [list('AB'),list('DC')]
    print("OK 79")
