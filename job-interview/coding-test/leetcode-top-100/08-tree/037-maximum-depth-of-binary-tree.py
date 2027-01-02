# Maximum Depth of Binary Tree · https://leetcode.com/problems/maximum-depth-of-binary-tree/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def maxDepth(self, root):
        stack = [(root, 1)] if root else []
        best = 0
        while stack:
            node, depth = stack.pop()
            best = max(best, depth)
            for child in (node.left, node.right):
                if child:
                    stack.append((child, depth + 1))
        return best


# 로컬 검증
if __name__ == "__main__":
    s = Solution().maxDepth
    assert s(T(8,T(2,T(1)),T(9))) == 3
    assert s(T(2)) == 1
    assert s(None) == 0
    print("OK 104")
