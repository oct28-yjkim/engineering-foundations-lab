# Merge k Sorted Lists · 정렬된 k개 목록의 가장 작은 머리 찾기

[LeetCode 23](https://leetcode.com/problems/merge-k-sorted-lists/) · Hard · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 34 / 100

## 풀어볼 문제

여러 오름차순 연결 리스트를 한 줄로 합칩니다. 빈 리스트가 섞일 수 있습니다.

## 풀이 원리

각 줄에서 아직 쓰지 않은 첫 노드만 최소 힙에 둡니다. 전체 최소는 반드시 그중 하나입니다. 꺼낸 줄에서만 다음 노드를 보충합니다.

### 손으로 따라가기

1→8, 1→3, 4에서 처음 후보는 1, 1, 4입니다. 첫째 줄을 뽑고 8을 넣으면 다음 최소는 둘째 줄의 1입니다.

## Python 3 풀이

[실행 파일](034-merge-k-sorted-lists.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(k + N log(k+1)), 총 노드 N개 | O(k) |

## 놓치기 쉬운 경우

같은 값이 있으면 힙이 노드 자체를 비교할 수 있습니다. 동시에 한 줄당 후보가 하나이므로 줄 번호로 동점을 풉니다.

<!-- lc:checks -->

[← Sort List](../07-list/033-sort-list.md) · [100문제 목차](../README.md#topic-7) · [→ LRU Cache](../07-list/035-lru-cache.md)
