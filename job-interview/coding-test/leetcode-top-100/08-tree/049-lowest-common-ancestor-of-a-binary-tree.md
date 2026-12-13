# Lowest Common Ancestor of a Binary Tree · 두 경로가 처음 합쳐지는 조상 찾기

[LeetCode 236](https://leetcode.com/problems/lowest-common-ancestor-of-a-binary-tree/) · Medium · [유형별 목차](../README.md#topic-8) · 이진 트리 · 49 / 100

## 풀어볼 문제

트리에 있는 두 노드 p와 q의 공통 조상 중 가장 깊은 노드를 구합니다. 자기 자신도 조상이 될 수 있습니다.

## 풀이 원리

두 노드를 찾을 때까지 부모를 기록합니다. p에서 루트까지의 경로를 집합으로 만들고 q에서 거꾸로 오릅니다. 처음 만나는 공통 노드보다 아래에는 공통 조상이 없습니다.

### 손으로 따라가기

2 아래에 1과 3이 있고 2의 부모가 8입니다. 1의 조상 집합은 1, 2, 8이고 3에서 올라가 처음 만나는 값은 2입니다.

## Python 3 풀이

[실행 파일](049-lowest-common-ancestor-of-a-binary-tree.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(n) |

## 놓치기 쉬운 경우

p가 q의 부모일 수 있습니다. p 자신의 위치부터 집합에 넣습니다.

<!-- lc:checks -->

[← Path Sum III](../08-tree/048-path-sum-iii.md) · [100문제 목차](../README.md#topic-8) · [→ Binary Tree Maximum Path Sum](../08-tree/050-binary-tree-maximum-path-sum.md)
