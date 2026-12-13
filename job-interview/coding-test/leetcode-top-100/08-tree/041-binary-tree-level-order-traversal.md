# Binary Tree Level Order Traversal · 큐의 길이로 층 경계 고정하기

[LeetCode 102](https://leetcode.com/problems/binary-tree-level-order-traversal/) · Medium · [유형별 목차](../README.md#topic-8) · 이진 트리 · 41 / 100

## 풀어볼 문제

루트부터 각 깊이의 노드 값을 왼쪽에서 오른쪽 순서로 묶습니다.

## 풀이 원리

한 층을 시작할 때 큐 크기만큼만 꺼냅니다. 처리 중 넣는 자식은 현재 층 뒤에 붙으므로 다음 반복의 시작에 정확히 다음 층만 남습니다.

### 손으로 따라가기

1의 자식이 2, 3이고 2의 자식이 4입니다. 두 번째 층을 시작할 때 큐 크기는 2이므로 4는 세 번째 목록에 들어갑니다.

## Python 3 풀이

[실행 파일](041-binary-tree-level-order-traversal.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(w), 최대 층 너비 w |

## 놓치기 쉬운 경우

안쪽에서 큐가 빌 때까지 꺼내면 모든 층이 한 줄로 합쳐집니다.

<!-- lc:checks -->

[← Diameter of Binary Tree](../08-tree/040-diameter-of-binary-tree.md) · [100문제 목차](../README.md#topic-8) · [→ Convert Sorted Array to Binary Search Tree](../08-tree/042-convert-sorted-array-to-binary-search-tree.md)
