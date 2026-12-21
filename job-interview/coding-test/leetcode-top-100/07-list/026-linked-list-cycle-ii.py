# Linked List Cycle II · https://leetcode.com/problems/linked-list-cycle-ii/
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
    def detectCycle(self, head):
        slow = fast = head
        while fast and fast.next:
            slow, fast = slow.next, fast.next.next
            if slow is fast:
                while head is not slow:
                    head, slow = head.next, slow.next
                return head
        return None


# 로컬 검증
if __name__ == "__main__":
    s = Solution().detectCycle
    a = chain(1,2,3,4)
    a.next.next.next.next = a.next
    assert s(a) is a.next
    assert s(chain(1,1)) is None
    a.next = a
    assert s(a) is a
    print("OK 142")
