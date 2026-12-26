# Amplitude 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 발생 순서가 맞는 전환만 세기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 발생 순서가 맞는 전환만 세기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상값 `['a'] 0.5`과 대조하세요. 이 값을 만든 연산이나 분기를 코드에서 찾아보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

사용자별로 시작 이후에 완료가 있었는지 시간순으로 확인합니다.

```bash
python3 - <<'PY'
events = [(1,"a","open"),(2,"b","buy"),(3,"a","buy"),(4,"b","open"),(5,"a","buy")]
opened, done = set(), set()
for _, user, event in sorted(events):
    if event == "open": opened.add(user)
    elif event == "buy" and user in opened: done.add(user)
print(sorted(done), len(done)/len(opened))
PY
```

<!-- lab: expect match=exact -->
```text
['a'] 0.5
```

b의 구매 시각을 6으로 바꾸면 전환율은 1입니다. 반복 구매가 분자를 늘리지 않는지도 확인하세요.

[00강에서 이어서 실습하기](../lessons/00-overview-first-event.md)
