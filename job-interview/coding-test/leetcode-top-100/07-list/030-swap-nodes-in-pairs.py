# Swap Nodes in Pairs · https://leetcode.com/problems/swap-nodes-in-pairs/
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
    def swapPairs(self, head):
        dummy = prev = ListNode(0, head)
        while prev.next and prev.next.next:
            a = prev.next
            b = a.next
            a.next = b.next
            b.next = a
            prev.next = b
            prev = a
        return dummy.next


# 로컬 검증
if __name__ == "__main__":
    s = Solution().swapPairs
    head = chain(1,2,3,4,5)
    second = head.next
    out = s(head)
    assert out is second
    assert values(out) == [2,1,4,3,5]
    assert s(None) is None
    print("OK 24")
