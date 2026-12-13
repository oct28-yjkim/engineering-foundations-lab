# Partition Labels · 마지막 출현 위치에서 문자열 자르기

[LeetCode 763](https://leetcode.com/problems/partition-labels/) · Medium · [유형별 목차](../README.md#topic-14) · 그리디 · 80 / 100

## 풀어볼 문제

같은 문자는 반드시 한 조각에만 들어가도록 가능한 많은 연속 조각으로 나누고 길이를 반환합니다.

## 풀이 원리

각 문자의 마지막 위치를 적습니다. 현재 조각에서 만난 모든 문자의 마지막 위치 중 최댓값까지는 잘라서는 안 됩니다. 그 경계에 닿으면 가장 이른 안전한 분할입니다.

### 손으로 따라가기

abacdd에서 a가 2번까지 이어져 aba가 첫 묶음입니다. c는 혼자 끝나고 dd가 남아서 길이는 [3, 1, 2]입니다.

## Python 3 풀이

[실행 파일](080-partition-labels.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1), 영문 소문자 고정 |

## 놓치기 쉬운 경우

한 문자의 마지막 위치만 보면 안 됩니다. abacb에서는 b가 첫 조각을 4번까지 늘립니다.

<!-- lc:checks -->

[← Jump Game II](../14-greedy/079-jump-game-ii.md) · [100문제 목차](../README.md#topic-14) · [→ Climbing Stairs](../15-dp/081-climbing-stairs.md)
