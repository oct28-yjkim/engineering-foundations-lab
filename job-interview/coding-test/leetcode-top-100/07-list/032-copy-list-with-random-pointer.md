# Copy List with Random Pointer · 임의의 연결까지 새 노드로 옮기기

[LeetCode 138](https://leetcode.com/problems/copy-list-with-random-pointer/) · Medium · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 32 / 100

## 풀어볼 문제

next 외에 임의의 노드를 가리키는 random이 있습니다. 원본과 노드를 공유하지 않는 깊은 사본을 만듭니다.

## 풀이 원리

첫 순회에서 원본 노드마다 새 객체를 하나 만듭니다. 두 번째 순회는 원래 화살표의 목적지를 대응표에서 찾아 새 화살표로 잇습니다. 아직 방문하지 않은 노드를 가리켜도 안전합니다.

### 손으로 따라가기

두 노드의 값이 모두 7이고 서로를 가리킵니다. 첫째와 둘째를 별개 키로 두면 새 노드 둘도 서로를 가리킵니다.

## Python 3 풀이

[실행 파일](032-copy-list-with-random-pointer.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| 평균 O(n) | O(n) |

## 놓치기 쉬운 경우

값을 키로 쓰면 같은 값이 합쳐집니다. 복제 후 random이 원본을 가리키지 않는지도 확인하세요.

<!-- lc:checks -->

[← Reverse Nodes in k-Group](../07-list/031-reverse-nodes-in-k-group.md) · [100문제 목차](../README.md#topic-7) · [→ Sort List](../07-list/033-sort-list.md)
