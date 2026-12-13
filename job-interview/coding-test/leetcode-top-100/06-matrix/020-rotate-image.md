# Rotate Image · 대각선 교환으로 그림 회전하기

[LeetCode 48](https://leetcode.com/problems/rotate-image/) · Medium · [유형별 목차](../README.md#topic-6) · 행렬 · 20 / 100

## 풀어볼 문제

정사각형 행렬을 제자리에서 시계 방향으로 90도 돌립니다.

## 풀이 원리

주대각선 기준으로 전치하면 (i,j)가 (j,i)가 됩니다. 각 행을 좌우로 뒤집으면 최종 위치는 (j,n−1−i)입니다. 원래 첫 행이 오른쪽 열로 내려갑니다.

### 손으로 따라가기

[[1,2],[3,4]]를 전치하면 [[1,3],[2,4]]입니다. 각 줄을 뒤집으면 [[3,1],[4,2]]가 됩니다.

## Python 3 풀이

[실행 파일](020-rotate-image.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n²) | O(1) |

## 놓치기 쉬운 경우

전치할 때 위아래 삼각형을 모두 돌면 같은 두 칸을 다시 바꿔 원래대로 돌아옵니다.

<!-- lc:checks -->

[← Spiral Matrix](../06-matrix/019-spiral-matrix.md) · [100문제 목차](../README.md#topic-6) · [→ Search a 2D Matrix II](../06-matrix/021-search-a-2d-matrix-ii.md)
