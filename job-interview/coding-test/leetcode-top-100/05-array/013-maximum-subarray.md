# Maximum Subarray · 지금까지의 합을 버려야 할 순간

[LeetCode 53](https://leetcode.com/problems/maximum-subarray/) · Medium · [유형별 목차](../README.md#topic-5) · 배열 · 13 / 100

## 풀어볼 문제

비어 있지 않은 정수 배열에서 연속한 한 구간을 골라 합을 최대화합니다.

## 풀이 원리

현재 위치에서 끝나는 최선은 여기서 새로 시작하거나 직전 최선에 현재 값을 붙인 경우입니다. 앞의 합이 음수면 새로 시작하는 편이 큽니다. 전체 최고 기록은 따로 남깁니다.

### 손으로 따라가기

[3, -5, 4, 2]의 끝점별 최선은 3, -2, 4, 6입니다. 4에서 새로 출발합니다.

## Python 3 풀이

[실행 파일](013-maximum-subarray.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

모두 음수인 입력에서 0을 초기 정답으로 쓰면 빈 구간을 선택하게 됩니다.

<!-- lc:checks -->

[← Minimum Window Substring](../04-subarray/012-minimum-window-substring.md) · [100문제 목차](../README.md#topic-5) · [→ Merge Intervals](../05-array/014-merge-intervals.md)
