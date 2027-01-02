# Word Break · https://leetcode.com/problems/word-break/
# 제출 코드
class Solution:
    def wordBreak(self, s, wordDict):
        ok = [False] * (len(s)+1)
        ok[0] = True
        for i in range(len(s)):
            if not ok[i]:
                continue
            for word in wordDict:
                if s.startswith(word, i):
                    ok[i+len(word)] = True
        return ok[-1]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().wordBreak
    assert s('cars',['car','ca','rs'])
    assert s('abab',['ab'])
    assert not s('cars',['car','r'])
    print("OK 139")
