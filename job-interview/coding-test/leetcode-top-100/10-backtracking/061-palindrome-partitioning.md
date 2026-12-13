# Palindrome Partitioning · 회문으로 끝나는 지점에서만 자르기

[LeetCode 131](https://leetcode.com/problems/palindrome-partitioning/) · Medium · [유형별 목차](../README.md#topic-10) · 백트래킹 · 61 / 100

## 풀어볼 문제

문자열을 하나 이상의 조각으로 나누어 모든 조각이 앞뒤로 같은 경우를 열거합니다.

## 풀이 원리

구간 양 끝이 같고 내부가 회문이면 전체가 회문입니다. 시작점을 뒤에서 앞으로 계산해 내부 판정을 미리 저장합니다. 이후 회문으로 확인된 조각만 다음 재귀에 붙입니다.

### 손으로 따라가기

aba에서는 a로 시작해 b와 a를 따로 두거나 aba 전체를 택합니다. ab는 회문이 아니라 제외합니다.

## Python 3 풀이

[실행 파일](061-palindrome-partitioning.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n² + n·2ⁿ), 출력 구성 포함 | O(n²), 결과 제외 |

## 놓치기 쉬운 경우

가장 긴 회문만 고르면 한 글자씩 자르는 답을 잃습니다.

<!-- lc:checks -->

[← Word Search](../10-backtracking/060-word-search.md) · [100문제 목차](../README.md#topic-10) · [→ N-Queens](../10-backtracking/062-n-queens.md)
