# Convert Sorted Array to Binary Search Tree · https://leetcode.com/problems/convert-sorted-array-to-binary-search-tree/
class TreeNode:
    def __init__(self, val=0, left=None, right=None):
        self.val, self.left, self.right = val, left, right


T = TreeNode


# 제출 코드
class Solution:
    def sortedArrayToBST(self, nums):
        def build(lo, hi):
            if lo >= hi:
                return None
            mid = (lo + hi) // 2
            return TreeNode(nums[mid], build(lo, mid), build(mid + 1, hi))
        return build(0, len(nums))


# 로컬 검증
if __name__ == "__main__":
    s = Solution().sortedArrayToBST
    r = s([1,4,6,9])
    assert (r.val,r.left.val,r.right.val) == (6,4,9)
    assert r.left.left.val == 1
    assert s([7]).val == 7
    print("OK 108")
