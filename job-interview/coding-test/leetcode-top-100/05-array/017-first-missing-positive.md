# First Missing Positive · 배열 자체를 출석부로 바꾸기

[LeetCode 41](https://leetcode.com/problems/first-missing-positive/) · Hard · [유형별 목차](../README.md#topic-5) · 배열 · 17 / 100

## 풀어볼 문제

정수 배열에 없는 가장 작은 양수를 선형 시간과 상수 보조 공간으로 찾습니다.

## 풀이 원리

길이 n이면 답은 1부터 n+1 사이입니다. 값 x를 x−1번 위치로 보냅니다. 교환이 성공할 때마다 최소 한 수가 제자리를 찾습니다. 마지막에 처음으로 값이 어긋난 위치를 읽습니다.

### 손으로 따라가기

[3, 1, -2]에서 3을 2번 칸에 두면 [-2, 1, 3]입니다. 1도 제자리에 보내면 [1, -2, 3]이므로 빠진 수는 2입니다.

## Python 3 풀이

[실행 파일](017-first-missing-positive.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

목적지에 같은 값이 있으면 멈춥니다. [1, 1]에서 같은 값을 계속 맞바꾸는 일을 막습니다.

<!-- lc:checks -->

[← Product of Array Except Self](../05-array/016-product-of-array-except-self.md) · [100문제 목차](../README.md#topic-5) · [→ Set Matrix Zeroes](../06-matrix/018-set-matrix-zeroes.md)
