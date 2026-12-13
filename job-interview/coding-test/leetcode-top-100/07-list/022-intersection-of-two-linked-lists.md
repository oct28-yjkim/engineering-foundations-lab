# Intersection of Two Linked Lists · 두 경로를 바꿔 타고 공통 노드 찾기

[LeetCode 160](https://leetcode.com/problems/intersection-of-two-linked-lists/) · Easy · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 22 / 100

## 풀어볼 문제

두 연결 리스트가 처음 만나는 노드 자체를 반환합니다. 공유하는 꼬리가 없으면 None입니다.

## 풀이 원리

첫 포인터는 A를 지나 B로, 다른 포인터는 B를 지나 A로 갑니다. A와 B의 공통 부분 전까지 각각 a개와 b개, 공통 구간에는 c개의 노드가 있다고 합시다. 한 포인터가 a+c+b개를 지나는 동안 다른 쪽은 b+c+a개를 지납니다. 양쪽 길이가 같아져 공통 지점에서 만납니다. 공통 구간이 없으면 둘 다 None에 도착합니다.

### 손으로 따라가기

A가 1→2→9이고 B가 3→9이며 마지막 9를 공유합니다. 출발점을 바꾼 뒤 둘 다 앞부분 세 칸과 공유 꼬리 한 칸을 지난 상태에서 같은 9에 도착합니다.

## Python 3 풀이

[실행 파일](022-intersection-of-two-linked-lists.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(m+n) | O(1) |

## 놓치기 쉬운 경우

값 9가 같아도 별개 노드일 수 있습니다. 객체의 동일성을 비교하세요.

<!-- lc:checks -->

[← Search a 2D Matrix II](../06-matrix/021-search-a-2d-matrix-ii.md) · [100문제 목차](../README.md#topic-7) · [→ Reverse Linked List](../07-list/023-reverse-linked-list.md)
