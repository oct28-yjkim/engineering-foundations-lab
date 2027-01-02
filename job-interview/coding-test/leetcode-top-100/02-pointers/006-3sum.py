# 3Sum · https://leetcode.com/problems/3sum/
# 제출 코드
class Solution:
    def threeSum(self, nums):
        a = sorted(nums)
        out = []
        for i, x in enumerate(a):
            if i and x == a[i - 1]:
                continue
            lo, hi = i + 1, len(a) - 1
            while lo < hi:
                total = x + a[lo] + a[hi]
                if total < 0:
                    lo += 1
                elif total > 0:
                    hi -= 1
                else:
                    out.append([x, a[lo], a[hi]])
                    lo += 1
                    hi -= 1
                    while lo < hi and a[lo] == a[lo - 1]:
                        lo += 1
        return out


# 로컬 검증
if __name__ == "__main__":
    s = Solution().threeSum
    assert s([-3,0,1,2,2]) == [[-3,1,2]]
    assert s([0,0,0,0]) == [[0,0,0]]
    assert s([-1,0,1,2,-1,-4]) == [[-1,-1,2],[-1,0,1]]
    print("OK 15")
