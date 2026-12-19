# Find All Anagrams in a String · https://leetcode.com/problems/find-all-anagrams-in-a-string/
# 제출 코드
from collections import Counter


class Solution:
    def findAnagrams(self, s, p):
        need, window = Counter(p), Counter()
        out = []
        for i, c in enumerate(s):
            window[c] += 1
            if i >= len(p):
                old = s[i - len(p)]
                window[old] -= 1
                if not window[old]:
                    del window[old]
            if window == need:
                out.append(i - len(p) + 1)
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().findAnagrams
    assert s('abac','ab') == [0,1]
    assert s('aaaa','aa') == [0,1,2]
    assert s('x','xx') == []
    print("OK 438")
