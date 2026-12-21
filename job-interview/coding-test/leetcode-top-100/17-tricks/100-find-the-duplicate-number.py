# Find the Duplicate Number · https://leetcode.com/problems/find-the-duplicate-number/
# 제출 코드
class Solution:
    def findDuplicate(self, nums):
        slow = fast = 0
        while True:
            slow = nums[slow]
            fast = nums[nums[fast]]
            if slow == fast:
                break
        start = 0
        while start != slow:
            start = nums[start]
            slow = nums[slow]
        return start


# 로컬 검증
if __name__ == "__main__":
    s = Solution().findDuplicate
    a = [3,1,3,4,2]
    assert s(a) == 3
    assert a == [3,1,3,4,2]
    assert s([2,2,2,2]) == 2
    assert s([1,1]) == 1
    print("OK 287")
