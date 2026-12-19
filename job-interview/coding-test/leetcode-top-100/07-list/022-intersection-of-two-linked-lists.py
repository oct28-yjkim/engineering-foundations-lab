# Intersection of Two Linked Lists · https://leetcode.com/problems/intersection-of-two-linked-lists/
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
    def getIntersectionNode(self, headA, headB):
        a, b = headA, headB
        while a is not b:
            a = a.next if a else headB
            b = b.next if b else headA
        return a


# 로컬 검증
if __name__ == "__main__":
    s = Solution().getIntersectionNode
    tail = chain(9)
    assert s(ListNode(1,ListNode(2,tail)), ListNode(3,tail)) is tail
    assert s(chain(9),chain(9)) is None
    assert s(tail,tail) is tail
    print("OK 160")
