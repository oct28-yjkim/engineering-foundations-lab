# Jump Game II · 한 번 더 뛰어 갈 수 있는 범위 묶기

[LeetCode 45](https://leetcode.com/problems/jump-game-ii/) · Medium · [유형별 목차](../README.md#topic-14) · 그리디 · 79 / 100

## 풀어볼 문제

마지막 칸에 도달할 수 있는 배열에서 필요한 최소 점프 횟수를 구합니다.

## 풀이 원리

end는 현재 횟수로 갈 수 있는 마지막 칸입니다. 그 안의 모든 출발점에서 다음 도달 범위를 계산합니다. end에 닿을 때만 횟수를 올리면 너비 우선 탐색의 한 층을 처리한 셈입니다.

### 손으로 따라가기

[2, 3, 0, 1, 4]에서 첫 점프로 2번까지 가능합니다. 1번 칸이 다음 경계를 4번으로 늘려 두 번이면 충분합니다.

## Python 3 풀이

[실행 파일](079-jump-game-ii.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

목적지에서 또 점프하면 하나 더 셉니다. 마지막 칸 직전까지만 탐색합니다.

<!-- lc:checks -->

[← Jump Game](../14-greedy/078-jump-game.md) · [100문제 목차](../README.md#topic-14) · [→ Partition Labels](../14-greedy/080-partition-labels.md)
