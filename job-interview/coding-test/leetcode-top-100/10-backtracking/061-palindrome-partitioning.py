# Palindrome Partitioning · https://leetcode.com/problems/palindrome-partitioning/
# 제출 코드
class Solution:
    def partition(self, s):
        n = len(s)
        pal = [[False] * n for _ in s]
        for i in range(n-1, -1, -1):
            for j in range(i, n):
                pal[i][j] = s[i] == s[j] and (j-i < 2 or pal[i+1][j-1])
        out, path = [], []
        def visit(i):
            if i == n:
                out.append(path.copy())
                return
            for j in range(i, n):
                if pal[i][j]:
                    path.append(s[i:j+1])
                    visit(j+1)
                    path.pop()
        visit(0)
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().partition
    assert s('aba') == [['a','b','a'],['aba']]
    assert s('aa') == [['a','a'],['aa']]
    assert s('b') == [['b']]
    print("OK 131")
