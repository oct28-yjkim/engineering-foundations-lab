# Implement Trie (Prefix Tree) · https://leetcode.com/problems/implement-trie-prefix-tree/
# 제출 코드
class Trie:
    def __init__(self):
        self.root = {}

    def insert(self, word):
        node = self.root
        for c in word:
            node = node.setdefault(c, {})
        node[None] = True

    def _walk(self, text):
        node = self.root
        for c in text:
            if c not in node:
                return None
            node = node[c]
        return node

    def search(self, word):
        node = self._walk(word)
        return node is not None and None in node

    def startsWith(self, prefix):
        return self._walk(prefix) is not None


# 로컬 검증
if __name__ == "__main__":
    t = Trie()
    t.insert('book')
    assert t.startsWith('boo') and not t.search('boo')
    t.insert('boo')
    assert t.search('boo') and t.search('book')
    assert not t.startsWith('bot')
    print("OK 208")
