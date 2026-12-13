# Single Number · 짝이 맞는 비트 지우기

[LeetCode 136](https://leetcode.com/problems/single-number/) · Easy · [유형별 목차](../README.md#topic-17) · 자료구조와 수학 · 96 / 100

## 풀어볼 문제

한 값만 한 번, 나머지는 정확히 두 번 나타납니다. 한 번 나온 값을 찾습니다.

## 풀이 원리

같은 수끼리 XOR하면 0이 되고 0과 어떤 수를 XOR하면 그 수가 남습니다. 순서를 바꿔 계산해도 같으므로 한 번 훑는 동안 중복 쌍이 사라집니다.

### 손으로 따라가기

[6, 2, 6]에서 6과 2의 XOR은 4이고 다시 6과 XOR하면 2가 남습니다.

## Python 3 풀이

[실행 파일](096-single-number.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

세 번 나오는 값이 있으면 한 번이 남습니다. 정확히 두 번이라는 조건을 먼저 확인하세요.

<!-- lc:checks -->

[← Edit Distance](../16-grid-dp/095-edit-distance.md) · [100문제 목차](../README.md#topic-17) · [→ Majority Element](../17-tricks/097-majority-element.md)
