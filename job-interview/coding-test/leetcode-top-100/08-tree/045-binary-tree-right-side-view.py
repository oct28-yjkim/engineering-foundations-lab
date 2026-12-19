# Binary Tree Right Side View · https://leetcode.com/problems/binary-tree-right-side-view/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def rightSideView(self, root):
        out = []
        stack = [(root, 0)]
        while stack:
            node, depth = stack.pop()
            if not node:
                continue
            if depth == len(out):
                out.append(node.val)
            stack.append((node.left, depth + 1))
            stack.append((node.right, depth + 1))
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().rightSideView
    assert s(T(1,T(2,T(4)),T(3))) == [1,3,4]
    assert s(None) == []
    assert s(T(3,T(2))) == [3,2]
    print("OK 199")
