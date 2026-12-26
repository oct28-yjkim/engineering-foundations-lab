# NATS 실습

[과정 목차](../README.md) · [실습 환경](../environment.md)

아래 예제는 Bash와 Python 3.10 이상에서 각각 실행할 수 있습니다. 예제 데이터로 계산한 결과는 실제 서비스나 장비의 실측값과 구분합니다.

<a id="local-00"></a>

## 단일 토큰 구독 패턴으로 메시지 고르기

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 이 예제 실습하기</summary>

**실습 목표** 단일 토큰 구독 패턴으로 메시지 고르기

1. **Skydive에 요청** “이 예제에서 결과를 결정하는 입력과 조건을 하나씩 짚어 줘. 출력은 내가 먼저 예상할게.”
2. **직접 실습** 아래 Bash 블록을 `python3`부터 마지막 `PY`까지 한 번에 실행하세요. 입력별로 예측과 실제 값을 나란히 적으세요.
3. **결과 확인** 예상 출력 3줄과 순서대로 대조하세요. 첫 줄 `lab.a.temp True`부터 마지막 줄 `lab.a.load False`까지 달라진 이유를 설명해 보세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

점으로 나눈 제목에서 한 칸만 대체하는 별표를 구현합니다.

```bash
python3 - <<'PY'
def matches(pattern, subject):
    p, s = pattern.split("."), subject.split(".")
    return len(p)==len(s) and all(a=="*" or a==b for a,b in zip(p,s))
for topic in ["lab.a.temp","lab.a.b.temp","lab.a.load"]:
    print(topic, matches("lab.*.temp",topic))
PY
```

<!-- lab: expect match=exact -->
```text
lab.a.temp True
lab.a.b.temp False
lab.a.load False
```

패턴에 별표를 한 칸 더 넣고 두 번째 메시지가 선택되는지 봅니다.

[00강에서 이어서 실습하기](../lessons/00-overview-first-message.md)
