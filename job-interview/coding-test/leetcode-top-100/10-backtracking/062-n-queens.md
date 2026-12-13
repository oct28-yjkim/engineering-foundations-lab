# N-Queens · 두 대각선에 번호를 매겨 퀸 놓기

[LeetCode 51](https://leetcode.com/problems/n-queens/) · Hard · [유형별 목차](../README.md#topic-10) · 백트래킹 · 62 / 100

## 풀어볼 문제

n×n 판에 서로 공격하지 않는 퀸 n개를 배치하는 모든 방법을 문자열 행으로 반환합니다.

## 풀이 원리

한 행에 하나만 놓습니다. 같은 열, 행과 열의 차가 같은 대각선, 합이 같은 대각선을 세 집합으로 관리합니다. 다음 행에서 가능한 칸만 탐색합니다.

### 손으로 따라가기

4행 판에서 위부터 열 번호 1, 3, 0, 2를 택하면 네 열과 각 방향의 대각선 번호가 모두 다릅니다.

## Python 3 풀이

[실행 파일](062-n-queens.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n·n! + S·n²), 정답 S개 | O(n), 출력 제외 |

## 놓치기 쉬운 경우

다른 배치를 찾기 전에 현재 행의 열과 대각선 두 개를 모두 해제합니다.

<!-- lc:checks -->

[← Palindrome Partitioning](../10-backtracking/061-palindrome-partitioning.md) · [100문제 목차](../README.md#topic-10) · [→ Search Insert Position](../11-binary-search/063-search-insert-position.md)
