# Reverse Nodes in k-Group · https://leetcode.com/problems/reverse-nodes-in-k-group/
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
    def reverseKGroup(self, head, k):
        dummy = before = ListNode(0, head)
        while True:
            end = before
            for _ in range(k):
                end = end.next
                if not end:
                    return dummy.next
            after = end.next
            first = cur = before.next
            prev = after
            while cur is not after:
                nxt = cur.next
                cur.next = prev
                prev, cur = cur, nxt
            before.next = prev
            before = first


# 로컬 검증
if __name__ == "__main__":
    s = Solution().reverseKGroup
    assert values(s(chain(1,2,3,4,5),3)) == [3,2,1,4,5]
    assert values(s(chain(1,2,3,4),2)) == [2,1,4,3]
    assert values(s(chain(7),1)) == [7]
    print("OK 25")
