# Path Sum III · 현재 가지에서만 누적합 세기

[LeetCode 437](https://leetcode.com/problems/path-sum-iii/) · Medium · [유형별 목차](../README.md#topic-8) · 이진 트리 · 48 / 100

## 풀어볼 문제

아무 노드에서 출발해 자식 방향으로 내려간 경로 중 합이 목표인 개수를 구합니다.

## 풀이 원리

현재까지 합에서 목표를 뺀 값이 조상 경로에 몇 번 있었는지 더합니다. 진입과 퇴장을 따로 스택에 넣고 가지를 떠날 때 해당 누적합을 빼면 형제의 경로가 섞이지 않습니다.

### 손으로 따라가기

루트 1과 두 자식 2, 2에서 목표가 3이면 루트부터 각 자식까지 두 길이 있습니다. 목표가 0이면 형제끼리 뺄 수 없으므로 답은 0입니다.

## Python 3 풀이

[실행 파일](048-path-sum-iii.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| 평균 O(n) | O(h), 높이 h |

## 놓치기 쉬운 경우

가지에서 돌아올 때 빈도를 복원하지 않으면 두 형제의 같은 누적합을 길이 있는 경로로 오인합니다.

<!-- lc:checks -->

[← Construct Binary Tree from Preorder and Inorder Traversal](../08-tree/047-construct-binary-tree-from-preorder-and-inorder-traversal.md) · [100문제 목차](../README.md#topic-8) · [→ Lowest Common Ancestor of a Binary Tree](../08-tree/049-lowest-common-ancestor-of-a-binary-tree.md)
