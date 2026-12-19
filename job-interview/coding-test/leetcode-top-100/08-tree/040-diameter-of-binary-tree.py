# Diameter of Binary Tree · https://leetcode.com/problems/diameter-of-binary-tree/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def diameterOfBinaryTree(self, root):
        height = {None: 0}
        stack = [(root, False)]
        best = 0
        while stack:
            node, ready = stack.pop()
            if node is None:
                continue
            if not ready:
                stack.extend([(node, True), (node.left, False), (node.right, False)])
                continue
            a, b = height[node.left], height[node.right]
            best = max(best, a + b)
            height[node] = 1 + max(a, b)
        return best


# 로컬 검증
if __name__ == "__main__":
    s = Solution().diameterOfBinaryTree
    assert s(T(0,T(1,T(2,T(3)),T(4,T(5))))) == 4
    assert s(T(1)) == 0
    assert s(T(2,None,T(3))) == 1
    print("OK 543")
