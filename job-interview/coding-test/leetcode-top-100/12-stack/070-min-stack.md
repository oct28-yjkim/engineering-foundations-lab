# Min Stack · 꺼내도 이전 최솟값이 남는 스택

[LeetCode 155](https://leetcode.com/problems/min-stack/) · Medium · [유형별 목차](../README.md#topic-12) · 스택 · 70 / 100

## 풀어볼 문제

삽입, 삭제, 맨 위 조회와 최솟값 조회를 모두 상수 시간에 지원합니다.

## 풀이 원리

각 원소에 그 깊이까지의 최솟값을 함께 저장합니다. 원소를 꺼내면 새 맨 위에 이미 이전 상태의 최솟값이 기록되어 있습니다.

### 손으로 따라가기

5, 2, 2를 쌓으면 각 층의 최솟값은 5, 2, 2입니다. 마지막 2를 한 번 꺼내도 최솟값은 2입니다.

## Python 3 풀이

[실행 파일](070-min-stack.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| 연산당 O(1), 리스트 삽입은 분할 상환 | O(n) |

## 놓치기 쉬운 경우

최솟값 하나만 별도 변수에 두면 그 값을 꺼냈을 때 이전 최솟값을 다시 찾아야 합니다.

<!-- lc:checks -->

[← Valid Parentheses](../12-stack/069-valid-parentheses.md) · [100문제 목차](../README.md#topic-12) · [→ Decode String](../12-stack/071-decode-string.md)
