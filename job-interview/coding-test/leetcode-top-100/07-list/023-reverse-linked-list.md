# Reverse Linked List · 끊기 전에 다음 노드 저장하기

[LeetCode 206](https://leetcode.com/problems/reverse-linked-list/) · Easy · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 23 / 100

## 풀어볼 문제

단일 연결 리스트의 방향을 뒤집고 새 머리를 반환합니다.

## 풀이 원리

prev에는 뒤집기를 끝낸 구간의 머리를 둡니다. 현재 노드의 다음 위치를 보관한 뒤 링크를 prev 쪽으로 바꾸고 두 포인터를 전진시킵니다.

### 손으로 따라가기

2→5→7에서 2의 다음을 비우고 5를 2에 연결합니다. 마지막에 7이 5를 가리키면 7→5→2입니다.

## Python 3 풀이

[실행 파일](023-reverse-linked-list.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

링크를 바꾼 뒤 head.next로 이동하면 방금 처리한 쪽으로 되돌아갑니다.

<!-- lc:checks -->

[← Intersection of Two Linked Lists](../07-list/022-intersection-of-two-linked-lists.md) · [100문제 목차](../README.md#topic-7) · [→ Palindrome Linked List](../07-list/024-palindrome-linked-list.md)
