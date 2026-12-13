# Product of Array Except Self · 나눗셈 없이 자기 자리만 빼고 곱하기

[LeetCode 238](https://leetcode.com/problems/product-of-array-except-self/) · Medium · [유형별 목차](../README.md#topic-5) · 배열 · 16 / 100

## 풀어볼 문제

각 위치마다 자신을 제외한 모든 수의 곱을 구합니다. 나눗셈은 사용할 수 없습니다.

## 풀이 원리

왼쪽에서 오른쪽으로 가며 현재 수를 곱하기 전의 누적곱을 결과에 적습니다. 돌아올 때 오른쪽 누적곱을 곱하면 서로 겹치지 않는 두 부분이 완성됩니다.

### 손으로 따라가기

[2, 0, 4]에서 왼쪽 곱은 [1, 2, 0]이고 오른쪽 곱은 [0, 4, 1]입니다. 둘을 곱하면 [0, 8, 0]입니다.

## Python 3 풀이

[실행 파일](016-product-of-array-except-self.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1), 반환 배열 제외 |

## 놓치기 쉬운 경우

한쪽에 아무 수도 없을 때 곱의 시작값은 1입니다. 0으로 시작하면 전부 0이 됩니다.

<!-- lc:checks -->

[← Rotate Array](../05-array/015-rotate-array.md) · [100문제 목차](../README.md#topic-5) · [→ First Missing Positive](../05-array/017-first-missing-positive.md)
