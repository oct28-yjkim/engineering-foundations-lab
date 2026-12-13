# Minimum Window Substring · 필요한 글자를 모두 품은 가장 짧은 구간

[LeetCode 76](https://leetcode.com/problems/minimum-window-substring/) · Hard · [유형별 목차](../README.md#topic-4) · 연속 구간 · 12 / 100

## 풀어볼 문제

문자열 t의 글자를 중복 횟수까지 포함하는 s의 최단 연속 구간을 돌려줍니다. 불가능하면 빈 문자열입니다.

## 풀이 원리

남은 필요량을 글자별로 둡니다. 들어온 글자가 부족했던 경우만 missing을 줄입니다. 모두 모인 뒤에는 왼쪽을 한 칸씩 빼며 조건이 깨지기 직전까지 길이를 갱신합니다.

### 손으로 따라가기

xABAC에서 A 두 개와 B 한 개가 필요합니다. xABA에서 x를 빼면 ABA입니다. 맨 앞 A까지 빼면 한 글자가 부족해져 축소를 멈춥니다.

## Python 3 풀이

[실행 파일](012-minimum-window-substring.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| 평균 O(n+m) | O(u), t의 문자 종류 수 |

## 놓치기 쉬운 경우

종류 수만 세면 AB도 통과합니다. 초과한 글자의 개수는 음수로 남겨야 뺄 때 구별할 수 있습니다.

<!-- lc:checks -->

[← Sliding Window Maximum](../04-subarray/011-sliding-window-maximum.md) · [100문제 목차](../README.md#topic-4) · [→ Maximum Subarray](../05-array/013-maximum-subarray.md)
