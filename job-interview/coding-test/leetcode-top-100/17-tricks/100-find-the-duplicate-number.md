# Find the Duplicate Number · 배열의 값을 다음 위치로 읽기

[LeetCode 287](https://leetcode.com/problems/find-the-duplicate-number/) · Medium · [유형별 목차](../README.md#topic-17) · 자료구조와 수학 · 100 / 100

## 풀어볼 문제

길이 n+1인 배열에 1부터 n까지의 수가 있고 한 종류의 수만 중복됩니다. 배열을 수정하지 않고 그 수를 찾습니다.

## 풀이 원리

인덱스 i에서 nums[i]로 가는 화살표를 그립니다. 0으로 들어오는 화살표가 없으므로 0에서 출발하면 고리 밖 경로를 거쳐 고리로 들어갑니다. 입구는 서로 다른 두 칸이 가리키므로 중복값입니다. 두 속도로 만난 뒤 한 쪽을 0으로 돌려 같은 속도로 걷습니다.

### 손으로 따라가기

[3, 1, 3, 4, 2]의 경로는 0→3→4→2→3입니다. 입구 3은 위치 0과 2가 가리키는 값입니다.

## Python 3 풀이

[실행 파일](100-find-the-duplicate-number.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

중복된 수가 세 번 이상일 수도 있습니다. 1부터 n까지의 합을 빼는 방식은 빠진 수가 있을 때 틀립니다.

<!-- lc:checks -->

[← Next Permutation](../17-tricks/099-next-permutation.md) · [100문제 목차](../README.md#topic-17) · [Coding Test](../../README.md)
