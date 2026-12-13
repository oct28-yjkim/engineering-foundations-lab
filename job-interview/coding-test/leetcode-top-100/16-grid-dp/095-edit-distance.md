# Edit Distance · 삽입과 삭제와 교체 중 마지막 작업 고르기

[LeetCode 72](https://leetcode.com/problems/edit-distance/) · Medium · [유형별 목차](../README.md#topic-16) · 다차원 동적 계획법 · 95 / 100

## 풀어볼 문제

첫 문자열을 두 번째로 바꾸는 데 필요한 한 글자 삽입, 삭제, 교체의 최소 횟수를 구합니다.

## 풀이 원리

표의 위는 원본에서 한 글자를 삭제한 경우, 왼쪽은 목표 글자를 삽입한 경우입니다. 대각선은 양쪽 끝을 맞추며 글자가 다를 때만 교체 비용 1을 냅니다. 이 세 가지가 마지막 작업을 모두 설명합니다.

### 손으로 따라가기

cat을 cut으로 바꿀 때 c는 그대로 두고 a를 u로 한 번 바꿉니다. t까지 일치하므로 비용은 1입니다.

## Python 3 풀이

[실행 파일](095-edit-distance.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O((m+1)(n+1)) | O(n+1), 목표 길이 n |

## 놓치기 쉬운 경우

빈 문자열에서 길이 j를 만들려면 j번 삽입합니다. 첫 행과 열을 모두 0으로 두면 안 됩니다.

<!-- lc:checks -->

[← Longest Common Subsequence](../16-grid-dp/094-longest-common-subsequence.md) · [100문제 목차](../README.md#topic-16) · [→ Single Number](../17-tricks/096-single-number.md)
