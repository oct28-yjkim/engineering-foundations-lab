# Flatten Binary Tree to Linked List · 전위 순회 순서대로 오른쪽에 잇기

[LeetCode 114](https://leetcode.com/problems/flatten-binary-tree-to-linked-list/) · Medium · [유형별 목차](../README.md#topic-8) · 이진 트리 · 46 / 100

## 풀어볼 문제

새 노드 없이 루트, 왼쪽, 오른쪽 순서로 노드를 잇습니다. 모든 왼쪽 링크를 비웁니다.

## 풀이 원리

스택에 기존 오른쪽과 왼쪽을 차례로 넣어 다음 방문 순서를 확보합니다. 노드를 꺼낼 때마다 직전 노드의 오른쪽을 지금 노드로 바꿉니다.

### 손으로 따라가기

1 아래 2, 3이 있고 2 아래 4가 있으면 3이 스택에서 기다리는 동안 2와 4를 먼저 꺼냅니다. 결과는 1→2→4→3입니다.

## Python 3 풀이

[실행 파일](046-flatten-binary-tree-to-linked-list.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(h), 높이 h |

## 놓치기 쉬운 경우

왼쪽만 연결하고 원래 오른쪽을 보관하지 않으면 오른쪽 서브트리가 사라집니다.

<!-- lc:checks -->

[← Binary Tree Right Side View](../08-tree/045-binary-tree-right-side-view.md) · [100문제 목차](../README.md#topic-8) · [→ Construct Binary Tree from Preorder and Inorder Traversal](../08-tree/047-construct-binary-tree-from-preorder-and-inorder-traversal.md)
