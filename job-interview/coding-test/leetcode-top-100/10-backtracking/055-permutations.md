# Permutations · 빈자리마다 아직 안 쓴 수 고르기

[LeetCode 46](https://leetcode.com/problems/permutations/) · Medium · [유형별 목차](../README.md#topic-10) · 백트래킹 · 55 / 100

## 풀어볼 문제

서로 다른 수를 정확히 한 번씩 쓰는 모든 순열을 만듭니다.

## 풀이 원리

현재 자리와 뒤쪽 후보를 교환해 앞부분을 확정합니다. 다음 자리의 탐색을 마치면 교환을 되돌립니다. 각 순열은 자기 첫 숫자에 해당하는 가지 한 곳에서만 만들어집니다.

### 손으로 따라가기

[2, 5, 8]에서 2를 고정하면 [2, 5, 8]과 [2, 8, 5]가 나옵니다. 첫 자리를 5와 8로 바꾼 가지도 두 개씩 나옵니다.

## Python 3 풀이

[실행 파일](055-permutations.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n·n!) | O(n), 결과 제외 |

## 놓치기 쉬운 경우

완성된 배열을 그대로 저장하면 나중에 복원할 때 이전 결과까지 바뀝니다. 사본을 저장합니다.

<!-- lc:checks -->

[← Implement Trie (Prefix Tree)](../09-graph/054-implement-trie-prefix-tree.md) · [100문제 목차](../README.md#topic-10) · [→ Subsets](../10-backtracking/056-subsets.md)
