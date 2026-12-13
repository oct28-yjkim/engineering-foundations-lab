# Pascal's Triangle · 바로 윗줄의 두 수 더하기

[LeetCode 118](https://leetcode.com/problems/pascals-triangle/) · Easy · [유형별 목차](../README.md#topic-15) · 동적 계획법 · 82 / 100

## 풀어볼 문제

파스칼 삼각형의 첫 numRows개 행을 순서대로 만듭니다.

## 풀이 원리

각 행의 양 끝은 1입니다. 내부의 j번째 수는 이전 행의 j−1번째와 j번째를 더해 정합니다. 필요한 이전 행은 이미 결과에 있습니다.

### 손으로 따라가기

[1, 2, 1] 다음 줄 내부의 두 값은 1+2와 2+1입니다. 양쪽에 1을 두면 [1, 3, 3, 1]이 됩니다.

## Python 3 풀이

[실행 파일](082-pascals-triangle.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n²) | 반환 목록 O(n²), 그 밖에 O(1) |

## 놓치기 쉬운 경우

새 행마다 별개 목록을 만들어야 뒤의 수정이 앞의 결과를 바꾸지 않습니다.

<!-- lc:checks -->

[← Climbing Stairs](../15-dp/081-climbing-stairs.md) · [100문제 목차](../README.md#topic-15) · [→ House Robber](../15-dp/083-house-robber.md)
