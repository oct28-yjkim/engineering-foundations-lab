# Partition Labels · https://leetcode.com/problems/partition-labels/
# 제출 코드
class Solution:
    def partitionLabels(self, s):
        last = {c: i for i, c in enumerate(s)}
        start = end = 0
        out = []
        for i, c in enumerate(s):
            end = max(end, last[c])
            if i == end:
                out.append(i-start+1)
                start = i+1
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().partitionLabels
    assert s('abacdd') == [3,1,2]
    assert s('abacb') == [5]
    assert s('abc') == [1,1,1]
    print("OK 763")
