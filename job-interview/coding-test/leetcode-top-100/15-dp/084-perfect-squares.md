# Perfect Squares · 마지막에 더한 제곱수 고르기

[LeetCode 279](https://leetcode.com/problems/perfect-squares/) · Medium · [유형별 목차](../README.md#topic-15) · 동적 계획법 · 84 / 100

## 풀어볼 문제

양의 정수 n을 완전제곱수들의 합으로 표현할 때 필요한 최소 항 수를 구합니다.

## 풀이 원리

합이 x라면 마지막 제곱수 q를 뺀 나머지의 최솟값에 1을 더할 수 있습니다. 더 작은 합부터 표를 채우면 모든 후보를 바로 비교할 수 있습니다.

### 손으로 따라가기

12에서 가장 큰 9를 먼저 빼면 1이 세 번 더 필요합니다. 4를 마지막으로 고르면 8을 두 항으로 만들어 모두 세 항입니다.

## Python 3 풀이

[실행 파일](084-perfect-squares.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n√n) | O(n) |

## 놓치기 쉬운 경우

제곱근이 정수일 때 자기 자신도 후보여야 합니다. 반복의 끝에 1을 더합니다.

<!-- lc:checks -->

[← House Robber](../15-dp/083-house-robber.md) · [100문제 목차](../README.md#topic-15) · [→ Coin Change](../15-dp/085-coin-change.md)
