# Decode String · 중첩된 반복 문자열을 안쪽부터 풀기

[LeetCode 394](https://leetcode.com/problems/decode-string/) · Medium · [유형별 목차](../README.md#topic-12) · 스택 · 71 / 100

## 풀어볼 문제

숫자 뒤 대괄호 속 문자열을 지정한 횟수만큼 반복합니다. 중첩과 여러 자리 수도 처리합니다.

## 풀이 원리

여는 괄호에서 바깥의 조각 목록과 반복 횟수를 저장합니다. 닫는 괄호에서 안쪽 조각을 합쳐 반복한 뒤 이전 목록에 한 조각으로 추가합니다.

### 손으로 따라가기

2[a3[b]]에서 3[b]가 bbb로 바뀌면 바깥쪽 묶음은 abbb입니다. 두 번 반복해 abbbabbb가 됩니다.

## Python 3 풀이

[실행 파일](071-decode-string.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n + L·d), 출력 길이 L과 최대 중첩 d | O(n+L) |

## 놓치기 쉬운 경우

숫자 한 글자만 기억하면 12를 2로 해석합니다. 기존 수에 10을 곱하고 새 자릿수를 더합니다.

<!-- lc:checks -->

[← Min Stack](../12-stack/070-min-stack.md) · [100문제 목차](../README.md#topic-12) · [→ Daily Temperatures](../12-stack/072-daily-temperatures.md)
