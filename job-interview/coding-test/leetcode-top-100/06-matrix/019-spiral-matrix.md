# Spiral Matrix · 바깥 테두리부터 나선으로 읽기

[LeetCode 54](https://leetcode.com/problems/spiral-matrix/) · Medium · [유형별 목차](../README.md#topic-6) · 행렬 · 19 / 100

## 풀어볼 문제

직사각형 행렬의 왼쪽 위에서 시작해 시계 방향으로 모든 칸을 한 번씩 읽습니다.

## 풀이 원리

아직 읽을 직사각형의 위, 오른쪽, 아래, 왼쪽 경계를 관리합니다. 한 변을 읽은 직후 그 경계를 안으로 한 칸 옮겨 모서리를 다시 읽지 않습니다.

### 손으로 따라가기

윗줄 [1,2,3]과 아랫줄 [4,5,6]에서는 1, 2, 3을 읽고 오른쪽 6으로 내려갑니다. 남은 아랫줄은 5, 4 순서입니다.

## Python 3 풀이

[실행 파일](019-spiral-matrix.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(mn) | O(1), 출력 제외 |

## 놓치기 쉬운 경우

행이나 열이 하나만 남았다면 아래쪽이나 왼쪽 변은 사라집니다. 반대 방향으로 읽기 전에 확인하세요.

<!-- lc:checks -->

[← Set Matrix Zeroes](../06-matrix/018-set-matrix-zeroes.md) · [100문제 목차](../README.md#topic-6) · [→ Rotate Image](../06-matrix/020-rotate-image.md)
