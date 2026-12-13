# Longest Palindromic Substring · 문자와 문자 사이에도 중심 놓기

[LeetCode 5](https://leetcode.com/problems/longest-palindromic-substring/) · Medium · [유형별 목차](../README.md#topic-16) · 다차원 동적 계획법 · 93 / 100

## 풀어볼 문제

앞뒤로 읽은 결과가 같은 가장 긴 연속 부분 문자열 하나를 구합니다.

## 풀이 원리

회문은 한 문자 또는 두 문자 사이를 중심으로 양끝이 대칭입니다. 가능한 두 종류의 중심을 모두 잡고 양쪽 글자가 같을 동안 확장합니다. 최종 위치만 저장하고 문자열은 마지막에 잘라냅니다.

### 손으로 따라가기

cabbad에서 두 b 사이로 시작하면 bb에서 abba로 커집니다. 바깥의 c와 d가 달라 멈춥니다.

## Python 3 풀이

[실행 파일](093-longest-palindromic-substring.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n²) | O(1), 결과 제외 |

## 놓치기 쉬운 경우

홀수 길이만 탐색하면 abba를 놓칩니다. 마지막 비교에서 범위를 한 칸 넘어갔으므로 경계를 되돌려 읽습니다.

<!-- lc:checks -->

[← Minimum Path Sum](../16-grid-dp/092-minimum-path-sum.md) · [100문제 목차](../README.md#topic-16) · [→ Longest Common Subsequence](../16-grid-dp/094-longest-common-subsequence.md)
