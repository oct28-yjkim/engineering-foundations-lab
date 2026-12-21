# Merge Two Sorted Lists · https://leetcode.com/problems/merge-two-sorted-lists/
class ListNode:
    def __init__(self, val=0, next=None):
        self.val, self.next = val, next


def chain(*xs):
    head = None
    for x in reversed(xs):
        head = ListNode(x, head)
    return head


def values(head):
    result, seen = [], set()
    while head:
        assert head not in seen, "cycle"
        seen.add(head)
        result.append(head.val)
        head = head.next
    return result


# 제출 코드
class Solution:
    def mergeTwoLists(self, list1, list2):
        dummy = tail = ListNode()
        a, b = list1, list2
        while a and b:
            if a.val <= b.val:
                tail.next, a = a, a.next
            else:
                tail.next, b = b, b.next
            tail = tail.next
        tail.next = a or b
        return dummy.next


# 로컬 검증
if __name__ == "__main__":
    s = Solution().mergeTwoLists
    assert values(s(chain(1,6),chain(2,3))) == [1,2,3,6]
    assert values(s(chain(4),chain(4))) == [4,4]
    assert s(None,None) is None
    print("OK 21")
