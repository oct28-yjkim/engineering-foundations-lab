# Linked List Cycle · 한 바퀴 차이로 순환 알아내기

[LeetCode 141](https://leetcode.com/problems/linked-list-cycle/) · Easy · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 25 / 100

## 풀어볼 문제

다음 노드를 따라가다 이전 노드로 돌아오는 연결 리스트인지 판정합니다.

## 풀이 원리

느린 포인터는 한 칸, 빠른 포인터는 두 칸 이동합니다. 둘이 고리에 들어가면 상대 거리가 한 번에 한 칸씩 바뀌므로 고리 길이 이내에 만납니다.

### 손으로 따라가기

1→2→3에서 3이 2로 돌아가면 첫 이동 뒤 위치는 2와 3입니다. 다음에는 둘 다 3입니다.

## Python 3 풀이

[실행 파일](025-linked-list-cycle.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

출발할 때 두 위치가 같은 것은 증거가 아닙니다. 첫 이동 뒤에 검사합니다.

<!-- lc:checks -->

[← Palindrome Linked List](../07-list/024-palindrome-linked-list.md) · [100문제 목차](../README.md#topic-7) · [→ Linked List Cycle II](../07-list/026-linked-list-cycle-ii.md)
