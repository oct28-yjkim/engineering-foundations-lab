# Binary Tree Maximum Path Sum · https://leetcode.com/problems/binary-tree-maximum-path-sum/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def maxPathSum(self, root):
        gain = {None: 0}
        best = root.val
        stack = [(root, False)]
        while stack:
            node, ready = stack.pop()
            if not node:
                continue
            if not ready:
                stack.extend([(node, True), (node.left, False), (node.right, False)])
                continue
            a, b = max(0, gain[node.left]), max(0, gain[node.right])
            best = max(best, node.val + a + b)
            gain[node] = node.val + max(a, b)
        return best


# 로컬 검증
if __name__ == "__main__":
    s = Solution().maxPathSum
    assert s(T(-4,T(5,T(2),T(3)))) == 10
    assert s(T(-5,T(-2),T(-3))) == -2
    assert s(T(2)) == 2
    print("OK 124")
