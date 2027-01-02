# Longest Palindromic Substring · https://leetcode.com/problems/longest-palindromic-substring/
# 제출 코드
class Solution:
    def longestPalindrome(self, s):
        start = size = 0
        for i in range(len(s)):
            for j in (i, i+1):
                left, right = i, j
                while left >= 0 and right < len(s) and s[left] == s[right]:
                    left -= 1
                    right += 1
                if right - left - 1 > size:
                    start, size = left + 1, right - left - 1
        return s[start:start+size]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().longestPalindrome
    assert s('cabbad') == 'abba'
    assert s('abac') == 'aba'
    assert s('q') == 'q'
    print("OK 5")
