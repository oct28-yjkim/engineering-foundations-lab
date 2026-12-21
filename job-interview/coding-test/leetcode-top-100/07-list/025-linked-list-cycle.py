# Linked List Cycle · https://leetcode.com/problems/linked-list-cycle/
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
    def hasCycle(self, head):
        slow = fast = head
        while fast and fast.next:
            slow = slow.next
            fast = fast.next.next
            if slow is fast:
                return True
        return False


# 로컬 검증
if __name__ == "__main__":
    s = Solution().hasCycle
    a = chain(1,2,3)
    a.next.next.next = a.next
    assert s(a)
    assert not s(chain(4,4))
    assert not s(None)
    print("OK 141")
