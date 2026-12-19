# Merge k Sorted Lists · https://leetcode.com/problems/merge-k-sorted-lists/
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
from heapq import heapify, heappush, heappop


class Solution:
    def mergeKLists(self, lists):
        heap = [(p.val, i, p) for i, p in enumerate(lists) if p]
        heapify(heap)
        dummy = tail = ListNode()
        while heap:
            _, i, node = heappop(heap)
            if node.next:
                heappush(heap, (node.next.val, i, node.next))
            tail.next = node
            tail = node
        return dummy.next


# 로컬 검증
if __name__ == "__main__":
    s = Solution().mergeKLists
    assert values(s([chain(1,8),chain(1,3),chain(4)])) == [1,1,3,4,8]
    assert s([]) is None
    assert s([None]) is None
    print("OK 23")
