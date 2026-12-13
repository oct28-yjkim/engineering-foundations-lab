# Invert Binary Tree · 모든 갈림길의 왼쪽과 오른쪽 바꾸기

[LeetCode 226](https://leetcode.com/problems/invert-binary-tree/) · Easy · [유형별 목차](../README.md#topic-8) · 이진 트리 · 38 / 100

## 풀어볼 문제

이진 트리를 좌우로 뒤집고 바뀐 루트를 반환합니다.

## 풀이 원리

각 노드의 두 자식 참조를 교환하고 남아 있는 두 자식도 스택에 넣습니다. 트리에서 각 노드는 부모가 하나이므로 각 갈림길은 한 번만 바뀝니다.

### 손으로 따라가기

4의 왼쪽 2 아래 왼쪽에 1이 있습니다. 뒤집으면 2는 4의 오른쪽으로, 1은 2의 오른쪽으로 갑니다.

## Python 3 풀이

[실행 파일](038-invert-binary-tree.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(h), 높이 h |

## 놓치기 쉬운 경우

루트의 자식만 바꾸면 깊은 층의 방향이 남아 있습니다. 두 번 뒤집어 원래 구조가 되는지 확인합니다.

<!-- lc:checks -->

[← Maximum Depth of Binary Tree](../08-tree/037-maximum-depth-of-binary-tree.md) · [100문제 목차](../README.md#topic-8) · [→ Symmetric Tree](../08-tree/039-symmetric-tree.md)
