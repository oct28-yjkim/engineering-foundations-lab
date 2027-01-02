# Binary Tree Level Order Traversal · https://leetcode.com/problems/binary-tree-level-order-traversal/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
from collections import deque


class Solution:
    def levelOrder(self, root):
        q = deque([root]) if root else deque()
        out = []
        while q:
            level = []
            for _ in range(len(q)):
                node = q.popleft()
                level.append(node.val)
                for child in (node.left, node.right):
                    if child:
                        q.append(child)
            out.append(level)
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().levelOrder
    assert s(T(1,T(2,T(4)),T(3))) == [[1],[2,3],[4]]
    assert s(None) == []
    assert s(T(1,None,T(2))) == [[1],[2]]
    print("OK 102")
