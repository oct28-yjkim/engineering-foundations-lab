# Combination Sum · https://leetcode.com/problems/combination-sum/
# 제출 코드
class Solution:
    def combinationSum(self, candidates, target):
        a = sorted(candidates)
        path, out = [], []
        def visit(start, left):
            if left == 0:
                out.append(path.copy())
                return
            for i in range(start, len(a)):
                if a[i] > left:
                    break
                path.append(a[i])
                visit(i, left - a[i])
                path.pop()
        visit(0, target)
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().combinationSum
    assert s([2,3,5],7) == [[2,2,3],[2,5]]
    assert s([3],6) == [[3,3]]
    assert s([4,5],3) == []
    print("OK 39")
