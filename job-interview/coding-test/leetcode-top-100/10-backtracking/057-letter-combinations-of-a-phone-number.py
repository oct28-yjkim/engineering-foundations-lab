# Letter Combinations of a Phone Number · https://leetcode.com/problems/letter-combinations-of-a-phone-number/
# 제출 코드
class Solution:
    def letterCombinations(self, digits):
        if not digits:
            return []
        keys = ['abc','def','ghi','jkl','mno','pqrs','tuv','wxyz']
        words = ['']
        for digit in digits:
            letters = keys[int(digit) - 2]
            words = [p + c for p in words for c in letters]
        return words


# 로컬 검증
if __name__ == "__main__":
    s = Solution().letterCombinations
    words = s('27')
    assert (len(words),words[0],words[-1]) == (12,'ap','cs')
    assert s('9') == list('wxyz')
    assert s('') == []
    print("OK 17")
