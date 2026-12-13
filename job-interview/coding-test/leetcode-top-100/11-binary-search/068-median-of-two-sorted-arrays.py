# Median of Two Sorted Arrays · https://leetcode.com/problems/median-of-two-sorted-arrays/
# 제출 코드
class Solution:
    def findMedianSortedArrays(self, nums1, nums2):
        a, b = nums1, nums2
        if len(a) > len(b):
            a, b = b, a
        m, n = len(a), len(b)
        lo, hi = 0, m
        inf = float('inf')
        while lo <= hi:
            i = (lo + hi) // 2
            j = (m + n + 1) // 2 - i
            al, ar = a[i-1] if i else -inf, a[i] if i < m else inf
            bl, br = b[j-1] if j else -inf, b[j] if j < n else inf
            if al > br:
                hi = i - 1
            elif bl > ar:
                lo = i + 1
            elif (m+n) % 2:
                return max(al, bl)
            else:
                return (max(al, bl) + min(ar, br)) / 2


# 로컬 검증
if __name__ == "__main__":
    s = Solution().findMedianSortedArrays
    assert s([1,7],[2,4,8]) == 4
    assert s([],[2,5]) == 3.5
    assert s([1,1],[1,1]) == 1
    assert s([2,3,5],[9]) == 4
    print("OK 4")
