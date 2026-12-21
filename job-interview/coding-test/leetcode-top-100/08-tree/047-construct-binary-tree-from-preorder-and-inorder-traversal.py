# Construct Binary Tree from Preorder and Inorder Traversal · https://leetcode.com/problems/construct-binary-tree-from-preorder-and-inorder-traversal/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def buildTree(self, preorder, inorder):
        if not preorder:
            return None
        root = TreeNode(preorder[0])
        stack = [root]
        i = 0
        for j in range(1, len(preorder)):
            node = TreeNode(preorder[j])
            if stack[-1].val != inorder[i]:
                stack[-1].left = node
            else:
                while stack and stack[-1].val == inorder[i]:
                    parent = stack.pop()
                    i += 1
                parent.right = node
            stack.append(node)
        return root


# 로컬 검증
if __name__ == "__main__":
    s = Solution().buildTree
    r = s([4,2,3,6],[2,3,4,6])
    assert r.left.right.val == 3 and r.right.val == 6
    assert s([1,2],[2,1]).left.val == 2
    assert s([1,2],[1,2]).right.val == 2
    print("OK 105")
