# Daily Temperatures · 더 따뜻한 날을 기다리는 날짜들

[LeetCode 739](https://leetcode.com/problems/daily-temperatures/) · Medium · [유형별 목차](../README.md#topic-12) · 스택 · 72 / 100

## 풀어볼 문제

각 날짜에서 처음으로 기온이 더 높은 날까지 걸린 일수를 구합니다. 없으면 0입니다.

## 풀이 원리

아직 답을 못 찾은 날짜를 기온이 높거나 같은 순서로 쌓습니다. 오늘보다 추웠던 날짜를 위에서부터 꺼내면 오늘이 바로 그 날짜가 만난 첫 더운 날입니다.

### 손으로 따라가기

[24, 24, 21, 26]에서 마지막 날이 오면 21과 앞의 두 24가 모두 해결됩니다. 답은 [3, 2, 1, 0]입니다.

## Python 3 풀이

[실행 파일](072-daily-temperatures.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n), 각 날짜를 최대 한 번 제거 | O(n) |

## 놓치기 쉬운 경우

같은 기온은 더 따뜻한 날이 아니므로 엄격하게 큰 경우에만 꺼냅니다.

<!-- lc:checks -->

[← Decode String](../12-stack/071-decode-string.md) · [100문제 목차](../README.md#topic-12) · [→ Largest Rectangle in Histogram](../12-stack/073-largest-rectangle-in-histogram.md)
