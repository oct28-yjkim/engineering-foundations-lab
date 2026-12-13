# Combination Sum · 같은 후보를 다시 쓰되 순서 중복 없애기

[LeetCode 39](https://leetcode.com/problems/combination-sum/) · Medium · [유형별 목차](../README.md#topic-10) · 백트래킹 · 58 / 100

## 풀어볼 문제

서로 다른 양수를 여러 번 써서 목표 합을 만드는 모든 조합을 구합니다.

## 풀이 원리

오름차순 후보에서 이번에 선택한 위치부터 다시 탐색합니다. 같은 수는 재사용할 수 있지만 더 작은 수로 돌아갈 수 없어 순서만 다른 중복이 사라집니다.

### 손으로 따라가기

[2, 3, 5]로 7을 만들면 2를 고른 뒤 2와 3을 더하거나 5를 더합니다. 5부터 고른 경로는 2로 돌아올 수 없습니다.

## Python 3 풀이

[실행 파일](058-combination-sum.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n log n + n·V + L), 방문 상태 V와 출력 원소 수 L | O(n + 목표값/최솟값) |

## 놓치기 쉬운 경우

다음 시작점을 i+1로 정하면 2를 두 번 사용하는 답이 사라집니다.

<!-- lc:checks -->

[← Letter Combinations of a Phone Number](../10-backtracking/057-letter-combinations-of-a-phone-number.md) · [100문제 목차](../README.md#topic-10) · [→ Generate Parentheses](../10-backtracking/059-generate-parentheses.md)
