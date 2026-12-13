# Swap Nodes in Pairs · 값을 건드리지 않고 이웃 노드 교환하기

[LeetCode 24](https://leetcode.com/problems/swap-nodes-in-pairs/) · Medium · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 30 / 100

## 풀어볼 문제

두 노드씩 묶어 실제 연결 순서를 바꿉니다. 마지막 한 개는 그대로 둡니다.

## 풀이 원리

매번 직전 꼬리 prev를 기준으로 a와 b를 꺼냅니다. a를 다음 묶음에 이어 두고 b를 a 앞에 놓습니다. 다음 묶음의 직전 꼬리는 a입니다.

### 손으로 따라가기

1→2→3→4→5를 2→1→3→4→5로 바꿉니다. 1 뒤의 두 칸을 바꾸면 2→1→4→3→5입니다.

## Python 3 풀이

[실행 파일](030-swap-nodes-in-pairs.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

숫자만 바꾸면 노드 정체성이 바뀌지 않습니다. 테스트에서 원래 두 번째 객체가 새 머리인지 봅니다.

<!-- lc:checks -->

[← Remove Nth Node From End of List](../07-list/029-remove-nth-node-from-end-of-list.md) · [100문제 목차](../README.md#topic-7) · [→ Reverse Nodes in k-Group](../07-list/031-reverse-nodes-in-k-group.md)
