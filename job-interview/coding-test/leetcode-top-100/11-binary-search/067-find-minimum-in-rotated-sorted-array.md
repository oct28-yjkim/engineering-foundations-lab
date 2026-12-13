# Find Minimum in Rotated Sorted Array · 회전 경계의 최솟값 남기기

[LeetCode 153](https://leetcode.com/problems/find-minimum-in-rotated-sorted-array/) · Medium · [유형별 목차](../README.md#topic-11) · 이분 탐색 · 67 / 100

## 풀어볼 문제

중복 없는 정렬 배열을 회전한 결과에서 가장 작은 값을 구합니다.

## 풀이 원리

중간 값이 맨 오른쪽보다 크면 최솟값은 중간보다 오른쪽에 있습니다. 반대라면 중간부터 끝까지 정렬되어 있으므로 중간을 포함한 왼쪽 구간을 남깁니다.

### 손으로 따라가기

[7, 9, 2, 4, 5]의 중간 2는 5보다 작습니다. [7, 9, 2]에서 9가 2보다 크므로 마지막 2가 남습니다.

## Python 3 풀이

[실행 파일](067-find-minimum-in-rotated-sorted-array.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(log n) | O(1) |

## 놓치기 쉬운 경우

작은 쪽으로 좁힐 때 mid−1까지 지우면 중간이 최솟값인 경우를 놓칩니다.

<!-- lc:checks -->

[← Search in Rotated Sorted Array](../11-binary-search/066-search-in-rotated-sorted-array.md) · [100문제 목차](../README.md#topic-11) · [→ Median of Two Sorted Arrays](../11-binary-search/068-median-of-two-sorted-arrays.md)
