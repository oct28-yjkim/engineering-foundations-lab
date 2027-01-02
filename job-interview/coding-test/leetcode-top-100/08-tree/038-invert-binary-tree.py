# Invert Binary Tree · https://leetcode.com/problems/invert-binary-tree/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def invertTree(self, root):
        stack = [root] if root else []
        while stack:
            node = stack.pop()
            node.left, node.right = node.right, node.left
            if node.left:
                stack.append(node.left)
            if node.right:
                stack.append(node.right)
        return root


# 로컬 검증
if __name__ == "__main__":
    s = Solution().invertTree
    r = T(4,T(2,T(1)),T(8))
    assert s(r).right.right.val == 1
    assert s(r).left.left.val == 1
    assert s(None) is None
    print("OK 226")
