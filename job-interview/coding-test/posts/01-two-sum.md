# Two Sum을 한 번만 훑어서 풀기

[LeetCode 제출 코드와 반례](../leetcode-top-100/01-hash/001-two-sum.md) · [Top 100 전체 목차](../leetcode-top-100/README.md)

`[3, 3]`에서 합이 6인 두 수를 고르면 답은 `[0, 1]`입니다. 값은 같아도 두 숫자의 위치는 다릅니다.

## 문제와 조건

정수 배열과 목표 합을 받습니다. 서로 다른 두 위치의 값을 더해 목표가 되면 그 **위치 두 개**를 반환합니다. 위치는 0부터 세고, 이 연습에서는 답이 없으면 빈 목록을 돌려줍니다.

## 왜 해시 테이블을 쓸까?

목표가 9이고 지금 본 수가 7이면 앞에서 2가 나왔는지만 확인하면 됩니다. 해시 테이블은 값에 해당하는 위치를 빠르게 찾는 표입니다. Python에서는 사전(`dict`)을 씁니다.

| 지금 본 수 | 필요한 짝 | 앞에서 본 값 | 판단 |
| --- | --- | --- | --- |
| 2 | 7 | 없음 | 2의 위치 0을 기록 |
| 7 | 2 | 2 | 위치 0과 1을 반환 |

## 풀이 코드

```python
def two_sum(nums, target):
    seen = {}
    for i, value in enumerate(nums):
        need = target - value
        if need in seen:
            return [seen[need], i]
        seen[value] = i
    return []
```

**조회한 뒤 기록합니다.** 먼저 기록하면 `[3]` 하나만으로도 합이 6이라고 잘못 판단할 수 있습니다.

## 시간과 공간

모든 쌍을 비교하면 최악의 경우 `n(n−1)/2`번 확인합니다. 사전 조회와 저장은 평균적으로 일정한 시간이 걸리므로 전체 시간은 평균 `O(n)`, 추가 공간은 `O(n)`입니다.

## 반례로 확인하기

```python
assert two_sum([2, 7, 11], 9) == [0, 1]
assert two_sum([3, 3], 6) == [0, 1]
assert two_sum([3], 6) == []
assert two_sum([-2, 0, 5], 3) == [0, 2]
```

## 면접에서 한 걸음 더

이미 정렬된 배열이라면 추가 메모리를 줄일 수 있을까요?

양쪽 끝에서 시작합니다. 합이 작으면 왼쪽을, 크면 오른쪽을 한 칸 옮깁니다. 원래 배열이 정렬돼 있으므로 위치도 그대로 쓸 수 있습니다.

[LeetCode 원문](https://leetcode.com/problems/two-sum/) · [같은 실수 복기하기](../../review/posts/01-counterexample.md) · [Coding Test](../README.md)
