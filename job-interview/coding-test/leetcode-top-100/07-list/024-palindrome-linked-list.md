# Palindrome Linked List · 뒤쪽 절반만 뒤집어 대칭 확인하기

[LeetCode 234](https://leetcode.com/problems/palindrome-linked-list/) · Easy · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 24 / 100

## 풀어볼 문제

연결 리스트의 값을 양쪽에서 읽었을 때 같은지 확인하고 링크를 원래대로 복원합니다.

## 풀이 원리

한 칸과 두 칸씩 가는 포인터로 앞 절반의 마지막 노드를 찾습니다. 뒤 절반을 뒤집어 양쪽 끝부터 비교하고 다시 뒤집습니다.

### 손으로 따라가기

1→4→8→4→1에서는 가운데 8 다음의 4→1을 1→4로 돌립니다. 비교할 두 쌍이 모두 같습니다.

## Python 3 풀이

[실행 파일](024-palindrome-linked-list.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

첫 불일치에서 곧바로 반환하면 뒤쪽 링크가 바뀐 채로 남을 수 있습니다.

<!-- lc:checks -->

[← Reverse Linked List](../07-list/023-reverse-linked-list.md) · [100문제 목차](../README.md#topic-7) · [→ Linked List Cycle](../07-list/025-linked-list-cycle.md)
