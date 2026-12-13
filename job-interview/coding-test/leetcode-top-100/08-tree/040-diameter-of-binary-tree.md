# Diameter of Binary Tree · 루트를 지나지 않는 가장 긴 경로

[LeetCode 543](https://leetcode.com/problems/diameter-of-binary-tree/) · Easy · [유형별 목차](../README.md#topic-8) · 이진 트리 · 40 / 100

## 풀어볼 문제

이진 트리의 두 노드를 잇는 경로 중 가장 긴 경로의 간선 수를 구합니다.

## 풀이 원리

자식부터 높이를 기록합니다. 어떤 노드를 가장 높은 지점으로 지나는 최장 길이는 왼쪽과 오른쪽 자식의 높이 합입니다. 부모에게는 두 길 중 긴 쪽 하나만 이어 줍니다.

### 손으로 따라가기

루트의 왼쪽 자식 아래로 양쪽에 두 칸짜리 가지가 있습니다. 두 잎 사이는 4칸이고 루트에서 잎까지는 3칸입니다.

## Python 3 풀이

[실행 파일](040-diameter-of-binary-tree.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(n) 높이 표 |

## 놓치기 쉬운 경우

루트에서 한 번만 계산하면 아래쪽에서 갈라지는 경로를 놓칩니다. 잎 하나의 지름은 0입니다.

<!-- lc:checks -->

[← Symmetric Tree](../08-tree/039-symmetric-tree.md) · [100문제 목차](../README.md#topic-8) · [→ Binary Tree Level Order Traversal](../08-tree/041-binary-tree-level-order-traversal.md)
