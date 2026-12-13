# Subsets · 새 원소를 넣은 그룹과 뺀 그룹 나누기

[LeetCode 78](https://leetcode.com/problems/subsets/) · Medium · [유형별 목차](../README.md#topic-10) · 백트래킹 · 56 / 100

## 풀어볼 문제

서로 다른 수들의 부분집합을 빈집합까지 빠짐없이 구합니다.

## 풀이 원리

빈집합 하나로 시작합니다. 새 원소를 만날 때마다 현재 모든 집합을 그대로 두고 새 원소가 들어간 사본을 각각 추가합니다. 두 그룹은 그 원소의 포함 여부로 구분됩니다.

### 손으로 따라가기

[2, 5]에서 2를 처리하면 빈집합과 [2]입니다. 5를 더한 [5], [2, 5]를 붙이면 네 개가 됩니다.

## Python 3 풀이

[실행 파일](056-subsets.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n·2ⁿ) | 출력 외 임시 목록 O(2ⁿ) |

## 놓치기 쉬운 경우

늘어나는 목록을 직접 반복하며 같은 목록에 추가하면 새 원소를 반복해서 넣게 됩니다.

<!-- lc:checks -->

[← Permutations](../10-backtracking/055-permutations.md) · [100문제 목차](../README.md#topic-10) · [→ Letter Combinations of a Phone Number](../10-backtracking/057-letter-combinations-of-a-phone-number.md)
