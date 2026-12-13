# Search Insert Position · 목표보다 작지 않은 첫 위치 찾기

[LeetCode 35](https://leetcode.com/problems/search-insert-position/) · Easy · [유형별 목차](../README.md#topic-11) · 이분 탐색 · 63 / 100

## 풀어볼 문제

오름차순 배열에 목표값이 있으면 위치를, 없으면 정렬을 유지할 삽입 위치를 구합니다.

## 풀이 원리

왼쪽 경계 앞은 모두 목표보다 작고 오른쪽 경계부터는 모두 목표 이상입니다. 중간이 작으면 그 칸까지 지우고 나머지 경우에는 오른쪽 경계를 중간으로 내립니다.

### 손으로 따라가기

[2, 5, 9]에서 6을 찾으면 5까지 제외합니다. 9를 만나는 위치 2에서 두 경계가 겹칩니다.

## Python 3 풀이

[실행 파일](063-search-insert-position.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(log n) | O(1) |

## 놓치기 쉬운 경우

모든 값보다 큰 경우 답은 길이 n입니다. 처음부터 오른쪽 경계를 n으로 둡니다.

<!-- lc:checks -->

[← N-Queens](../10-backtracking/062-n-queens.md) · [100문제 목차](../README.md#topic-11) · [→ Search a 2D Matrix](../11-binary-search/064-search-a-2d-matrix.md)
