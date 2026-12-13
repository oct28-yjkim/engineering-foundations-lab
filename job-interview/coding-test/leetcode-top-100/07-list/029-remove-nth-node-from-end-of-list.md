# Remove Nth Node From End of List · 끝에서 n번째 바로 앞에 멈추기

[LeetCode 19](https://leetcode.com/problems/remove-nth-node-from-end-of-list/) · Medium · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 29 / 100

## 풀어볼 문제

뒤에서 n번째 노드를 제거합니다. n은 1 이상이며 리스트 길이 L을 넘지 않습니다.

## 풀이 원리

임시 머리에서 빠른 포인터만 n칸 먼저 보냅니다. 그 뒤 둘이 나란히 움직여 빠른 쪽이 꼬리에 닿으면 느린 쪽은 삭제할 노드 바로 앞입니다.

### 손으로 따라가기

4→5→6에서 n이 2이면 빠른 쪽이 5부터 시작합니다. 한 번 움직이면 느린 쪽은 4이고 5를 건너뛰어 6에 잇습니다.

## Python 3 풀이

[실행 파일](029-remove-nth-node-from-end-of-list.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(L) | O(1) |

## 놓치기 쉬운 경우

첫 노드도 삭제할 수 있으므로 항상 임시 머리의 다음을 돌려줍니다.

<!-- lc:checks -->

[← Add Two Numbers](../07-list/028-add-two-numbers.md) · [100문제 목차](../README.md#topic-7) · [→ Swap Nodes in Pairs](../07-list/030-swap-nodes-in-pairs.md)
