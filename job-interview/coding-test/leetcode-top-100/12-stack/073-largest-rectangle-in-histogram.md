# Largest Rectangle in Histogram · 막대가 낮아질 때 직사각형 폭 확정하기

[LeetCode 84](https://leetcode.com/problems/largest-rectangle-in-histogram/) · Hard · [유형별 목차](../README.md#topic-12) · 스택 · 73 / 100

## 풀어볼 문제

폭 1인 막대가 나란히 있는 히스토그램에서 가능한 직사각형 최대 면적을 구합니다.

## 풀이 원리

스택에는 시작 위치와 높이를 오름차순으로 둡니다. 더 낮은 막대가 나타나면 높은 후보는 그 직전에서 끝납니다. 새 높이는 방금 꺼낸 후보의 시작점까지 왼쪽으로 확장할 수 있습니다.

### 손으로 따라가기

[3, 2, 4]에서 2는 3을 꺼내고 시작점 0을 이어받습니다. 끝에서 높이 2로 세 칸을 덮어 넓이 6을 얻습니다.

## Python 3 풀이

[실행 파일](073-largest-rectangle-in-histogram.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(n) |

## 놓치기 쉬운 경우

오름차순으로 끝나면 자연스럽게 꺼낼 기회가 없습니다. 끝에 가상의 높이 0을 읽습니다.

<!-- lc:checks -->

[← Daily Temperatures](../12-stack/072-daily-temperatures.md) · [100문제 목차](../README.md#topic-12) · [→ Kth Largest Element in an Array](../13-heap/074-kth-largest-element-in-an-array.md)
