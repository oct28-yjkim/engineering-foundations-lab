# Jump Game · 현재 도달 가능한 끝만 기억하기

[LeetCode 55](https://leetcode.com/problems/jump-game/) · Medium · [유형별 목차](../README.md#topic-14) · 그리디 · 78 / 100

## 풀어볼 문제

각 칸의 수만큼 이하로 앞으로 점프할 수 있습니다. 첫 칸에서 마지막 칸까지 갈 수 있는지 구합니다.

## 풀이 원리

도달한 모든 칸은 그 사이의 짧은 점프도 허용합니다. 따라서 가능한 위치는 0부터 far까지 연속합니다. 현재 칸이 그 범위 안일 때만 끝을 연장합니다.

### 손으로 따라가기

[2, 0, 2, 0, 1]에서는 처음에 2번까지 갈 수 있습니다. 2번에서 4번까지 늘어나므로 사이의 0은 문제가 되지 않습니다.

## Python 3 풀이

[실행 파일](078-jump-game.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

건너뛸 수 있는 0에서 실패로 판단하거나 도착할 수 없는 칸의 큰 수를 사용하지 마세요.

<!-- lc:checks -->

[← Best Time to Buy and Sell Stock](../14-greedy/077-best-time-to-buy-and-sell-stock.md) · [100문제 목차](../README.md#topic-14) · [→ Jump Game II](../14-greedy/079-jump-game-ii.md)
