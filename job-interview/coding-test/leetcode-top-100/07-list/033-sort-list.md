# Sort List · 중간을 끊고 두 정렬 결과 합치기

[LeetCode 148](https://leetcode.com/problems/sort-list/) · Medium · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 33 / 100

## 풀어볼 문제

단일 연결 리스트를 값의 오름차순으로 정렬합니다.

## 풀이 원리

빠른 포인터를 한 칸 앞에서 출발시켜 왼쪽의 마지막을 찾습니다. 두 리스트로 끊어 재귀 정렬한 뒤 더 작은 머리부터 이어 붙입니다. 각 단계에서 전체 노드를 한 번씩 훑습니다.

### 손으로 따라가기

4→1→3을 4→1과 3으로 나눕니다. 왼쪽이 1→4로 정렬되면 1, 3, 4 순서로 합칩니다.

## Python 3 풀이

[실행 파일](033-sort-list.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n log n) | O(log n) 호출 스택 |

## 놓치기 쉬운 경우

길이 2에서 왼쪽이 그대로 남으면 재귀가 끝나지 않습니다. 자른 뒤 양쪽이 모두 짧아졌는지 확인합니다.

<!-- lc:checks -->

[← Copy List with Random Pointer](../07-list/032-copy-list-with-random-pointer.md) · [100문제 목차](../README.md#topic-7) · [→ Merge k Sorted Lists](../07-list/034-merge-k-sorted-lists.md)
