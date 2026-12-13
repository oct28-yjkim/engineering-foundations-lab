# Set Matrix Zeroes · 첫 행과 열을 표식으로 쓰기

[LeetCode 73](https://leetcode.com/problems/set-matrix-zeroes/) · Medium · [유형별 목차](../README.md#topic-6) · 행렬 · 18 / 100

## 풀어볼 문제

0이 있는 칸의 행과 열을 모두 0으로 바꿉니다. 처음부터 0이었던 위치만 기준으로 삼습니다.

## 풀이 원리

첫 행과 첫 열은 따로 기억합니다. 내부의 0을 발견하면 해당 행의 첫 칸과 해당 열의 첫 칸에 표시합니다. 표시가 끝나고 나서 내부를 지운 다음 가장자리를 처리합니다.

### 손으로 따라가기

[[1,2,3],[4,0,6]]의 가운데 아래 칸은 왼쪽의 4와 위의 2에 표시합니다. 결과는 [[1,0,3],[0,0,0]]입니다.

## Python 3 풀이

[실행 파일](018-set-matrix-zeroes.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(mn) | O(1) |

## 놓치기 쉬운 경우

발견하는 즉시 지우면 새로 생긴 0 때문에 무관한 행까지 사라집니다.

<!-- lc:checks -->

[← First Missing Positive](../05-array/017-first-missing-positive.md) · [100문제 목차](../README.md#topic-6) · [→ Spiral Matrix](../06-matrix/019-spiral-matrix.md)
