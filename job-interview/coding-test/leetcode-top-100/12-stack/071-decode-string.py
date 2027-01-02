# Decode String · https://leetcode.com/problems/decode-string/
# 제출 코드
class Solution:
    def decodeString(self, s):
        stack, parts = [], []
        count = 0
        for c in s:
            if c.isdigit():
                count = 10 * count + int(c)
            elif c == '[':
                stack.append((parts, count))
                parts, count = [], 0
            elif c == ']':
                group = ''.join(parts)
                parts, times = stack.pop()
                parts.append(group * times)
            else:
                parts.append(c)
        return ''.join(parts)


# 로컬 검증
if __name__ == "__main__":
    s = Solution().decodeString
    assert s('2[a3[b]]') == 'abbbabbb'
    assert s('12[x]') == 'x'*12
    assert s('ab2[z]c') == 'abzzc'
    print("OK 394")
