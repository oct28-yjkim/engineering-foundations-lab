# Longest Consecutive Sequence · 연속한 정수 묶음의 출발점 찾기

[LeetCode 128](https://leetcode.com/problems/longest-consecutive-sequence/) · Medium · [유형별 목차](../README.md#topic-1) · 해시 · 3 / 100

## 풀어볼 문제

순서를 바꿔도 되는 정수 배열에서 1씩 증가하는 가장 긴 연속 구간의 길이를 평균 선형 시간에 구합니다.

## 풀이 원리

모든 수를 집합에 넣습니다. x − 1이 없을 때만 x에서 출발합니다. 각 수는 정확히 한 묶음에 속하므로 안쪽 반복이 전체에서 한 번씩만 전진합니다.

### 손으로 따라가기

[8, 6, 6, 7, 2]에서 출발점은 2와 6입니다. 6에서 9 직전까지 세면 3입니다.

## Python 3 풀이

[실행 파일](003-longest-consecutive-sequence.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| 평균 O(n) | O(n) |

## 놓치기 쉬운 경우

중복이 많은 원본을 순회하면 같은 시작점에서 여러 번 셀 수 있습니다. 집합 자체를 순회하세요.

<!-- lc:checks -->

[← Group Anagrams](../01-hash/002-group-anagrams.md) · [100문제 목차](../README.md#topic-1) · [→ Move Zeroes](../02-pointers/004-move-zeroes.md)
