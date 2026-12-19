# Generate Parentheses · https://leetcode.com/problems/generate-parentheses/
# 제출 코드
class Solution:
    def generateParenthesis(self, n):
        path, out = [], []
        def visit(a, b):
            if b == n:
                out.append(''.join(path))
                return
            if a < n:
                path.append('(')
                visit(a+1, b)
                path.pop()
            if b < a:
                path.append(')')
                visit(a, b+1)
                path.pop()
        visit(0, 0)
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().generateParenthesis
    assert s(2) == ['(())','()()']
    assert s(1) == ['()']
    assert len(s(3)) == 5
    print("OK 22")
