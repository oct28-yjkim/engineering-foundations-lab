# Generate Parentheses · 닫을 수 있을 때만 괄호 붙이기

[LeetCode 22](https://leetcode.com/problems/generate-parentheses/) · Medium · [유형별 목차](../README.md#topic-10) · 백트래킹 · 59 / 100

## 풀어볼 문제

괄호 n쌍으로 만들 수 있는 모든 올바른 문자열을 구합니다.

## 풀이 원리

여는 괄호를 n번까지만 씁니다. 닫는 괄호는 아직 닫히지 않은 여는 괄호가 있을 때만 붙입니다. 모든 접두사에서 열린 수가 닫힌 수 이상이므로 완성된 결과는 항상 유효합니다.

### 손으로 따라가기

두 쌍일 때 첫 글자는 여는 괄호입니다. 다음에 열면 (())로, 닫으면 ()()로 완성됩니다.

## Python 3 풀이

[실행 파일](059-generate-parentheses.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(nC), 유효한 결과 C개 | O(n), 결과 제외 |

## 놓치기 쉬운 경우

두 개수를 마지막에만 비교하면 )(처럼 순서가 틀린 접두사도 탐색합니다.

<!-- lc:checks -->

[← Combination Sum](../10-backtracking/058-combination-sum.md) · [100문제 목차](../README.md#topic-10) · [→ Word Search](../10-backtracking/060-word-search.md)
