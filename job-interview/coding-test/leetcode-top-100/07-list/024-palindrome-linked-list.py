# Palindrome Linked List · https://leetcode.com/problems/palindrome-linked-list/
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
    def isPalindrome(self, head):
        def reverse(p):
            prev = None
            while p:
                nxt = p.next
                p.next = prev
                prev, p = p, nxt
            return prev

        if not head:
            return True
        slow = fast = head
        while fast.next and fast.next.next:
            slow = slow.next
            fast = fast.next.next
        tail = reverse(slow.next)
        a, b = head, tail
        while b and a.val == b.val:
            a, b = a.next, b.next
        slow.next = reverse(tail)
        return b is None


# 로컬 검증
if __name__ == "__main__":
    s = Solution().isPalindrome
    for xs, expected in [([1,4,8,4,1],True), ([2,2],True), ([1,2,4,3],False)]:
        head = chain(*xs)
        assert s(head) == expected
        assert values(head) == xs
    print("OK 234")
