# Merge Intervals · 맞닿은 구간을 어디까지 합칠까

[LeetCode 56](https://leetcode.com/problems/merge-intervals/) · Medium · [유형별 목차](../README.md#topic-5) · 배열 · 14 / 100

## 풀어볼 문제

양 끝을 포함하는 구간들이 있습니다. 서로 겹치는 구간을 모두 합쳐 겹침 없는 목록을 만듭니다.

## 풀이 원리

시작점 순으로 정렬하면 새 구간은 마지막으로 만든 구간하고만 비교하면 됩니다. 현재 끝보다 뒤에서 시작하면 이후의 구간도 지금 묶음으로 돌아올 수 없습니다.

### 손으로 따라가기

[1, 7], [2, 3], [7, 9]에서 3은 현재 끝을 줄이지 않습니다. 7에서 맞닿으므로 [1, 9]로 이어집니다.

## Python 3 풀이

[실행 파일](014-merge-intervals.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n log n) | O(n) 정렬 포함 |

## 놓치기 쉬운 경우

겹칠 때 끝을 무조건 새 값으로 대체하면 안쪽 구간 때문에 기존 범위가 줄어듭니다.

<!-- lc:checks -->

[← Maximum Subarray](../05-array/013-maximum-subarray.md) · [100문제 목차](../README.md#topic-5) · [→ Rotate Array](../05-array/015-rotate-array.md)
