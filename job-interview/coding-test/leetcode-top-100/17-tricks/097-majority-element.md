# Majority Element · 서로 다른 두 표를 지워 과반수 찾기

[LeetCode 169](https://leetcode.com/problems/majority-element/) · Easy · [유형별 목차](../README.md#topic-17) · 자료구조와 수학 · 97 / 100

## 풀어볼 문제

절반을 초과해 나타나는 값이 반드시 하나 있습니다. 그 값을 찾습니다.

## 풀이 원리

후보와 다른 값이 오면 표 하나씩 짝지어 없앱니다. 과반수에서 하나를 빼더라도 전체에서 두 개가 줄어 과반수 성질이 유지됩니다. 남은 표가 0이면 다음 수를 새 후보로 선택합니다.

### 손으로 따라가기

[5, 2, 2, 5, 5]에서 첫 두 값이 상쇄되고 다음 2와 5도 상쇄됩니다. 마지막 5가 후보입니다.

## Python 3 풀이

[실행 파일](097-majority-element.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

과반수가 보장되지 않으면 후보를 고른 뒤 실제 등장 횟수가 절반을 넘는지 다시 세야 합니다.

<!-- lc:checks -->

[← Single Number](../17-tricks/096-single-number.md) · [100문제 목차](../README.md#topic-17) · [→ Sort Colors](../17-tricks/098-sort-colors.md)
