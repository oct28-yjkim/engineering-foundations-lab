# Container With Most Water · 물을 더 담으려면 어느 벽을 옮길까

[LeetCode 11](https://leetcode.com/problems/container-with-most-water/) · Medium · [유형별 목차](../README.md#topic-2) · 두 포인터 · 5 / 100

## 풀어볼 문제

간격이 1인 수직선 중 둘을 골라 밑변 길이와 낮은 쪽 높이의 곱을 최대화합니다.

## 풀이 원리

양 끝에서 시작합니다. 낮은 벽을 남기고 반대편을 안으로 옮기면 폭만 줄고 높이 상한은 그대로입니다. 따라서 낮은 벽이 참여하는 나머지 후보를 버려도 됩니다.

### 손으로 따라가기

[2, 6, 1, 5]의 양 끝은 3 × 2 = 6입니다. 왼쪽을 옮기면 2 × 5 = 10으로 늘어납니다.

## Python 3 풀이

[실행 파일](005-container-with-most-water.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

벽 개수를 폭으로 쓰면 한 칸씩 커집니다. 폭은 두 인덱스의 차이입니다.

<!-- lc:checks -->

[← Move Zeroes](../02-pointers/004-move-zeroes.md) · [100문제 목차](../README.md#topic-2) · [→ 3Sum](../02-pointers/006-3sum.md)
