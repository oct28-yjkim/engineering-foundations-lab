# Course Schedule · https://leetcode.com/problems/course-schedule/
# 제출 코드
from collections import deque


class Solution:
    def canFinish(self, numCourses, prerequisites):
        edges = [[] for _ in range(numCourses)]
        degree = [0] * numCourses
        for a, b in prerequisites:
            edges[b].append(a)
            degree[a] += 1
        q = deque(i for i, x in enumerate(degree) if not x)
        done = 0
        while q:
            done += 1
            for v in edges[q.popleft()]:
                degree[v] -= 1
                if not degree[v]:
                    q.append(v)
        return done == numCourses


# 로컬 검증
if __name__ == "__main__":
    s = Solution().canFinish
    assert s(3,[[1,0],[2,0],[2,1]])
    assert not s(3,[[1,0],[0,1]])
    assert s(4,[])
    print("OK 207")
