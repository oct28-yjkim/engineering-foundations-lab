# House Robber · 이웃한 두 집을 함께 고르지 않는 최대 합

[LeetCode 198](https://leetcode.com/problems/house-robber/) · Medium · [유형별 목차](../README.md#topic-15) · 동적 계획법 · 83 / 100

## 풀어볼 문제

음이 아닌 값이 한 줄로 주어집니다. 서로 붙어 있는 위치를 동시에 선택하지 않고 합을 최대화합니다.

## 풀이 원리

지금 칸을 건너뛰면 직전까지의 최선이 남습니다. 선택한다면 바로 앞을 쓸 수 없으므로 두 칸 전 최선에 현재 값을 더합니다. 둘 중 큰 값이 새 기록입니다.

### 손으로 따라가기

[4, 6, 4]에서 가운데까지의 최선은 6입니다. 마지막 4를 첫 4와 합치면 8이라 선택이 바뀝니다.

## Python 3 풀이

[실행 파일](083-house-robber.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(1) |

## 놓치기 쉬운 경우

눈앞의 가장 큰 하나를 먼저 고르면 양옆의 합이 더 큰 경우를 잃습니다.

<!-- lc:checks -->

[← Pascal's Triangle](../15-dp/082-pascals-triangle.md) · [100문제 목차](../README.md#topic-15) · [→ Perfect Squares](../15-dp/084-perfect-squares.md)
