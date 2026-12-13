# Linked List Cycle II · 고리의 입구를 찾는 두 번째 출발

[LeetCode 142](https://leetcode.com/problems/linked-list-cycle-ii/) · Medium · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 26 / 100

## 풀어볼 문제

연결 리스트에 순환이 있으면 처음 고리에 들어가는 노드를, 없으면 None을 반환합니다.

## 풀이 원리

한 칸과 두 칸씩 걷다 만나면 느린 쪽이 걸은 거리 d는 고리 길이의 배수입니다. 입구까지의 거리가 a라면 만난 곳에서 a칸 더 간 위치는 출발점에서 d+a칸 간 곳이므로 입구입니다.

### 손으로 따라가기

1→2→3→4에서 4가 2를 가리키면 두 포인터가 처음 만나는 곳은 4입니다. 머리 1과 4에서 한 칸씩 가면 2에서 만납니다.

## Python 3 풀이

[실행 파일](026-linked-list-cycle-ii.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

첫 만남은 고리 안 어디서든 일어날 수 있습니다. 두 번째 단계에서는 속도를 같게 맞춥니다.

<!-- lc:checks -->

[← Linked List Cycle](../07-list/025-linked-list-cycle.md) · [100문제 목차](../README.md#topic-7) · [→ Merge Two Sorted Lists](../07-list/027-merge-two-sorted-lists.md)
