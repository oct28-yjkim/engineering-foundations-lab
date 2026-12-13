# Minimum Path Sum · 도착 비용이 가장 작은 길 남기기

[LeetCode 64](https://leetcode.com/problems/minimum-path-sum/) · Medium · [유형별 목차](../README.md#topic-16) · 다차원 동적 계획법 · 92 / 100

## 풀어볼 문제

격자 왼쪽 위에서 시작해 오른쪽 또는 아래로만 이동합니다. 출발과 도착 칸을 포함한 경로 합을 최소화합니다.

## 풀이 원리

어떤 경로도 마지막에는 위나 왼쪽을 지납니다. 두 최솟값 중 작은 쪽에 현재 비용을 더합니다. 같은 칸에서 이후 선택지는 같으므로 더 비싼 경로는 남길 필요가 없습니다.

### 손으로 따라가기

[[1,2,9],[4,1,1]]에서 첫 줄의 누적 비용은 [1,3,12]입니다. 다음 줄은 [5,4,5]라 최솟값은 5입니다.

## Python 3 풀이

[실행 파일](092-minimum-path-sum.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(mn) | O(n) |

## 놓치기 쉬운 경우

바깥쪽 비용을 0으로 놓으면 격자 중간에 무료로 들어오게 됩니다. 시작점만 예외로 둡니다.

<!-- lc:checks -->

[← Unique Paths](../16-grid-dp/091-unique-paths.md) · [100문제 목차](../README.md#topic-16) · [→ Longest Palindromic Substring](../16-grid-dp/093-longest-palindromic-substring.md)
