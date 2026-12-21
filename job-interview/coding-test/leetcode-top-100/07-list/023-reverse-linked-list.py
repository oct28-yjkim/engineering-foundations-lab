# Reverse Linked List · https://leetcode.com/problems/reverse-linked-list/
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
    def reverseList(self, head):
        prev = None
        while head:
            nxt = head.next
            head.next = prev
            prev, head = head, nxt
        return prev


# 로컬 검증
if __name__ == "__main__":
    s = Solution().reverseList
    a = chain(2,5,7)
    assert values(s(a)) == [7,5,2]
    assert a.next is None
    assert s(None) is None
    print("OK 206")
