# Top K Frequent Elements · 값을 빈도별 바구니로 옮기기

[LeetCode 347](https://leetcode.com/problems/top-k-frequent-elements/) · Medium · [유형별 목차](../README.md#topic-13) · 힙 · 75 / 100

## 풀어볼 문제

가장 자주 등장한 서로 다른 값 k개를 구합니다. 정답 집합은 하나이며 순서는 자유입니다.

## 풀이 원리

먼저 빈도를 셉니다. 등장 횟수는 1부터 배열 길이 사이이므로 횟수를 목록의 인덱스로 사용합니다. 뒤에서부터 읽으면 정렬 없이 빈도가 높은 순서가 됩니다.

### 손으로 따라가기

[4, 4, 8, 8, 8, 2]에서는 3번 칸에 8, 2번 칸에 4, 1번 칸에 2를 넣습니다. 두 개를 고르면 8과 4입니다.

## Python 3 풀이

[실행 파일](075-top-k-frequent-elements.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| 평균 O(n) | O(n) |

## 놓치기 쉬운 경우

각 칸이 서로 다른 목록이어야 합니다. 빈 목록 하나를 곱셈으로 반복하면 모든 칸이 함께 변합니다.

<!-- lc:checks -->

[← Kth Largest Element in an Array](../13-heap/074-kth-largest-element-in-an-array.md) · [100문제 목차](../README.md#topic-13) · [→ Find Median from Data Stream](../13-heap/076-find-median-from-data-stream.md)
