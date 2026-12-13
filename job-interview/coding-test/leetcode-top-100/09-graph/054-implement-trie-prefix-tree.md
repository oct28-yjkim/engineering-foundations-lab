# Implement Trie (Prefix Tree) · 접두사와 완성된 단어 구분하기

[LeetCode 208](https://leetcode.com/problems/implement-trie-prefix-tree/) · Medium · [유형별 목차](../README.md#topic-9) · 그래프 · 54 / 100

## 풀어볼 문제

단어를 추가하고 정확한 단어 검색과 접두사 검색을 지원하는 Trie를 구현합니다.

## 풀이 원리

각 사전은 다음 한 글자에서 자식 사전으로 이어집니다. 공통 접두사는 같은 경로를 쓰고 단어가 끝나는 곳에만 별도 표식을 둡니다.

### 손으로 따라가기

book을 넣으면 boo까지 갈 수 있지만 종료 표식은 k 뒤에만 있습니다. boo를 추가하면 o 뒤에도 표식이 생깁니다.

## Python 3 풀이

[실행 파일](054-implement-trie-prefix-tree.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| 연산당 평균 O(L), 입력 길이 L | 저장 O(P), 서로 다른 접두사 P개 |

## 놓치기 쉬운 경우

짧은 단어를 추가할 때 기존 자식 사전을 덮어쓰면 먼저 넣은 긴 단어가 사라집니다.

<!-- lc:checks -->

[← Course Schedule](../09-graph/053-course-schedule.md) · [100문제 목차](../README.md#topic-9) · [→ Permutations](../10-backtracking/055-permutations.md)
