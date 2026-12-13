# Binary Tree Right Side View · 오른쪽에서 처음 보이는 값 기록하기

[LeetCode 199](https://leetcode.com/problems/binary-tree-right-side-view/) · Medium · [유형별 목차](../README.md#topic-8) · 이진 트리 · 45 / 100

## 풀어볼 문제

트리를 오른쪽에서 볼 때 층마다 보이는 한 노드의 값을 위에서부터 구합니다.

## 풀이 원리

스택에 왼쪽을 먼저 넣어 오른쪽을 먼저 방문합니다. 깊이가 현재 결과 길이와 같다면 해당 층에 처음 도달했으므로 그 값을 기록합니다.

### 손으로 따라가기

루트 1 아래 2와 3이 있고 2의 왼쪽에만 4가 있다면 먼저 1, 3을 봅니다. 더 깊은 곳에서는 4가 보여 [1, 3, 4]입니다.

## Python 3 풀이

[실행 파일](045-binary-tree-right-side-view.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(h), 높이 h |

## 놓치기 쉬운 경우

오른쪽 자식만 계속 따라가면 왼쪽에서 더 깊게 뻗은 가지를 놓칩니다.

<!-- lc:checks -->

[← Kth Smallest Element in a BST](../08-tree/044-kth-smallest-element-in-a-bst.md) · [100문제 목차](../README.md#topic-8) · [→ Flatten Binary Tree to Linked List](../08-tree/046-flatten-binary-tree-to-linked-list.md)
