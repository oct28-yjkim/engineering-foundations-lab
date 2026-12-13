# Rotate Array · 세 번 뒤집어 오른쪽으로 회전하기

[LeetCode 189](https://leetcode.com/problems/rotate-array/) · Medium · [유형별 목차](../README.md#topic-5) · 배열 · 15 / 100

## 풀어볼 문제

배열을 오른쪽으로 k칸 순환 이동합니다. 추가 배열 없이 입력을 바꿉니다.

## 풀이 원리

배열을 앞부분 A와 마지막 k칸 B로 나누면 목표는 BA입니다. 전체를 뒤집으면 뒤집힌 B와 뒤집힌 A가 됩니다. 두 덩어리를 따로 뒤집어 내부 순서를 되찾습니다.

### 손으로 따라가기

[1, 2, 3, 4, 5]를 두 칸 옮깁니다. 전체를 뒤집어 [5, 4, 3, 2, 1]로 만든 뒤 앞 두 칸과 나머지를 뒤집으면 [4, 5, 1, 2, 3]입니다.

## Python 3 풀이

[실행 파일](015-rotate-array.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

k가 길이보다 클 수 있습니다. 길이로 나눈 나머지만 회전합니다.

<!-- lc:checks -->

[← Merge Intervals](../05-array/014-merge-intervals.md) · [100문제 목차](../README.md#topic-5) · [→ Product of Array Except Self](../05-array/016-product-of-array-except-self.md)
