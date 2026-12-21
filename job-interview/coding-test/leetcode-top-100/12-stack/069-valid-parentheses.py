# Valid Parentheses · https://leetcode.com/problems/valid-parentheses/
# 제출 코드
class Solution:
    def isValid(self, s):
        pairs = {'(': ')', '[': ']', '{': '}'}
        stack = []
        for c in s:
            if c in pairs:
                stack.append(pairs[c])
            elif not stack or stack.pop() != c:
                return False
        return not stack


# 로컬 검증
if __name__ == "__main__":
    s = Solution().isValid
    assert s('[()]')
    assert not s('([)]')
    assert not s(']')
    assert not s('((')
    print("OK 20")
