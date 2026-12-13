# Word Search · 현재 단어 경로에서만 칸 막기

[LeetCode 79](https://leetcode.com/problems/word-search/) · Medium · [유형별 목차](../README.md#topic-10) · 백트래킹 · 60 / 100

## 풀어볼 문제

격자에서 상하좌우로 이동해 단어를 만들 수 있는지 확인합니다. 같은 칸을 두 번 사용할 수 없습니다.

## 풀이 원리

맞는 글자를 찾으면 해당 칸을 잠시 비우고 다음 글자를 찾습니다. 돌아올 때 원래 글자를 복원해야 다른 출발점에서 같은 칸을 사용할 수 있습니다.

### 손으로 따라가기

AB와 DC 두 줄에서 A→B→C는 가능합니다. ABA는 한 개뿐인 A에 다시 가야 하므로 실패합니다.

## Python 3 풀이

[실행 파일](060-word-search.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(mn·3ᴸ), 단어 길이 L | O(L) |

## 놓치기 쉬운 경우

성공했을 때도 복원하려면 재귀 결과를 변수에 담고 원상 복구한 뒤 반환합니다.

<!-- lc:checks -->

[← Generate Parentheses](../10-backtracking/059-generate-parentheses.md) · [100문제 목차](../README.md#topic-10) · [→ Palindrome Partitioning](../10-backtracking/061-palindrome-partitioning.md)
