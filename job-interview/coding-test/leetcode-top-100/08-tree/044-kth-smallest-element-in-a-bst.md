# Kth Smallest Element in a BST · 정렬 순서로 k번째에서 멈추기

[LeetCode 230](https://leetcode.com/problems/kth-smallest-element-in-a-bst/) · Medium · [유형별 목차](../README.md#topic-8) · 이진 트리 · 44 / 100

## 풀어볼 문제

이진 탐색 트리에서 k번째로 작은 값을 찾습니다. 순위는 1부터입니다.

## 풀이 원리

중위 순회는 왼쪽의 작은 키를 먼저 꺼냅니다. 스택에서 꺼낼 때마다 순위를 하나 소비하면 k가 0이 되는 순간 남은 오른쪽은 볼 필요가 없습니다.

### 손으로 따라가기

루트 5와 왼쪽 2, 그 오른쪽 4가 있으면 2 다음에 4가 나옵니다. k가 2면 5를 읽기 전에 멈춥니다.

## Python 3 풀이

[실행 파일](044-kth-smallest-element-in-a-bst.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(h+k), 높이 h | O(h) |

## 놓치기 쉬운 경우

스택에 넣는 시점에는 왼쪽 값이 아직 남아 있습니다. 꺼낼 때 순위를 셉니다.

<!-- lc:checks -->

[← Validate Binary Search Tree](../08-tree/043-validate-binary-search-tree.md) · [100문제 목차](../README.md#topic-8) · [→ Binary Tree Right Side View](../08-tree/045-binary-tree-right-side-view.md)
