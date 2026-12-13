# Balanced Brackets와 스택

`([)]`에는 여는 괄호와 닫는 괄호가 두 개씩 있습니다. 그런데 가장 나중에 연 `[`를 닫기 전에 `)`가 나와서 짝이 어긋납니다.

## 무엇을 기억할까?

입력은 세 종류의 괄호 `()[]{}`로 이루어집니다. 모든 괄호가 올바른 순서로 닫혔는지 확인합니다.

**스택**은 마지막에 넣은 값을 먼저 꺼내는 자료구조입니다. 여는 괄호를 만나면 앞으로 나와야 할 닫는 괄호를 스택에 넣습니다.

| 읽은 문자 | 다음에 꺼낼 문자 | 판단 |
| --- | --- | --- |
| `(` | `)` | 닫을 괄호를 기억 |
| `[` | `]` | 가장 최근에 연 괄호가 바뀜 |
| `)` | `]` | 예상한 문자와 달라 실패 |

## 풀이 코드

```python
def balanced(text):
    close = {"(": ")", "[": "]", "{": "}"}
    stack = []
    for ch in text:
        if ch in close:
            stack.append(close[ch])
        elif not stack or stack.pop() != ch:
            return "NO"
    return "NO" if stack else "YES"
```

입력을 다 읽었는데 스택에 값이 남아도 실패입니다. 닫히지 않은 괄호가 남았기 때문입니다.

## 시간과 공간

문자 하나마다 한 번 넣거나 꺼내므로 시간은 `O(n)`입니다. 여는 괄호만 이어지면 최대 `n`개를 저장해 공간은 `O(n)`입니다.

## 반례로 확인하기

```python
assert balanced("{[()]}") == "YES"
assert balanced("([)]") == "NO"
assert balanced("]") == "NO"
assert balanced("((") == "NO"
```

## 원래 풀이와 비교하기

[기존 코드](../cording-test/hackerrank/interview-prepration-kit/balanced-brackets.py)의 함수는 문자열 한 개를 검사합니다. 실행 부분은 여러 줄을 목록으로 묶어 함수에 한 번에 넘깁니다. 여러 문제를 받을 때는 한 줄마다 함수를 호출합니다.

```python
answers = [balanced(line) for line in ["()", "([)]"]]
assert answers == ["YES", "NO"]
```

## 면접에서 한 걸음 더

소괄호만 있다면 스택이 필요할까요? 열린 개수만 세면 됩니다. 중간에 음수가 되거나 마지막 값이 0이 아니면 실패입니다.

[HackerRank 원문](https://www.hackerrank.com/challenges/balanced-brackets/problem) · [기존 풀이 모음](../archive.md) · [Coding Test](../README.md)
