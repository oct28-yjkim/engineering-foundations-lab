# Longest Common Subsequence · https://leetcode.com/problems/longest-common-subsequence/
# 제출 코드
class Solution:
    def longestCommonSubsequence(self, text1, text2):
        dp = [0] * (len(text2)+1)
        for a in text1:
            diag = 0
            for j, b in enumerate(text2, 1):
                above = dp[j]
                dp[j] = diag+1 if a == b else max(above, dp[j-1])
                diag = above
        return dp[-1]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().longestCommonSubsequence
    assert s('axbyc','abc') == 3
    assert s('abc','cba') == 1
    assert s('xx','ab') == 0
    print("OK 1143")
