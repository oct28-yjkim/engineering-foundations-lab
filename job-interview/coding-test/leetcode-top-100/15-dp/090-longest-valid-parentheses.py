# Longest Valid Parentheses · https://leetcode.com/problems/longest-valid-parentheses/
# 제출 코드
class Solution:
    def longestValidParentheses(self, s):
        stack = [-1]
        best = 0
        for i, c in enumerate(s):
            if c == '(':
                stack.append(i)
            else:
                stack.pop()
                if not stack:
                    stack.append(i)
                else:
                    best = max(best, i - stack[-1])
        return best


# 로컬 검증
if __name__ == "__main__":
    s = Solution().longestValidParentheses
    assert s(')()()') == 4
    assert s('(()') == 2
    assert s('') == 0
    assert s('()(())') == 6
    print("OK 32")
