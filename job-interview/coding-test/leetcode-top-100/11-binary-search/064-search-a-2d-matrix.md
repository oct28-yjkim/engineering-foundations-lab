# Search a 2D Matrix · 행렬을 복사하지 않고 한 줄로 찾기

[LeetCode 74](https://leetcode.com/problems/search-a-2d-matrix/) · Medium · [유형별 목차](../README.md#topic-11) · 이분 탐색 · 64 / 100

## 풀어볼 문제

각 행이 정렬됐고 다음 행의 첫 수가 이전 행의 끝보다 큽니다. 목표값의 존재 여부를 구합니다.

## 풀이 원리

행을 이어도 전체가 정렬됩니다. 가상의 위치 mid를 열 수로 나눈 몫과 나머지가 실제 행과 열입니다. 해당 값과 목표를 비교해 절반을 버립니다.

### 손으로 따라가기

[[1,4,7],[9,11,15]]의 위치 4는 4를 3으로 나눈 (1,1)입니다. 그 칸의 11을 찾습니다.

## Python 3 풀이

[실행 파일](064-search-a-2d-matrix.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(log(mn)) | O(1) |

## 놓치기 쉬운 경우

행마다 오름차순이라는 조건만으로는 부족합니다. 행 경계가 섞이면 240번처럼 접근합니다.

<!-- lc:checks -->

[← Search Insert Position](../11-binary-search/063-search-insert-position.md) · [100문제 목차](../README.md#topic-11) · [→ Find First and Last Position of Element in Sorted Array](../11-binary-search/065-find-first-and-last-position-of-element-in-sorted-array.md)
