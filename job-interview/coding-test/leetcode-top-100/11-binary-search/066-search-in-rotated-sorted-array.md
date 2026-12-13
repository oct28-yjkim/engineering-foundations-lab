# Search in Rotated Sorted Array · 회전된 배열에서 정렬된 절반 고르기

[LeetCode 33](https://leetcode.com/problems/search-in-rotated-sorted-array/) · Medium · [유형별 목차](../README.md#topic-11) · 이분 탐색 · 66 / 100

## 풀어볼 문제

서로 다른 오름차순 값을 어느 지점에서 회전했습니다. 목표값의 위치를 찾고 없으면 -1을 반환합니다.

## 풀이 원리

회전 경계는 많아야 하나입니다. 중간을 기준으로 적어도 한쪽이 정렬되어 있으므로 그쪽 양 끝과 목표를 비교해 어느 절반에 답이 있는지 결정합니다.

### 손으로 따라가기

[6, 8, 1, 3, 5]에서 8을 찾습니다. 가운데 1부터 5까지 정렬된 범위에 8이 없으므로 왼쪽 [6, 8]로 갑니다.

## Python 3 풀이

[실행 파일](066-search-in-rotated-sorted-array.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(log n) | O(1) |

## 놓치기 쉬운 경우

두 칸이 남으면 왼쪽과 중간 위치가 같습니다. 정렬 여부를 판정할 때 등호를 포함합니다.

<!-- lc:checks -->

[← Find First and Last Position of Element in Sorted Array](../11-binary-search/065-find-first-and-last-position-of-element-in-sorted-array.md) · [100문제 목차](../README.md#topic-11) · [→ Find Minimum in Rotated Sorted Array](../11-binary-search/067-find-minimum-in-rotated-sorted-array.md)
