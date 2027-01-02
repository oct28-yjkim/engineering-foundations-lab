# Path Sum III · https://leetcode.com/problems/path-sum-iii/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def pathSum(self, root, targetSum):
        freq = {0: 1}
        answer = 0
        stack = [(root, 0, False)]
        while stack:
            node, total, leaving = stack.pop()
            if not node:
                continue
            if leaving:
                freq[total] -= 1
                if not freq[total]:
                    del freq[total]
                continue
            total += node.val
            answer += freq.get(total - targetSum, 0)
            freq[total] = freq.get(total, 0) + 1
            stack.append((node, total, True))
            stack.append((node.right, total, False))
            stack.append((node.left, total, False))
        return answer


# 로컬 검증
if __name__ == "__main__":
    s = Solution().pathSum
    r = T(1,T(2),T(2))
    assert s(r,3) == 2
    assert s(r,0) == 0
    assert s(T(0,T(0)),0) == 3
    print("OK 437")
