# Symmetric Tree · https://leetcode.com/problems/symmetric-tree/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def isSymmetric(self, root):
        pairs = [(root, root)]
        while pairs:
            a, b = pairs.pop()
            if not a or not b:
                if a is not b:
                    return False
                continue
            if a.val != b.val:
                return False
            pairs.append((a.left, b.right))
            pairs.append((a.right, b.left))
        return True


# 로컬 검증
if __name__ == "__main__":
    s = Solution().isSymmetric
    assert s(T(1,T(2,T(5)),T(2,None,T(5))))
    assert not s(T(1,T(2,T(5)),T(2,T(5))))
    assert s(T(0))
    print("OK 101")
