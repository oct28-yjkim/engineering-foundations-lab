# Next Permutation · 사전순으로 한 단계만 키우기

[LeetCode 31](https://leetcode.com/problems/next-permutation/) · Medium · [유형별 목차](../README.md#topic-17) · 자료구조와 수학 · 99 / 100

## 풀어볼 문제

현재 순열보다 사전순으로 바로 다음인 배열을 제자리에서 만듭니다. 가장 큰 순열이면 처음으로 돌아갑니다.

## 풀이 원리

뒤에서부터 증가하는 인접 쌍의 왼쪽을 찾습니다. 그 뒤는 내림차순이라 더 키울 수 없습니다. 기준값보다 큰 가장 오른쪽 값과 바꾸고 뒤를 뒤집으면 가능한 최소 증가가 됩니다.

### 손으로 따라가기

[1, 4, 3, 2]에서 기준은 1입니다. 2와 교환해 [2, 4, 3, 1]로 만들고 뒤를 뒤집으면 [2, 1, 3, 4]입니다.

## Python 3 풀이

[실행 파일](099-next-permutation.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

값이 같은 두 칸을 교환하면 커지지 않습니다. 기준보다 엄격히 큰 수를 선택합니다.

<!-- lc:checks -->

[← Sort Colors](../17-tricks/098-sort-colors.md) · [100문제 목차](../README.md#topic-17) · [→ Find the Duplicate Number](../17-tricks/100-find-the-duplicate-number.md)
