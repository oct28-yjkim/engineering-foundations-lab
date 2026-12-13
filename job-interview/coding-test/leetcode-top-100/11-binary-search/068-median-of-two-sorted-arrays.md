# Median of Two Sorted Arrays · 두 배열의 중앙을 가르는 선 찾기

[LeetCode 4](https://leetcode.com/problems/median-of-two-sorted-arrays/) · Hard · [유형별 목차](../README.md#topic-11) · 이분 탐색 · 68 / 100

## 풀어볼 문제

정렬된 두 배열을 합쳤을 때 중앙값을 구합니다. 적어도 한 배열에 원소가 있습니다.

## 풀이 원리

짧은 배열에서 왼쪽 몫 i를 고르면 다른 배열의 몫 j는 전체 절반을 올림한 값에서 i를 뺀 수입니다. 두 왼쪽 끝이 상대 오른쪽 시작보다 작거나 같아야 합니다. 첫 배열의 왼쪽 끝이 너무 크면 i를 줄이고 반대면 늘립니다.

### 손으로 따라가기

[1, 7]과 [2, 4, 8]에서 왼쪽에 각각 한 개와 두 개를 둡니다. 왼쪽 최댓값 4가 오른쪽 최솟값 7 이하이고 총 다섯 개라 중앙값은 4입니다.

## Python 3 풀이

[실행 파일](068-median-of-two-sorted-arrays.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(log(min(m,n)+2)) | O(1) |

## 놓치기 쉬운 경우

한쪽 몫이 0일 때 인덱스 -1은 마지막 수를 가리킵니다. 경계 바깥에는 무한대를 씁니다.

<!-- lc:checks -->

[← Find Minimum in Rotated Sorted Array](../11-binary-search/067-find-minimum-in-rotated-sorted-array.md) · [100문제 목차](../README.md#topic-11) · [→ Valid Parentheses](../12-stack/069-valid-parentheses.md)
