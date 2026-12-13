# Word Break · 사전 단어가 끝나는 위치 표시하기

[LeetCode 139](https://leetcode.com/problems/word-break/) · Medium · [유형별 목차](../README.md#topic-15) · 동적 계획법 · 86 / 100

## 풀어볼 문제

문자열을 사전에 들어 있는 단어들로 전부 나눌 수 있는지 판정합니다. 단어를 반복해서 써도 됩니다.

## 풀이 원리

문자 사이 경계를 상태로 둡니다. 이미 나누는 데 성공한 경계에서 시작하는 단어를 찾으면 그 끝도 가능한 경계입니다. 마지막 경계에 닿으면 전체가 분해됩니다.

### 손으로 따라가기

cars와 [car, ca, rs]에서 car를 고르면 s가 남습니다. ca에서 끝난 위치도 기록했기 때문에 rs로 끝까지 갈 수 있습니다.

## Python 3 풀이

[실행 파일](086-word-break.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n·S), 사전 단어의 전체 길이 S | O(n) |

## 놓치기 쉬운 경우

일치하는 긴 단어 하나만 쓰면 더 짧게 끊어야 하는 경로를 놓칩니다.

<!-- lc:checks -->

[← Coin Change](../15-dp/085-coin-change.md) · [100문제 목차](../README.md#topic-15) · [→ Longest Increasing Subsequence](../15-dp/087-longest-increasing-subsequence.md)
