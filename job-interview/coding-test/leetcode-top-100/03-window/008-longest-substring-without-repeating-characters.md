# Longest Substring Without Repeating Characters · 중복 없는 문자열의 왼쪽 경계

[LeetCode 3](https://leetcode.com/problems/longest-substring-without-repeating-characters/) · Medium · [유형별 목차](../README.md#topic-3) · 슬라이딩 윈도우 · 8 / 100

## 풀어볼 문제

연속한 부분 문자열 중 모든 문자가 서로 다른 최대 길이를 구합니다.

## 풀이 원리

각 문자가 마지막으로 나온 위치를 기록합니다. 같은 문자를 만나면 이전 위치 바로 다음까지 시작점을 옮깁니다. 기존 시작점보다 왼쪽으로는 돌아가지 않습니다.

### 손으로 따라가기

abba에서 두 번째 b를 만나면 시작점은 2입니다. 끝의 a가 가리키는 이전 위치 0은 이미 창 밖이므로 ba의 길이 2를 유지합니다.

## Python 3 풀이

[실행 파일](008-longest-substring-without-repeating-characters.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| 평균 O(n) | O(u), 서로 다른 문자 u개 |

## 놓치기 쉬운 경우

시작점을 무조건 직전 위치 + 1로 바꾸면 bba까지 허용하게 됩니다.

<!-- lc:checks -->

[← Trapping Rain Water](../02-pointers/007-trapping-rain-water.md) · [100문제 목차](../README.md#topic-3) · [→ Find All Anagrams in a String](../03-window/009-find-all-anagrams-in-a-string.md)
