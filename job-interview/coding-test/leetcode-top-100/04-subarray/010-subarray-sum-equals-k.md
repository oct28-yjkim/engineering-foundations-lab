# Subarray Sum Equals K · 누적합이 같은 위치도 모두 세기

[LeetCode 560](https://leetcode.com/problems/subarray-sum-equals-k/) · Medium · [유형별 목차](../README.md#topic-4) · 연속 구간 · 10 / 100

## 풀어볼 문제

음수가 섞인 배열에서 합이 k인 비어 있지 않은 연속 구간 수를 셉니다.

## 풀이 원리

오른쪽 끝까지 합이 total이면 이전 누적합이 total − k였던 자리마다 정답 구간 하나가 생깁니다. 빈 접두사의 합 0도 한 번 기록하고 시작합니다.

### 손으로 따라가기

[2, -2, 2]의 누적합은 처음 0을 포함해 0, 2, 0, 2입니다. k가 2일 때 첫 2에서 한 개, 마지막 2에서 두 개가 나옵니다.

## Python 3 풀이

[실행 파일](010-subarray-sum-equals-k.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| 평균 O(n) | O(n) |

## 놓치기 쉬운 경우

현재 합을 먼저 등록하면 k가 0일 때 길이 0인 구간도 세게 됩니다.

<!-- lc:checks -->

[← Find All Anagrams in a String](../03-window/009-find-all-anagrams-in-a-string.md) · [100문제 목차](../README.md#topic-4) · [→ Sliding Window Maximum](../04-subarray/011-sliding-window-maximum.md)
