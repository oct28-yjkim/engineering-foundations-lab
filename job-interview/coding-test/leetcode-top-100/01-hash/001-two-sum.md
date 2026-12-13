# Two Sum · 같은 숫자도 서로 다른 두 칸으로 보기

[LeetCode 1](https://leetcode.com/problems/two-sum/) · Easy · [유형별 목차](../README.md#topic-1) · 해시 · 1 / 100

## 풀어볼 문제

정수 배열에서 합이 target인 서로 다른 두 위치를 찾습니다. 답은 한 쌍이고 인덱스는 0부터 셉니다.

## 풀이 원리

지금 값 x를 쌍의 오른쪽으로 정하면 왼쪽에서 필요한 값은 target − x 하나입니다. 사전에 이전 위치만 두면 같은 칸이 두 번 뽑힐 수 없습니다.

### 손으로 따라가기

[5, 1, 5]에서 목표가 10이면 첫 5를 위치 0에 기록합니다. 마지막 5가 그 위치를 찾아 [0, 2]를 돌려줍니다.

## Python 3 풀이

[실행 파일](001-two-sum.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| 평균 O(n) | O(n) |

## 놓치기 쉬운 경우

현재 값을 먼저 기록하면 첫 5 하나만으로 [0, 0]을 만들 위험이 있습니다.

<!-- lc:checks -->

[Coding Test](../../README.md) · [100문제 목차](../README.md#topic-1) · [→ Group Anagrams](../01-hash/002-group-anagrams.md)
