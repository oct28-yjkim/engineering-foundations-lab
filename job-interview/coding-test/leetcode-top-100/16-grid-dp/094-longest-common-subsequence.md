# Longest Common Subsequence · 건너뛰어도 순서를 지키는 공통 글자

[LeetCode 1143](https://leetcode.com/problems/longest-common-subsequence/) · Medium · [유형별 목차](../README.md#topic-16) · 다차원 동적 계획법 · 94 / 100

## 풀어볼 문제

두 문자열의 공통 부분 수열 중 가장 긴 길이를 구합니다. 글자 사이가 떨어져 있어도 됩니다.

## 풀이 원리

두 접두사의 마지막 문자가 같으면 둘을 뺀 답에 1을 더합니다. 다르면 어느 한쪽 끝을 제외한 두 답 중 큰 값을 택합니다. 한 줄만 쓸 때 대각선의 이전 값을 따로 보관합니다.

### 손으로 따라가기

axbyc와 abc에서는 x와 y를 건너뛰어 a, b, c를 맞춥니다. 연속으로 일치하는 최대 길이는 1이지만 부분 수열의 답은 3입니다.

## Python 3 풀이

[실행 파일](094-longest-common-subsequence.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(mn) | O(n), 두 번째 문자열 길이 n |

## 놓치기 쉬운 경우

같지 않은 칸을 0으로 초기화하면 건너뛸 수 있는 공통 기록을 잃습니다.

<!-- lc:checks -->

[← Longest Palindromic Substring](../16-grid-dp/093-longest-palindromic-substring.md) · [100문제 목차](../README.md#topic-16) · [→ Edit Distance](../16-grid-dp/095-edit-distance.md)
