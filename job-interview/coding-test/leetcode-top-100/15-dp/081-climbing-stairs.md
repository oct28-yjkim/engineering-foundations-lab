# Climbing Stairs · 마지막 한 걸음으로 계단 세기

[LeetCode 70](https://leetcode.com/problems/climbing-stairs/) · Easy · [유형별 목차](../README.md#topic-15) · 동적 계획법 · 81 / 100

## 풀어볼 문제

한 번에 한 칸 또는 두 칸씩 올라 n칸에 도착하는 방법 수를 구합니다.

## 풀이 원리

마지막에 한 칸 왔다면 n−1칸에서, 두 칸 왔다면 n−2칸에서 출발했습니다. 두 경우가 겹치지 않아 앞의 두 방법 수를 더합니다.

### 손으로 따라가기

0칸과 1칸의 방법 수를 각각 1로 두면 2칸은 2, 3칸은 3, 4칸은 5입니다.

## Python 3 풀이

[실행 파일](081-climbing-stairs.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) 변수 |

## 놓치기 쉬운 경우

0칸의 빈 경로 하나를 빼면 처음부터 두 칸 오르는 경우가 사라집니다.

<!-- lc:checks -->

[← Partition Labels](../14-greedy/080-partition-labels.md) · [100문제 목차](../README.md#topic-15) · [→ Pascal's Triangle](../15-dp/082-pascals-triangle.md)
