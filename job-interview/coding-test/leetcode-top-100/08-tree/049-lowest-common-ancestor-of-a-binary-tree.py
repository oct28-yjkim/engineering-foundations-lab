# Lowest Common Ancestor of a Binary Tree · https://leetcode.com/problems/lowest-common-ancestor-of-a-binary-tree/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def lowestCommonAncestor(self, root, p, q):
        parent = {root: None}
        stack = [root]
        while p not in parent or q not in parent:
            node = stack.pop()
            for child in (node.left, node.right):
                if child:
                    parent[child] = node
                    stack.append(child)
        path = set()
        while p:
            path.add(p)
            p = parent[p]
        while q not in path:
            q = parent[q]
        return q


# 로컬 검증
if __name__ == "__main__":
    s = Solution().lowestCommonAncestor
    r = T(8,T(2,T(1),T(3)),T(9))
    a = r.left
    assert s(r,a.left,a.right) is a
    assert s(r,a,a.right) is a
    assert s(r,a,r.right) is r
    print("OK 236")
