# Letter Combinations of a Phone Number · 전화 키 한 자리씩 후보 늘리기

[LeetCode 17](https://leetcode.com/problems/letter-combinations-of-a-phone-number/) · Medium · [유형별 목차](../README.md#topic-10) · 백트래킹 · 57 / 100

## 풀어볼 문제

2부터 9까지 숫자열을 전화 키의 영문자로 바꿀 때 가능한 문자열을 구합니다.

## 풀이 원리

지금까지 만든 모든 접두사 뒤에 이번 키의 글자를 하나씩 붙입니다. 각 단계에서 이전 후보 수와 이번 글자 수를 곱한 만큼 새 후보가 만들어집니다.

### 손으로 따라가기

27에서는 a, b, c 뒤에 p, q, r, s 중 하나씩 붙습니다. 첫 결과는 ap이고 마지막은 cs로 모두 12개입니다.

## Python 3 풀이

[실행 파일](057-letter-combinations-of-a-phone-number.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(nP), 길이 n과 조합 수 P | O(nP), 중간 문자열 포함 |

## 놓치기 쉬운 경우

조합을 시작하는 빈 문자열과 입력 자체가 비었을 때의 반환값을 구분합니다.

<!-- lc:checks -->

[← Subsets](../10-backtracking/056-subsets.md) · [100문제 목차](../README.md#topic-10) · [→ Combination Sum](../10-backtracking/058-combination-sum.md)
