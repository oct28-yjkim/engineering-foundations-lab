# Partition Equal Subset Sum · 전체 합의 절반을 한 번씩 선택하기

[LeetCode 416](https://leetcode.com/problems/partition-equal-subset-sum/) · Medium · [유형별 목차](../README.md#topic-15) · 동적 계획법 · 89 / 100

## 풀어볼 문제

양의 정수 배열을 합이 같은 두 그룹으로 나눌 수 있는지 확인합니다.

## 풀이 원리

총합이 홀수면 불가능합니다. 짝수라면 절반을 목표로 만들 수 있는 합을 표시합니다. 큰 합부터 내려오면 이번 숫자를 사용하기 전 상태만 참조합니다.

### 손으로 따라가기

[1, 2, 3, 6]의 목표는 6입니다. 1과 2로 만든 3에 3을 더해 6이 되고 남은 6이 다른 그룹이 됩니다.

## Python 3 풀이

[실행 파일](089-partition-equal-subset-sum.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(nT), 목표 T | O(T) |

## 놓치기 쉬운 경우

[1, 2, 5]에서 작은 합부터 갱신하면 1을 네 번 써서 4를 만들었다고 잘못 판단합니다.

<!-- lc:checks -->

[← Maximum Product Subarray](../15-dp/088-maximum-product-subarray.md) · [100문제 목차](../README.md#topic-15) · [→ Longest Valid Parentheses](../15-dp/090-longest-valid-parentheses.md)
