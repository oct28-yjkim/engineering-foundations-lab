# Unique Paths · 위와 왼쪽에서 오는 경로 합치기

[LeetCode 62](https://leetcode.com/problems/unique-paths/) · Medium · [유형별 목차](../README.md#topic-16) · 다차원 동적 계획법 · 91 / 100

## 풀어볼 문제

m행 n열 격자의 왼쪽 위에서 오른쪽 아래까지 아래 또는 오른쪽으로만 가는 경로 수를 셉니다.

## 풀이 원리

현재 칸으로 들어오는 두 방향은 겹치지 않습니다. 한 줄 배열을 왼쪽부터 갱신하면 현재 자리는 위에서 온 수이고 직전 자리는 같은 행 왼쪽의 수입니다.

### 손으로 따라가기

3행 3열에서 첫 줄 [1, 1, 1]은 두 번째 줄 [1, 2, 3]으로, 마지막 줄 [1, 3, 6]으로 바뀝니다.

## Python 3 풀이

[실행 파일](091-unique-paths.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(mn) | O(n) |

## 놓치기 쉬운 경우

첫 줄과 첫 열은 한 방향으로만 갈 수 있으므로 1로 시작합니다.

<!-- lc:checks -->

[← Longest Valid Parentheses](../15-dp/090-longest-valid-parentheses.md) · [100문제 목차](../README.md#topic-16) · [→ Minimum Path Sum](../16-grid-dp/092-minimum-path-sum.md)
