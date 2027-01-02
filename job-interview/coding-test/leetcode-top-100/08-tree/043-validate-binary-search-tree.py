# Validate Binary Search Tree · https://leetcode.com/problems/validate-binary-search-tree/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def isValidBST(self, root):
        stack = [(root, -float('inf'), float('inf'))]
        while stack:
            node, lo, hi = stack.pop()
            if node is None:
                continue
            if not lo < node.val < hi:
                return False
            stack.append((node.left, lo, node.val))
            stack.append((node.right, node.val, hi))
        return True


# 로컬 검증
if __name__ == "__main__":
    s = Solution().isValidBST
    assert not s(T(8,T(3,None,T(10))))
    assert not s(T(2,T(2)))
    assert s(T(5,T(-3),T(9)))
    print("OK 98")
