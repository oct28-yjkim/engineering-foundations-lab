# Maximum Depth of Binary Tree · 가장 깊은 잎의 층수 세기

[LeetCode 104](https://leetcode.com/problems/maximum-depth-of-binary-tree/) · Easy · [유형별 목차](../README.md#topic-8) · 이진 트리 · 37 / 100

## 풀어볼 문제

루트에서 잎까지 가장 긴 경로의 노드 수를 구합니다.

## 풀이 원리

스택에 노드와 깊이를 함께 저장합니다. 자식의 깊이는 부모보다 정확히 1 크므로 가장 큰 기록이 최대 깊이입니다.

### 손으로 따라가기

루트 8 아래에 2와 9가 있고 2 아래에 1이 있으면 8, 2, 1을 거쳐 깊이 3입니다.

## Python 3 풀이

[실행 파일](037-maximum-depth-of-binary-tree.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(h), 높이 h |

## 놓치기 쉬운 경우

루트 하나는 깊이 1입니다. 간선 수를 묻는 지름 문제와 기준이 다릅니다.

<!-- lc:checks -->

[← Binary Tree Inorder Traversal](../08-tree/036-binary-tree-inorder-traversal.md) · [100문제 목차](../README.md#topic-8) · [→ Invert Binary Tree](../08-tree/038-invert-binary-tree.md)
