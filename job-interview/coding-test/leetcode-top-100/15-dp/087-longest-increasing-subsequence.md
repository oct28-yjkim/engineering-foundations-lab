# Longest Increasing Subsequence · 길이마다 가장 작은 끝값만 남기기

[LeetCode 300](https://leetcode.com/problems/longest-increasing-subsequence/) · Medium · [유형별 목차](../README.md#topic-15) · 동적 계획법 · 87 / 100

## 풀어볼 문제

원소 순서를 유지하면서 일부를 골라 엄격하게 증가하는 가장 긴 부분 수열의 길이를 구합니다.

## 풀이 원리

같은 길이라면 끝값이 작을수록 다음 수를 붙이기 쉽습니다. 길이별 최소 끝값을 정렬된 목록에 두고 새 값 이상인 첫 칸을 바꿉니다. 그런 칸이 없으면 길이를 늘립니다.

### 손으로 따라가기

[4, 7, 2, 5, 6]에서 끝값 목록은 [4, 7]에서 [2, 7], [2, 5], [2, 5, 6]으로 바뀝니다.

## Python 3 풀이

[실행 파일](087-longest-increasing-subsequence.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n log n) | O(n) |

## 놓치기 쉬운 경우

최소 끝값들이 한 수열에서 나온다는 보장은 없습니다. [2, 7]의 2가 원본에서 7보다 늦게 나온 점을 보세요.

<!-- lc:checks -->

[← Word Break](../15-dp/086-word-break.md) · [100문제 목차](../README.md#topic-15) · [→ Maximum Product Subarray](../15-dp/088-maximum-product-subarray.md)
