# Kth Largest Element in an Array · 큰 값 k개만 남겨 순위 찾기

[LeetCode 215](https://leetcode.com/problems/kth-largest-element-in-an-array/) · Medium · [유형별 목차](../README.md#topic-13) · 힙 · 74 / 100

## 풀어볼 문제

같은 값도 각각 한 자리로 세어 k번째 큰 수를 구합니다.

## 풀이 원리

지금까지 본 큰 값 k개를 최소 힙에 보관합니다. 새 값이 힙의 최소보다 작거나 같으면 경계가 바뀌지 않습니다. 더 크면 최소를 교체합니다. 끝에서 힙 꼭대기가 순위의 경계입니다.

### 손으로 따라가기

[4, 9, 9, 1]에서 k가 2이면 먼저 4와 9를 담습니다. 다음 9가 4를 밀어내 두 번째 큰 값도 9가 됩니다.

## Python 3 풀이

[실행 파일](074-kth-largest-element-in-an-array.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n log(k+1)) | O(k) |

## 놓치기 쉬운 경우

중복을 집합으로 없애면 순위가 바뀝니다.

<!-- lc:checks -->

[← Largest Rectangle in Histogram](../12-stack/073-largest-rectangle-in-histogram.md) · [100문제 목차](../README.md#topic-13) · [→ Top K Frequent Elements](../13-heap/075-top-k-frequent-elements.md)
