# Find Median from Data Stream · https://leetcode.com/problems/find-median-from-data-stream/
# 제출 코드
from heapq import heappop, heappush


class MedianFinder:
    def __init__(self):
        self.low = []
        self.high = []

    def addNum(self, num):
        heappush(self.low, -num)
        heappush(self.high, -heappop(self.low))
        if len(self.high) > len(self.low):
            heappush(self.low, -heappop(self.high))

    def findMedian(self):
        if len(self.low) > len(self.high):
            return -self.low[0]
        return (self.high[0] - self.low[0]) / 2


# 로컬 검증
if __name__ == "__main__":
    m = MedianFinder()
    for x, expected in [(5,5),(1,3),(4,4),(-8,2.5)]:
        m.addNum(x)
        assert m.findMedian() == expected
    print("OK 295")
