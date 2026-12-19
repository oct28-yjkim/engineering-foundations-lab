# Min Stack · https://leetcode.com/problems/min-stack/
# 제출 코드
class MinStack:
    def __init__(self):
        self.items = []

    def push(self, val):
        low = min(val, self.getMin()) if self.items else val
        self.items.append((val, low))

    def pop(self):
        self.items.pop()

    def top(self):
        return self.items[-1][0]

    def getMin(self):
        return self.items[-1][1]


# 로컬 검증
if __name__ == "__main__":
    st = MinStack()
    for x in [5,2,2]:
        st.push(x)
    st.pop()
    assert st.getMin() == 2
    st.pop()
    assert st.top() == st.getMin() == 5
    print("OK 155")
