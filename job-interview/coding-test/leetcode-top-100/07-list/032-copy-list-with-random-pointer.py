# Copy List with Random Pointer · https://leetcode.com/problems/copy-list-with-random-pointer/
class Node:
    def __init__(self, x, next=None, random=None):
        self.val, self.next, self.random = x, next, random


# 제출 코드
class Solution:
    def copyRandomList(self, head):
        copies = {None: None}
        p = head
        while p:
            copies[p] = Node(p.val)
            p = p.next
        p = head
        while p:
            copies[p].next = copies[p.next]
            copies[p].random = copies[p.random]
            p = p.next
        return copies[head]


# 로컬 검증
if __name__ == "__main__":
    s = Solution().copyRandomList
    a, b = Node(7), Node(7)
    a.next = a.random = b
    b.random = a
    c = s(a)
    assert c is not a and c.next is not b
    assert c.random is c.next and c.next.random is c
    assert s(None) is None
    print("OK 138")
