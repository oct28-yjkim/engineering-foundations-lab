# Best Time to Buy and Sell Stock · 오늘 팔 수 있는 가장 싼 매수가 기억하기

[LeetCode 121](https://leetcode.com/problems/best-time-to-buy-and-sell-stock/) · Easy · [유형별 목차](../README.md#topic-14) · 그리디 · 77 / 100

## 풀어볼 문제

날짜별 가격에서 한 번 사고 나중에 한 번 팔아 얻는 최대 이익을 구합니다. 거래하지 않아도 됩니다.

## 풀이 원리

오늘 팔기로 정하면 앞선 날짜 중 최저가에 산 경우가 최선입니다. 최저가와 지금까지 가능한 최대 이익 두 숫자만 유지합니다.

### 손으로 따라가기

[7, 3, 8, 2]에서 8에 팔 때 이전 최저가는 3이라 이익은 5입니다. 마지막 2는 매도일 뒤라 이 거래에 쓸 수 없습니다.

## Python 3 풀이

[실행 파일](077-best-time-to-buy-and-sell-stock.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

전체 최댓값에서 전체 최솟값을 바로 빼면 거래 순서를 어길 수 있습니다.

<!-- lc:checks -->

[← Find Median from Data Stream](../13-heap/076-find-median-from-data-stream.md) · [100문제 목차](../README.md#topic-14) · [→ Jump Game](../14-greedy/078-jump-game.md)
