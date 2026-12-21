# Daily Temperatures · https://leetcode.com/problems/daily-temperatures/
# 제출 코드
class Solution:
    def dailyTemperatures(self, temperatures):
        wait = [0] * len(temperatures)
        stack = []
        for i, t in enumerate(temperatures):
            while stack and temperatures[stack[-1]] < t:
                j = stack.pop()
                wait[j] = i - j
            stack.append(i)
        return wait


# 로컬 검증
if __name__ == "__main__":
    s = Solution().dailyTemperatures
    assert s([24,24,21,26]) == [3,2,1,0]
    assert s([31,30]) == [0,0]
    assert s([20,21]) == [1,0]
    print("OK 739")
