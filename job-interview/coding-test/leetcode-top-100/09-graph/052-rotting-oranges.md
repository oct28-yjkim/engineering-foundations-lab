# Rotting Oranges · 여러 시작점에서 동시에 시간 재기

[LeetCode 994](https://leetcode.com/problems/rotting-oranges/) · Medium · [유형별 목차](../README.md#topic-9) · 그래프 · 52 / 100

## 풀어볼 문제

빈칸 0, 신선한 귤 1, 상한 귤 2인 격자입니다. 매분 상한 귤의 상하좌우로 상태가 퍼집니다. 모두 상하는 최소 시간 또는 -1을 구합니다.

## 풀이 원리

모든 시작점을 0분으로 큐에 넣고 너비 우선 탐색합니다. 가장 이른 시각이 먼저 도착하므로 큐에 넣을 때 상태를 바로 바꿉니다. 마지막에 남은 신선한 귤 수로 도달 가능성을 판정합니다.

### 손으로 따라가기

[2, 1, 1, 1, 2]에서는 양쪽 끝에서 동시에 출발해 1분에 두 칸, 2분에 가운데 한 칸이 바뀝니다.

## Python 3 풀이

[실행 파일](052-rotting-oranges.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(mn) | O(mn) |

## 놓치기 쉬운 경우

신선한 귤이 처음부터 없다면 0분입니다. 신선한 귤만 있으면 시작할 수 없어 -1입니다.

<!-- lc:checks -->

[← Number of Islands](../09-graph/051-number-of-islands.md) · [100문제 목차](../README.md#topic-9) · [→ Course Schedule](../09-graph/053-course-schedule.md)
