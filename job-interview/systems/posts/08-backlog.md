# 08. 주문 한 건이 외부 호출 50건이 된다면?

**What if one order generates 50 outbound calls?**

[사건 목록 / All cases](../README.md) · [환경과 정리 / Setup and cleanup](../labs/README.md) · Queue · Rate limiting

서점이 배송사에 재고를 확인합니다. 주문 한 건을 처리하려면 외부 조회 50회가 필요합니다. 배송사와 약속한 한도는 전체 초당 100회입니다. 작업자 한 대는 초당 주문 두 건을 처리합니다.

A bookstore needs 50 external lookups per order. The provider allows 100 calls per second across the service. Each worker can process two orders per second.

**작업자를 두 대에서 네 대로 늘리면 배송사와의 약속을 지킬 수 있을까요?**

**Can we keep the provider’s limit when we scale from two to four workers?**

<details markdown="1">
<summary>1 · 관측 기록 보기 / Inspect the evidence</summary>

```text
arrivals = 8 orders/s × 3 s
workers   shared budget   peak calls/s   peak backlog   complete
2         no                       200             12     24
4         no                       400              0     24
2         yes                      100             18     24
4         yes                      100             18     24
```

</details>

<details markdown="1">
<summary>2 · 가설과 점검 순서 / Compare hypotheses</summary>

작업자들이 각각 100회를 허용하면 네 대에서 총 400회입니다. 모든 작업자가 같은 예산을 나누면 초당 두 건까지 처리합니다. 첫 3초 동안 24건 중 6건을 처리하고 남은 18건을 처리하는 데 9초가 더 걸립니다.

Four independent budgets permit 400 calls per second. A shared budget allows two orders per second. Six finish during the first three seconds. The remaining 18 take nine more seconds.

이 모형은 초 단위로 호출을 계산하고 모두 성공한다고 가정합니다. 외부 요청을 보내지 않습니다. 실제 호출 수가 주문마다 다르면 재시도까지 각 시도에 예산을 배정해야 합니다.

The model counts calls in one-second buckets and assumes success. It sends no external requests. When fan-out varies, budget each outbound attempt, including retries.

</details>

## 직접 실습 / Run the lab

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 모든 작업자가 한도를 공유할 때 쌓이는 주문 수를 계산합니다.

**Goal** Calculate the backlog when workers share one limit.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

저장소 최상위 폴더의 Linux 또는 WSL2 터미널에서 실행하세요.

Run from the repository root in a Linux or WSL2 terminal.

```bash
python3 job-interview/systems/labs/observe.py queue
```

두 대와 네 대의 호출 최고치, 가장 오래 기다린 주문의 나이, 중복을 제외한 완료 수를 비교합니다. 공유 한도에서는 12초에 대기열이 비고 24건이 모두 완료되어야 합니다.

Compare peak calls, oldest queued age and unique completions with two and four workers. With a shared budget, the queue should empty at second 12 with 24 unique completions.

## 면접 후속 질문 / Interview follow-up

배송사가 30초 동안 응답하지 않으면 어떤 기준으로 새 주문 접수를 줄이겠습니까?

If the provider stops responding for 30 seconds, when would you slow admission?

<details markdown="1">
<summary>답변 예시 / Sample answer</summary>

가장 오래된 주문의 대기 시간과 복구 후 처리 속도로 예상 완료 시각을 계산하겠습니다. 약속을 지키기 어려우면 새 주문을 제한하고 이미 접수한 주문 번호를 보존하겠습니다.

I’d estimate completion time from the oldest queued order and the expected drain rate. If we risk missing our promise, I’d limit admissions and preserve the IDs of accepted orders.

</details>

[재시도 / Retries](../../../observability/distributed-performance/lessons/11-retries.md) · [대기열 적체 / Queue backlog](../../../managed-cloud/aws-reliability/lessons/24-backlog.md)

[이전 사건 / Previous case](07-mysql.md) · [Linux 심화 / Senior Linux](09-cpu.md) · [면접 복기 / Review](../../review/README.md) · [실행 기록 / Validation](../labs/validation.md)
