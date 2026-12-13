# Reverse Nodes in k-Group · 완성된 k개 묶음만 뒤집기

[LeetCode 25](https://leetcode.com/problems/reverse-nodes-in-k-group/) · Hard · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 31 / 100

## 풀어볼 문제

연결 리스트를 앞에서 k개씩 뒤집고 k개 미만인 마지막 묶음은 보존합니다.

## 풀이 원리

묶음 끝을 먼저 찾아 k개가 확보된 경우에만 뒤집습니다. 다음 묶음의 머리를 첫 연결 대상으로 두면 원래 첫 노드가 뒤집힌 묶음의 꼬리가 되면서 뒤쪽과 이어집니다.

### 손으로 따라가기

1→2→3→4→5에서 k가 3이면 4를 먼저 기억합니다. 1을 4에 연결하고 2, 3을 앞에 붙입니다. 남은 4→5는 건드리지 않습니다.

## Python 3 풀이

[실행 파일](031-reverse-nodes-in-k-group.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

뒤집기 중에는 원래 끝의 next도 바뀝니다. 끝 뒤의 경계를 별도 변수에 저장하세요.

<!-- lc:checks -->

[← Swap Nodes in Pairs](../07-list/030-swap-nodes-in-pairs.md) · [100문제 목차](../README.md#topic-7) · [→ Copy List with Random Pointer](../07-list/032-copy-list-with-random-pointer.md)
