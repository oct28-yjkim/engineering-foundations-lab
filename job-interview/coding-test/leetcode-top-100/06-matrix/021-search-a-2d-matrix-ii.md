# Search a 2D Matrix II · 오른쪽 위에서 행이나 열 지우기

[LeetCode 240](https://leetcode.com/problems/search-a-2d-matrix-ii/) · Medium · [유형별 목차](../README.md#topic-6) · 행렬 · 21 / 100

## 풀어볼 문제

각 행과 열이 모두 오름차순인 행렬에 목표값이 있는지 확인합니다.

## 풀이 원리

오른쪽 위는 현재 행의 최댓값이자 현재 열의 최솟값입니다. 목표보다 크면 그 열을, 작으면 그 행을 통째로 제외합니다.

### 손으로 따라가기

[[1,5,8],[2,6,9]]에서 6을 찾습니다. 8이 커서 왼쪽 5로, 5가 작아서 아래 6으로 갑니다.

## Python 3 풀이

[실행 파일](021-search-a-2d-matrix-ii.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(m+n) | O(1) |

## 놓치기 쉬운 경우

행을 이어 붙이면 8 다음에 2가 옵니다. 전체를 정렬된 한 줄로 가정할 수 없습니다.

<!-- lc:checks -->

[← Rotate Image](../06-matrix/020-rotate-image.md) · [100문제 목차](../README.md#topic-6) · [→ Intersection of Two Linked Lists](../07-list/022-intersection-of-two-linked-lists.md)
