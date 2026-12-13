# Valid Parentheses · 마지막에 연 괄호부터 닫기

[LeetCode 20](https://leetcode.com/problems/valid-parentheses/) · Easy · [유형별 목차](../README.md#topic-12) · 스택 · 69 / 100

## 풀어볼 문제

소괄호, 중괄호, 대괄호가 올바른 순서와 짝으로 닫히는지 판정합니다.

## 풀이 원리

여는 기호를 만나면 나중에 와야 할 닫는 기호를 쌓습니다. 닫는 기호는 스택 맨 위의 기대값과 일치해야 합니다. 입력을 다 읽었을 때 남은 기대값도 없어야 합니다.

### 손으로 따라가기

[()]에서는 ]를 먼저 쌓고 )를 그 위에 둡니다. )와 ] 순으로 꺼내면 스택이 빕니다.

## Python 3 풀이

[실행 파일](069-valid-parentheses.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(n) |

## 놓치기 쉬운 경우

([)]는 각 종류의 개수가 같아도 여는 순서와 닫는 순서가 어긋납니다.

<!-- lc:checks -->

[← Median of Two Sorted Arrays](../11-binary-search/068-median-of-two-sorted-arrays.md) · [100문제 목차](../README.md#topic-12) · [→ Min Stack](../12-stack/070-min-stack.md)
