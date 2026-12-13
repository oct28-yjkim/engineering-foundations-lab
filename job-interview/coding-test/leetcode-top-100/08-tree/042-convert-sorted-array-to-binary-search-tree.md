# Convert Sorted Array to Binary Search Tree · 정렬된 값의 중앙부터 트리 만들기

[LeetCode 108](https://leetcode.com/problems/convert-sorted-array-to-binary-search-tree/) · Easy · [유형별 목차](../README.md#topic-8) · 이진 트리 · 42 / 100

## 풀어볼 문제

서로 다른 오름차순 값을 높이 균형 이진 탐색 트리로 만듭니다.

## 풀이 원리

반열린 구간의 중앙값을 루트에 놓습니다. 작은 값과 큰 값이 양쪽으로 나뉘고 원소 수 차이가 최대 하나라 같은 규칙을 반복하면 두 높이 차이도 1 이하입니다.

### 손으로 따라가기

[1, 4, 6, 9]에서 6을 루트로 정합니다. 왼쪽 [1, 4]의 루트는 4이고 오른쪽은 9입니다.

## Python 3 풀이

[실행 파일](042-convert-sorted-array-to-binary-search-tree.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(log n) 재귀, 결과 트리 제외 |

## 놓치기 쉬운 경우

짝수 길이에는 정답 모양이 여러 개입니다. 중앙값을 다음 구간에 다시 넣지 마세요.

<!-- lc:checks -->

[← Binary Tree Level Order Traversal](../08-tree/041-binary-tree-level-order-traversal.md) · [100문제 목차](../README.md#topic-8) · [→ Validate Binary Search Tree](../08-tree/043-validate-binary-search-tree.md)
