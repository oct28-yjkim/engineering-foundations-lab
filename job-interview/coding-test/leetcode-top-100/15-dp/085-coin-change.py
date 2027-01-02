# Coin Change · https://leetcode.com/problems/coin-change/
# 제출 코드
class Solution:
    def coinChange(self, coins, amount):
        inf = amount + 1
        dp = [0] + [inf] * amount
        for x in range(1, amount+1):
            for coin in coins:
                if coin <= x:
                    dp[x] = min(dp[x], dp[x-coin] + 1)
        return dp[amount] if dp[amount] != inf else -1


# 로컬 검증
if __name__ == "__main__":
    s = Solution().coinChange
    assert s([1,3,4],6) == 2
    assert s([2],3) == -1
    assert s([7],0) == 0
    print("OK 322")
