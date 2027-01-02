# Merge Intervals · https://leetcode.com/problems/merge-intervals/
# 제출 코드
class Solution:
    def merge(self, intervals):
        out = []
        for start, end in sorted(intervals):
            if out and start <= out[-1][1]:
                out[-1][1] = max(end, out[-1][1])
            else:
                out.append([start, end])
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().merge
    assert s([[7,9],[2,3],[1,7]]) == [[1,9]]
    assert s([[0,0],[1,1]]) == [[0,0],[1,1]]
    assert s([[1,4],[1,4]]) == [[1,4]]
    print("OK 56")
