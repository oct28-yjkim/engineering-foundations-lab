# Binary Tree Inorder Traversal · 왼쪽을 마친 뒤 부모로 돌아오기

[LeetCode 94](https://leetcode.com/problems/binary-tree-inorder-traversal/) · Easy · [유형별 목차](../README.md#topic-8) · 이진 트리 · 36 / 100

## 풀어볼 문제

이진 트리를 왼쪽, 현재 노드, 오른쪽 순으로 읽어 값 목록을 만듭니다.

## 풀이 원리

왼쪽으로 내려가며 아직 읽지 않은 부모를 스택에 둡니다. 더 내려갈 수 없을 때 맨 위를 꺼내 읽고 오른쪽으로 이동하면 재귀의 복귀 순서를 재현합니다.

### 손으로 따라가기

루트 4의 왼쪽이 2이고 2의 오른쪽이 3이면 먼저 2를 꺼냅니다. 3을 읽은 뒤 4로 돌아와 [2, 3, 4]가 됩니다.

## Python 3 풀이

[실행 파일](036-binary-tree-inorder-traversal.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(h), 높이 h |

## 놓치기 쉬운 경우

현재 노드가 없어도 기다리는 부모가 남아 있을 수 있습니다. 두 상태가 모두 비어야 끝냅니다.

<!-- lc:checks -->

[← LRU Cache](../07-list/035-lru-cache.md) · [100문제 목차](../README.md#topic-8) · [→ Maximum Depth of Binary Tree](../08-tree/037-maximum-depth-of-binary-tree.md)
