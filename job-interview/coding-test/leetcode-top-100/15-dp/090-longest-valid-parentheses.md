# Longest Valid Parentheses · 짝이 맞지 않은 마지막 위치를 기준으로 재기

[LeetCode 32](https://leetcode.com/problems/longest-valid-parentheses/) · Hard · [유형별 목차](../README.md#topic-15) · 동적 계획법 · 90 / 100

## 풀어볼 문제

소괄호 문자열에서 올바른 연속 괄호 구간의 최대 길이를 구합니다.

## 풀이 원리

스택 맨 아래에는 직전 실패 지점을 두고 그 위에는 아직 열려 있는 위치를 둡니다. 닫을 때 하나를 뺀 뒤 새 꼭대기 다음부터 현재까지가 유효합니다. 스택이 비면 현재 위치가 새 실패 지점입니다.

### 손으로 따라가기

)()()에서 0번은 닫을 짝이 없어 새 기준이 됩니다. 2번에서 길이 2, 4번에서 길이 4를 얻습니다.

## Python 3 풀이

[실행 파일](090-longest-valid-parentheses.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(n) |

## 놓치기 쉬운 경우

처음부터 맞는 경우 길이를 계산하려면 시작 기준으로 -1을 넣어 둡니다.

<!-- lc:checks -->

[← Partition Equal Subset Sum](../15-dp/089-partition-equal-subset-sum.md) · [100문제 목차](../README.md#topic-15) · [→ Unique Paths](../16-grid-dp/091-unique-paths.md)
