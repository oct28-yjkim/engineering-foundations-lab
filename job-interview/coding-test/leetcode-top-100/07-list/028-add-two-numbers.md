# Add Two Numbers · 일의 자리부터 받아올림 넘기기

[LeetCode 2](https://leetcode.com/problems/add-two-numbers/) · Medium · [유형별 목차](../README.md#topic-7) · 연결 리스트 · 28 / 100

## 풀어볼 문제

음이 아닌 두 정수의 각 자릿수가 낮은 자리부터 연결돼 있습니다. 합도 같은 방식으로 만듭니다.

## 풀이 원리

두 현재 자리와 이전 받아올림을 더한 뒤 10으로 나눈 몫과 나머지를 구합니다. 나머지는 새 노드에, 몫은 다음 계산에 씁니다.

### 손으로 따라가기

8→9는 98입니다. 여기에 7을 더하면 15에서 5를 쓰고 1을 넘깁니다. 다음 10에서도 1을 넘겨 5→0→1을 얻습니다.

## Python 3 풀이

[실행 파일](028-add-two-numbers.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(max(m,n)) | O(1), 새 결과 제외 |

## 놓치기 쉬운 경우

두 입력이 끝나도 받아올림 1이 남을 수 있습니다. 반복 조건에 포함합니다.

<!-- lc:checks -->

[← Merge Two Sorted Lists](../07-list/027-merge-two-sorted-lists.md) · [100문제 목차](../README.md#topic-7) · [→ Remove Nth Node From End of List](../07-list/029-remove-nth-node-from-end-of-list.md)
