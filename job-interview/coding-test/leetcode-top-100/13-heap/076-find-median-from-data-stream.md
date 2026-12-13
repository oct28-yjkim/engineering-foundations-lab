# Find Median from Data Stream · 두 힙으로 가운데 경계 유지하기

[LeetCode 295](https://leetcode.com/problems/find-median-from-data-stream/) · Hard · [유형별 목차](../README.md#topic-13) · 힙 · 76 / 100

## 풀어볼 문제

숫자가 하나씩 들어오는 동안 현재까지의 중앙값을 반복해서 조회합니다.

## 풀이 원리

작은 절반은 부호를 바꾼 최대 힙, 큰 절반은 최소 힙으로 둡니다. 작은 절반에서 가장 큰 값을 큰 쪽으로 보낸 뒤 작은 쪽이 한 개까지 더 많도록 맞춥니다. 두 꼭대기가 중앙의 경계입니다.

### 손으로 따라가기

5, 1을 넣으면 작은 쪽의 최댓값이 1, 큰 쪽의 최솟값이 5라 평균은 3입니다. 4를 추가하면 작은 쪽의 꼭대기가 4가 됩니다.

## Python 3 풀이

[실행 파일](076-find-median-from-data-stream.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| 삽입 O(log n), 조회 O(1) | O(n) |

## 놓치기 쉬운 경우

두 힙의 크기만 맞추고 값의 순서를 놓치면 잘못된 중앙값을 얻게 됩니다.

<!-- lc:checks -->

[← Top K Frequent Elements](../13-heap/075-top-k-frequent-elements.md) · [100문제 목차](../README.md#topic-13) · [→ Best Time to Buy and Sell Stock](../14-greedy/077-best-time-to-buy-and-sell-stock.md)
