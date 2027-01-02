# 숫자로 먼저 풀어 보기 / Work through the numbers

[실습 준비 / Setup](README.md) · [사건 목록 / Cases](../README.md)

아래 두 예제는 예시 데이터를 계산합니다. Bash와 Python 3만 사용합니다.

Both exercises use sample data. You only need Bash and Python 3.

<a id="local-01"></a>

## 01. 어느 서버부터 확인할까요? / Which backend comes first?

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 대상별 오류 비율을 비교합니다.

**Goal** Compare error rates by backend.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

[01편](../posts/01-gateway.md)에서처럼 전체 요청의 3분의 1이 실패합니다. 한 서버만 고장 났다는 가설을 확인하려면 어떤 값이 필요할까요?

A third of requests fail, as in case 01. Which numbers would help test whether one backend is responsible?

```bash
python3 - <<'PY'
requests = [("a", 200), ("b", 502), ("c", 200)] * 10
for peer in "abc":
    codes = [code for server, code in requests if server == peer]
    print(peer, sum(code >= 500 for code in codes), "of", len(codes))
PY
```

**예상 출력 / Expected output**

<!-- lab: expect match=exact -->
```text
a 0 of 10
b 10 of 10
c 0 of 10
```

실패가 b에만 몰렸습니다. 이제 b의 연결과 응답 시간을 따로 확인합니다.

All failures are on b. Check its connection and response times separately.

<a id="local-08"></a>

## 08. 대기열은 언제 비워질까요? / When will the queue drain?

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 처리 속도와 밀린 주문 수를 연결합니다.

**Goal** Relate throughput to the backlog.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

[08편](../posts/08-backlog.md)의 조건에서 3초간 초당 8건을 받습니다. 이후 새 주문은 없습니다. 호출은 모두 성공합니다.

Use the limits from case 08. Eight orders arrive each second for three seconds, then arrivals stop. Every call succeeds.

```bash
python3 - <<'PY'
from math import ceil
orders_per_second = 100 // 50
backlog = max(0, 8 - orders_per_second) * 3
print("queued", backlog)
print("seconds after arrivals stop", ceil(backlog / orders_per_second))
PY
```

**예상 출력 / Expected output**

<!-- lab: expect match=exact -->
```text
queued 18
seconds after arrivals stop 9
```

9초는 유입이 끝난 뒤의 시간입니다. 첫 주문부터는 12초가 걸립니다.

The nine seconds start when arrivals stop. The full run takes twelve seconds.
