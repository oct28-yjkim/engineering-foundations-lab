# Flatten Binary Tree to Linked List · https://leetcode.com/problems/flatten-binary-tree-to-linked-list/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def flatten(self, root):
        stack = [root] if root else []
        prev = None
        while stack:
            node = stack.pop()
            if node.right:
                stack.append(node.right)
            if node.left:
                stack.append(node.left)
            if prev:
                prev.right = node
            node.left = None
            prev = node


# 로컬 검증
if __name__ == "__main__":
    s = Solution().flatten
    r = T(1,T(2,T(4)),T(3))
    last = r.right
    assert s(r) is None
    for x in [1,2,4,3]:
        assert r.val == x and r.left is None
        if x == 3:
            assert r is last
        r = r.right
    assert r is None
    print("OK 114")
