# Symmetric Tree · 거울에서 마주 보는 노드끼리 비교하기

[LeetCode 101](https://leetcode.com/problems/symmetric-tree/) · Easy · [유형별 목차](../README.md#topic-8) · 이진 트리 · 39 / 100

## 풀어볼 문제

루트를 중심으로 값과 구조가 모두 좌우 대칭인지 확인합니다.

## 풀이 원리

왼쪽 자식과 오른쪽 자식을 한 쌍으로 시작합니다. 값이 같으면 두 바깥쪽끼리, 안쪽끼리 새 쌍을 만듭니다. 빈자리도 쌍으로 비교합니다.

### 손으로 따라가기

왼쪽 2의 왼편과 오른쪽 2의 오른편에 각각 5가 있으면 바깥쪽 두 값이 맞습니다. 둘 다 왼편에 있으면 대칭이 깨집니다.

## Python 3 풀이

[실행 파일](039-symmetric-tree.py)에 로컬 노드와 테스트를 포함했습니다. LeetCode에서는 제공된 노드 정의를 사용합니다.

<!-- lc:solution -->

## 시간과 공간

| 시간 | 보조 공간 |
| --- | --- |
| O(n) | O(h), 높이 h |

## 놓치기 쉬운 경우

층마다 값만 모으면 빈자리의 차이가 사라집니다.

<!-- lc:checks -->

[← Invert Binary Tree](../08-tree/038-invert-binary-tree.md) · [100문제 목차](../README.md#topic-8) · [→ Diameter of Binary Tree](../08-tree/040-diameter-of-binary-tree.md)
