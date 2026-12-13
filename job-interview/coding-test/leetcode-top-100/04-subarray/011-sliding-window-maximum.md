# Sliding Window Maximum · 창에서 오래된 최댓값 빼기

[LeetCode 239](https://leetcode.com/problems/sliding-window-maximum/) · Hard · [유형별 목차](../README.md#topic-4) · 연속 구간 · 11 / 100

## 풀어볼 문제

길이 k인 창을 오른쪽으로 한 칸씩 옮기며 각 창의 최댓값을 구합니다.

## 풀이 원리

덱에는 값이 큰 순서로 위치를 보관합니다. 더 늦게 들어온 큰 값은 작은 값보다 늦게 나가므로 뒤쪽의 작은 후보를 버려도 됩니다. 맨 앞은 유효 후보 중 최댓값입니다.

### 손으로 따라가기

[5, 2, 4, 1]에서 k가 2라면 첫 창의 답은 5입니다. 5가 만료되고 4가 2를 밀어내면 다음 두 답은 4입니다.

## Python 3 풀이

[실행 파일](011-sliding-window-maximum.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n), 각 위치를 한 번 넣고 최대 한 번 제거 | O(k) |

## 놓치기 쉬운 경우

값만 저장하면 중복된 최댓값 중 어느 것이 창 밖으로 나갔는지 헷갈립니다.

<!-- lc:checks -->

[← Subarray Sum Equals K](../04-subarray/010-subarray-sum-equals-k.md) · [100문제 목차](../README.md#topic-4) · [→ Minimum Window Substring](../04-subarray/012-minimum-window-substring.md)
