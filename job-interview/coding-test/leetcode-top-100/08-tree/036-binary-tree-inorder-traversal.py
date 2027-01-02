# Binary Tree Inorder Traversal · https://leetcode.com/problems/binary-tree-inorder-traversal/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def inorderTraversal(self, root):
        out, stack = [], []
        while root or stack:
            while root:
                stack.append(root)
                root = root.left
            root = stack.pop()
            out.append(root.val)
            root = root.right
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().inorderTraversal
    assert s(T(4,T(2,None,T(3)))) == [2,3,4]
    assert s(T(1,None,T(0))) == [1,0]
    assert s(None) == []
    print("OK 94")
