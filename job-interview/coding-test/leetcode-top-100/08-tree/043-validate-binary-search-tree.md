# Validate Binary Search Tree · 조상이 정한 범위까지 확인하기

[LeetCode 98](https://leetcode.com/problems/validate-binary-search-tree/) · Medium · [유형별 목차](../README.md#topic-8) · 이진 트리 · 43 / 100

## 풀어볼 문제

모든 노드에서 왼쪽 전체가 작고 오른쪽 전체가 큰지 판정합니다.

## 풀이 원리

노드마다 허용되는 열린 구간을 전합니다. 왼쪽으로 갈 때 상한을, 오른쪽으로 갈 때 하한을 현재 값으로 바꿉니다. 유지한 반대쪽 경계가 먼 조상의 조건까지 전달합니다.

### 손으로 따라가기

루트 8의 왼쪽 3 아래 오른쪽에 10이 있으면 허용 범위는 3 초과 8 미만입니다. 10은 부모와의 관계만 맞습니다.

## Python 3 풀이

[실행 파일](043-validate-binary-search-tree.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(h), 높이 h |

## 놓치기 쉬운 경우

경계와 같은 값도 허용하면 중복 키를 통과시킵니다.

<!-- lc:checks -->

[← Convert Sorted Array to Binary Search Tree](../08-tree/042-convert-sorted-array-to-binary-search-tree.md) · [100문제 목차](../README.md#topic-8) · [→ Kth Smallest Element in a BST](../08-tree/044-kth-smallest-element-in-a-bst.md)
