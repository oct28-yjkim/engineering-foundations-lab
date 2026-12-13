# Group Anagrams · 글자 순서가 다른 단어 묶기

[LeetCode 49](https://leetcode.com/problems/group-anagrams/) · Medium · [유형별 목차](../README.md#topic-1) · 해시 · 2 / 100

## 풀어볼 문제

같은 글자를 같은 횟수만큼 쓰는 단어끼리 묶습니다. 그룹과 단어 순서는 자유입니다.

## 풀이 원리

글자를 정렬하면 같은 멀티셋은 반드시 같은 문자열이 됩니다. 이 값을 사전 키로 쓰고 원래 단어를 목록에 보관합니다.

### 손으로 따라가기

tea와 eat는 모두 aet가 됩니다. tee의 키는 eet라서 따로 남습니다.

## Python 3 풀이

[실행 파일](002-group-anagrams.py)에 아래 풀이와 확인 코드를 함께 담았습니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(nk log(k+1)), 최장 길이 k | O(nk+n) |

## 놓치기 쉬운 경우

집합으로 바꾸면 ab와 aab가 같아집니다. 중복 단어도 입력 횟수만큼 남기세요.

<!-- lc:checks -->

[← Two Sum](../01-hash/001-two-sum.md) · [100문제 목차](../README.md#topic-1) · [→ Longest Consecutive Sequence](../01-hash/003-longest-consecutive-sequence.md)
