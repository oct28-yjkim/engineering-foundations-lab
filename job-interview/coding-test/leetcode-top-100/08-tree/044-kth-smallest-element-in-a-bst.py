# Kth Smallest Element in a BST · https://leetcode.com/problems/kth-smallest-element-in-a-bst/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def kthSmallest(self, root, k):
        stack = []
        while root or stack:
            while root:
                stack.append(root)
                root = root.left
            node = stack.pop()
            k -= 1
            if k == 0:
                return node.val
            root = node.right


# 로컬 검증
if __name__ == "__main__":
    s = Solution().kthSmallest
    r = T(5,T(2,None,T(4)),T(8))
    assert s(r,2) == 4
    assert s(r,1) == 2
    assert s(r,4) == 8
    print("OK 230")
