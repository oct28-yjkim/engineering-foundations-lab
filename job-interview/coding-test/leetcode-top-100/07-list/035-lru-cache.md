# LRU Cache · 조회할 때마다 퇴출 순서 갱신하기

[LeetCode 146](https://leetcode.com/problems/lru-cache/) · Medium · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 35 / 100

## 풀어볼 문제

get은 없는 키에 -1을 반환합니다. put으로 용량을 넘기면 마지막 사용이 가장 오래된 항목을 내보냅니다. 두 연산 모두 평균 상수 시간이 목표입니다.

## 풀이 원리

OrderedDict의 왼쪽을 오래된 쪽으로 정합니다. 읽거나 쓰면 해당 키를 오른쪽 끝으로 옮깁니다. 제한을 넘기면 왼쪽 하나만 제거합니다.

### 손으로 따라가기

용량 2에 키 1과 2를 넣고 1을 읽으면 순서는 2, 1입니다. 3을 넣을 때 2가 사라집니다.

## Python 3 풀이

[실행 파일](035-lru-cache.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| get과 put 각각 평균 O(1) | O(용량) |

## 놓치기 쉬운 경우

기존 키의 값만 바꿔도 사용 순서를 갱신해야 합니다. 직접 구현한다면 키에서 이중 연결 리스트 노드로 가는 사전을 둡니다.

<!-- lc:checks -->

[← Merge k Sorted Lists](../07-list/034-merge-k-sorted-lists.md) · [100문제 목차](../README.md#topic-7) · [→ Binary Tree Inorder Traversal](../08-tree/036-binary-tree-inorder-traversal.md)
