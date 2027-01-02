# Longest Substring Without Repeating Characters · https://leetcode.com/problems/longest-substring-without-repeating-characters/
# 제출 코드
class Solution:
    def lengthOfLongestSubstring(self, s):
        last = {}
        left = best = 0
        for i, ch in enumerate(s):
            left = max(left, last.get(ch, -1) + 1)
            last[ch] = i
            best = max(best, i - left + 1)
        return best


# 로컬 검증
if __name__ == "__main__":
    s = Solution().lengthOfLongestSubstring
    assert s('abba') == 2
    assert s('') == 0
    assert s('abcad') == 4
    print("OK 3")
