# Find First and Last Position of Element in Sorted Array · 같은 값이 모인 구간의 양 끝 찾기

[LeetCode 34](https://leetcode.com/problems/find-first-and-last-position-of-element-in-sorted-array/) · Medium · [유형별 목차](../README.md#topic-11) · 이분 탐색 · 65 / 100

## 풀어볼 문제

정렬된 배열에서 목표값의 첫 위치와 마지막 위치를 구합니다. 없으면 두 위치 모두 -1입니다.

## 풀이 원리

왼쪽은 목표 이상인 첫 위치입니다. 오른쪽은 목표보다 큰 첫 위치에서 한 칸 뺍니다. 두 경계 모두 이분 탐색으로 찾으면 중복이 길어져도 빠릅니다.

### 손으로 따라가기

[1, 4, 4, 4, 8]에서 4 이상은 1번부터이고 4 초과는 4번부터입니다. 답은 [1, 3]입니다.

## Python 3 풀이

[실행 파일](065-find-first-and-last-position-of-element-in-sorted-array.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(log n) | O(1) |

## 놓치기 쉬운 경우

왼쪽 삽입 위치가 배열 끝이거나 실제 값이 다르면 존재하지 않는 경우입니다.

<!-- lc:checks -->

[← Search a 2D Matrix](../11-binary-search/064-search-a-2d-matrix.md) · [100문제 목차](../README.md#topic-11) · [→ Search in Rotated Sorted Array](../11-binary-search/066-search-in-rotated-sorted-array.md)
