# Maximum Product Subarray · 음수를 대비해 최솟값도 기억하기

[LeetCode 152](https://leetcode.com/problems/maximum-product-subarray/) · Medium · [유형별 목차](../README.md#topic-15) · 동적 계획법 · 88 / 100

## 풀어볼 문제

비어 있지 않은 연속 구간의 원소를 곱해 만들 수 있는 최댓값을 찾습니다.

## 풀이 원리

현재 자리에서 새로 시작하는 값과 이전 최댓값 또는 최솟값에 현재 수를 곱한 값을 비교합니다. 음수를 곱하면 순서가 뒤집히므로 작은 음수가 가장 큰 양수의 출발점이 될 수 있습니다.

### 손으로 따라가기

[-2, 3, -4]에서 3까지의 최소 곱은 -6입니다. 다음 -4를 만나면 -6 × -4 = 24가 됩니다.

## Python 3 풀이

[실행 파일](088-maximum-product-subarray.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

먼저 바꾼 최댓값으로 최솟값을 계산하면 한 원소를 두 번 쓴 셈입니다. 후보를 먼저 계산합니다.

<!-- lc:checks -->

[← Longest Increasing Subsequence](../15-dp/087-longest-increasing-subsequence.md) · [100문제 목차](../README.md#topic-15) · [→ Partition Equal Subset Sum](../15-dp/089-partition-equal-subset-sum.md)
