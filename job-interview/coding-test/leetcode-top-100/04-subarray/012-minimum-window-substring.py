# Minimum Window Substring · https://leetcode.com/problems/minimum-window-substring/
# 제출 코드
from collections import Counter


class Solution:
    def minWindow(self, s, t):
        if not t:
            return ''
        need = Counter(t)
        missing = len(t)
        left = start = 0
        size = len(s) + 1
        for right, c in enumerate(s):
            if c in need:
                missing -= need[c] > 0
                need[c] -= 1
            while not missing:
                if right - left + 1 < size:
                    start, size = left, right - left + 1
                old = s[left]
                left += 1
                if old in need:
                    need[old] += 1
                    missing += need[old] > 0
        return '' if size > len(s) else s[start:start + size]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().minWindow
    assert s('xABAC','AAB') == 'ABA'
    assert s('xABAAC','AAB') == 'ABA'
    assert s('a','aa') == ''
    assert s('abbbbca','ac') == 'ca'
    print("OK 76")
