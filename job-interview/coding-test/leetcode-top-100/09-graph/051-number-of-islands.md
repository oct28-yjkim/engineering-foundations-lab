# Number of Islands · 이미 방문한 육지를 다시 세지 않기

[LeetCode 200](https://leetcode.com/problems/number-of-islands/) · Medium · [유형별 목차](../README.md#topic-9) · 그래프 · 51 / 100

## 풀어볼 문제

문자 1은 땅, 0은 물입니다. 위아래와 좌우로 연결된 섬 수를 셉니다.

## 풀이 원리

처음 보는 땅에서 섬 수를 하나 올립니다. 스택으로 연결된 육지를 전부 찾아 물로 바꾸면 같은 섬에서 탐색을 두 번 시작하지 않습니다.

### 손으로 따라가기

두 줄이 110과 001이면 첫째 줄 두 칸은 한 섬입니다. 아래쪽 마지막 칸은 대각선으로만 닿아 두 번째 섬입니다.

## Python 3 풀이

[실행 파일](051-number-of-islands.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(mn) | O(mn) 스택 |

## 놓치기 쉬운 경우

숫자 1과 문자 1을 구별합니다. 원본이 필요하면 각 행을 복제해 전달하세요.

<!-- lc:checks -->

[← Binary Tree Maximum Path Sum](../08-tree/050-binary-tree-maximum-path-sum.md) · [100문제 목차](../README.md#topic-9) · [→ Rotting Oranges](../09-graph/052-rotting-oranges.md)
