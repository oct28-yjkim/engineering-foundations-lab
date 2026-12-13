# Sort Colors · 세 색을 한 번에 나누기

[LeetCode 75](https://leetcode.com/problems/sort-colors/) · Medium · [유형별 목차](../README.md#topic-17) · 자료구조와 수학 · 98 / 100

## 풀어볼 문제

0, 1, 2만 든 배열을 정렬 함수 없이 제자리에서 오름차순으로 바꿉니다.

## 풀이 원리

왼쪽 경계 앞은 0, 오른쪽 경계 뒤는 2로 고정합니다. 왼쪽 경계와 검사 위치 사이는 1입니다. 아직 모르는 구간에서 한 개씩 분류해 범위를 줄입니다.

### 손으로 따라가기

[2, 1, 0]의 첫 2를 끝으로 보내면 그 자리에 0이 들어옵니다. 같은 위치를 다시 검사해 0을 왼쪽으로 확정합니다.

## Python 3 풀이

[실행 파일](098-sort-colors.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

2를 뒤로 보낸 뒤 검사 위치까지 올리면 [1, 2, 0]에서 새로 온 0을 놓칩니다.

<!-- lc:checks -->

[← Majority Element](../17-tricks/097-majority-element.md) · [100문제 목차](../README.md#topic-17) · [→ Next Permutation](../17-tricks/099-next-permutation.md)
