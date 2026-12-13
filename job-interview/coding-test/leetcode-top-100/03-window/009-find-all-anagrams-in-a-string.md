# Find All Anagrams in a String · 같은 글자 묶음이 시작하는 자리

[LeetCode 438](https://leetcode.com/problems/find-all-anagrams-in-a-string/) · Medium · [유형별 목차](../README.md#topic-3) · 슬라이딩 윈도우 · 9 / 100

## 풀어볼 문제

소문자 문자열 s에서 p의 글자를 재배열해 만들 수 있는 모든 연속 구간의 시작 위치를 구합니다.

## 풀이 원리

p 길이만큼의 창을 유지합니다. 오른쪽 글자를 더하고 창에서 빠진 글자를 빼면 매번 문자를 다시 정렬할 필요가 없습니다. 두 빈도표가 같을 때만 시작점을 기록합니다.

### 손으로 따라가기

abac에서 p가 ab라면 ab와 ba가 연달아 맞고 ac는 다릅니다. 결과는 [0, 1]입니다.

## Python 3 풀이

[실행 파일](009-find-all-anagrams-in-a-string.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n+m), 소문자 26개 고정 | O(1) |

## 놓치기 쉬운 경우

일치 직후 창 길이만큼 건너뛰면 서로 겹친 답을 잃습니다.

<!-- lc:checks -->

[← Longest Substring Without Repeating Characters](../03-window/008-longest-substring-without-repeating-characters.md) · [100문제 목차](../README.md#topic-3) · [→ Subarray Sum Equals K](../04-subarray/010-subarray-sum-equals-k.md)
