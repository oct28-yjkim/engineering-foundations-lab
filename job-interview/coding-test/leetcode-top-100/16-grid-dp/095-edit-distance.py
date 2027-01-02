# Edit Distance · https://leetcode.com/problems/edit-distance/
# 제출 코드
class Solution:
    def minDistance(self, word1, word2):
        prev = list(range(len(word2)+1))
        for i, a in enumerate(word1, 1):
            row = [i]
            for j, b in enumerate(word2, 1):
                row.append(min(prev[j]+1, row[-1]+1, prev[j-1]+(a != b)))
            prev = row
        return prev[-1]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().minDistance
    assert s('cat','cut') == 1
    assert s('','book') == 4
    assert s('kitten','sitting') == 3
    assert s('ok','ok') == 0
    print("OK 72")
