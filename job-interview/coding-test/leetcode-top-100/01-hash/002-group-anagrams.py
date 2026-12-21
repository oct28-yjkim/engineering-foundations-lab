# Group Anagrams · https://leetcode.com/problems/group-anagrams/
# 제출 코드
class Solution:
    def groupAnagrams(self, strs):
        groups = {}
        for word in strs:
            key = ''.join(sorted(word))
            groups.setdefault(key, []).append(word)
        return list(groups.values())


# 로컬 검증
if __name__ == "__main__":
    s = Solution().groupAnagrams
    assert s(['tea', 'tee', 'eat']) == [['tea', 'eat'], ['tee']]
    assert s(['aab', 'ab', 'ab']) == [['aab'], ['ab', 'ab']]
    assert s(['']) == [['']]
    print("OK 49")
