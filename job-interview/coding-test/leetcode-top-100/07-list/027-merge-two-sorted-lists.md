# Merge Two Sorted Lists · 두 줄의 맨 앞에서 작은 노드 고르기

[LeetCode 21](https://leetcode.com/problems/merge-two-sorted-lists/) · Easy · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 27 / 100

## 풀어볼 문제

오름차순 연결 리스트 두 개를 기존 노드를 사용해 한 줄로 합칩니다.

## 풀이 원리

각 줄의 최소값은 맨 앞에 있습니다. 두 머리 중 작은 노드를 결과 꼬리에 붙이고 해당 줄만 전진시킵니다. 한쪽이 끝나면 다른 줄 전체를 붙입니다.

### 손으로 따라가기

1→6과 2→3을 합치면 1, 2, 3을 차례로 고릅니다. 6이 남아 마지막에 붙습니다.

## Python 3 풀이

[실행 파일](027-merge-two-sorted-lists.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(m+n) | O(1) |

## 놓치기 쉬운 경우

임시 머리의 값은 출력에 포함되지 않습니다. dummy.next부터 반환합니다.

<!-- lc:checks -->

[← Linked List Cycle II](../07-list/026-linked-list-cycle-ii.md) · [100문제 목차](../README.md#topic-7) · [→ Add Two Numbers](../07-list/028-add-two-numbers.md)
