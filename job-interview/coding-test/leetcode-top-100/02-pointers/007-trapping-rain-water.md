# Trapping Rain Water · 낮은 쪽부터 빗물 높이를 확정하기

[LeetCode 42](https://leetcode.com/problems/trapping-rain-water/) · Hard · [유형별 목차](../README.md#topic-2) · 두 포인터 · 7 / 100

## 풀어볼 문제

폭이 1인 막대들이 붙어 있습니다. 비가 그친 뒤 각 칸에 남는 물의 양을 합합니다.

## 풀이 원리

양쪽에서 본 최대 높이 중 작은 값이 수면을 제한합니다. 왼쪽 최대가 작으면 오른쪽 벽은 이미 충분히 높습니다. 왼쪽 다음 칸의 높이를 확인하고 그 칸만 확정합니다. 반대쪽도 대칭입니다.

### 손으로 따라가기

[4, 1, 3, 0, 5]에서는 안쪽 세 칸의 수면이 4입니다. 물의 깊이는 3, 1, 4이므로 합은 8입니다.

## Python 3 풀이

[실행 파일](007-trapping-rain-water.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

벽이 한쪽뿐이면 물이 고이지 않습니다. 현재 막대가 더 높으면 최대 높이를 먼저 갱신해 음수를 막습니다.

<!-- lc:checks -->

[← 3Sum](../02-pointers/006-3sum.md) · [100문제 목차](../README.md#topic-2) · [→ Longest Substring Without Repeating Characters](../03-window/008-longest-substring-without-repeating-characters.md)
