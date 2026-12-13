# Binary Tree Maximum Path Sum · 부모에게 넘길 가지와 완성된 경로 구분하기

[LeetCode 124](https://leetcode.com/problems/binary-tree-maximum-path-sum/) · Hard · [유형별 목차](../README.md#topic-8) · 이진 트리 · 50 / 100

## 풀어볼 문제

어디서든 시작하고 끝날 수 있는 비어 있지 않은 단순 경로의 최대 합을 구합니다.

## 풀이 원리

자식부터 계산합니다. 현재 노드에서 경로를 완성한다면 양쪽의 양수 기여분을 다 쓸 수 있습니다. 부모까지 연장하려면 한쪽만 선택해야 노드를 두 번 지나지 않습니다.

### 손으로 따라가기

루트 -4의 왼쪽 5에 두 자식 2, 3이 있다면 2→5→3의 합은 10입니다. 위로 전달할 값은 5+3인 8입니다.

## Python 3 풀이

[실행 파일](050-binary-tree-maximum-path-sum.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(n) |

## 놓치기 쉬운 경우

음수 가지를 버려도 현재 노드는 포함합니다. 모두 음수일 때 정답 초기값 0은 틀립니다.

<!-- lc:checks -->

[← Lowest Common Ancestor of a Binary Tree](../08-tree/049-lowest-common-ancestor-of-a-binary-tree.md) · [100문제 목차](../README.md#topic-8) · [→ Number of Islands](../09-graph/051-number-of-islands.md)
