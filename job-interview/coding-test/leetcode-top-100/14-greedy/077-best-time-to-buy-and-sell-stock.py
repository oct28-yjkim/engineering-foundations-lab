# Best Time to Buy and Sell Stock · https://leetcode.com/problems/best-time-to-buy-and-sell-stock/
# 제출 코드
class Solution:
    def maxProfit(self, prices):
        low = prices[0]
        profit = 0
        for price in prices:
            profit = max(profit, price - low)
            low = min(low, price)
        return profit


# 로컬 검증
if __name__ == "__main__":
    s = Solution().maxProfit
    assert s([7,3,8,2]) == 5
    assert s([9,4,2]) == 0
    assert s([8]) == 0
    print("OK 121")
