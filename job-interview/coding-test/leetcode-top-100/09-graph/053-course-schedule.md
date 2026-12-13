# Course Schedule · 선수 과목이 없는 강의부터 지우기

[LeetCode 207](https://leetcode.com/problems/course-schedule/) · Medium · [유형별 목차](../README.md#topic-9) · 그래프 · 53 / 100

## 풀어볼 문제

각 쌍 [a,b]는 a를 듣기 전에 b가 필요하다는 뜻입니다. 모든 강의를 이수할 수 있는지 판정합니다.

## 풀이 원리

b에서 a로 간선을 긋고 남은 선수 과목 수를 셉니다. 필요한 수가 0인 과목을 꺼내 후속 과목의 수를 하나 줄입니다. 남은 과목이 있는데 시작점이 없다면 선수 관계가 순환합니다.

### 손으로 따라가기

[1,0], [2,0], [2,1]에서는 0을 마치면 1이 열립니다. 1을 마친 뒤에야 2의 남은 조건이 0이 됩니다.

## Python 3 풀이

[실행 파일](053-course-schedule.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(V+E), 과목 V개와 조건 E개 | O(V+E) |

## 놓치기 쉬운 경우

다른 강의와 무관한 과목도 처음에 큐에 넣어야 완료 수가 맞습니다.

<!-- lc:checks -->

[← Rotting Oranges](../09-graph/052-rotting-oranges.md) · [100문제 목차](../README.md#topic-9) · [→ Implement Trie (Prefix Tree)](../09-graph/054-implement-trie-prefix-tree.md)
