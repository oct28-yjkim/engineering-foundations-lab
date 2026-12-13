# Move Zeroes · 순서를 보존하며 0을 뒤로 보내기

[LeetCode 283](https://leetcode.com/problems/move-zeroes/) · Easy · [유형별 목차](../README.md#topic-2) · 두 포인터 · 4 / 100

## 풀어볼 문제

0이 아닌 값의 상대 순서를 보존한 채 모든 0을 배열 끝으로 옮깁니다. 받은 배열을 직접 바꿉니다.

## 풀이 원리

write 앞에는 이미 만난 0 아닌 원소만 순서대로 있습니다. 다음 원소를 발견하면 write와 교환합니다. 두 위치 사이에는 0만 남아 있으므로 순서가 보존됩니다.

### 손으로 따라가기

[0, 4, 0, 2]에서 4를 0번 칸에, 2를 1번 칸에 놓으면 [4, 2, 0, 0]입니다.

## Python 3 풀이

[실행 파일](004-move-zeroes.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

뒤쪽의 아무 값이나 빈칸에 가져오면 2가 4보다 앞설 수 있습니다.

<!-- lc:checks -->

[← Longest Consecutive Sequence](../01-hash/003-longest-consecutive-sequence.md) · [100문제 목차](../README.md#topic-2) · [→ Container With Most Water](../02-pointers/005-container-with-most-water.md)
