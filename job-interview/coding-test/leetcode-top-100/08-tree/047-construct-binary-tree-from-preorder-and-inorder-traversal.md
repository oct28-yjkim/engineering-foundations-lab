# Construct Binary Tree from Preorder and Inorder Traversal · 두 순회 기록에서 부모와 자식 복원하기

[LeetCode 105](https://leetcode.com/problems/construct-binary-tree-from-preorder-and-inorder-traversal/) · Medium · [유형별 목차](../README.md#topic-8) · 이진 트리 · 47 / 100

## 풀어볼 문제

값이 서로 다른 트리의 전위 순회와 중위 순회가 주어집니다. 원래 트리를 복원합니다.

## 풀이 원리

전위 순회의 다음 값은 새 노드입니다. 스택 꼭대기가 중위 순회의 다음 값과 다르면 아직 왼쪽이 남았습니다. 같으면 방문이 끝난 조상을 차례로 꺼낸 뒤 마지막으로 꺼낸 노드의 오른쪽에 붙입니다.

### 손으로 따라가기

전위 [4,2,3,6], 중위 [2,3,4,6]에서 2는 4의 왼쪽입니다. 2를 꺼내 3을 오른쪽에 놓고, 3과 4를 꺼내 6을 4의 오른쪽에 둡니다.

## Python 3 풀이

[실행 파일](047-construct-binary-tree-from-preorder-and-inorder-traversal.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(h), 결과 트리 제외 |

## 놓치기 쉬운 경우

하나만 꺼내면 여러 층을 한꺼번에 올라가는 6의 위치를 찾지 못합니다.

<!-- lc:checks -->

[← Flatten Binary Tree to Linked List](../08-tree/046-flatten-binary-tree-to-linked-list.md) · [100문제 목차](../README.md#topic-8) · [→ Path Sum III](../08-tree/048-path-sum-iii.md)
