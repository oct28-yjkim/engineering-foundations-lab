# 09. 주문이 아직 느린데 부하는 내려가고 있을까요?

**Is load easing while orders are still slow?**

[Linux 8개 주제 / All Linux topics](../linux/README.md) · CPU와 부하 평균 / CPU and load

아래 시나리오는 가상 기록입니다. 각 질문에 먼저 답한 뒤 판단 근거를 여세요. 2단계 뒤에 페이지 하단의 실습을 실행해도 됩니다.

The incident data is simulated. Answer each question before opening the reasoning. Try the local probe after level two.

## 1 · 기초 / Foundations

논리 CPU가 8개인 Linux 서버에서 `uptime`의 부하 평균(load average)이 `2.00, 6.00, 10.00`입니다. 세 숫자를 근거로 최근 부하가 어떻게 변했는지 설명해 보세요.

On a Linux server with eight logical CPUs, uptime shows load averages of 2.00, 6.00 and 10.00. What do those numbers tell you about recent load?

<details markdown="1">
<summary>판단 근거 1 / Reasoning 1</summary>

왼쪽부터 1분·5분·15분의 지수 가중 평균입니다. 최근 평균이 장기 평균보다 낮아 부하가 완화되는 흐름과 맞습니다. 매 순간 감소했는지, 고객 증상이 해소됐는지는 이 값만으로 알 수 없습니다.

The exponentially weighted averages cover 1, 5 and 15 minutes, in that order. Recent load is below the longer averages. That fits an easing trend but cannot establish a steady decline or customer recovery.

</details>

## 2 · 지표 해석 / Metrics

지금 CPU 사용률은 25%입니다. 부하 평균 2.00과 숫자가 딱 맞아 보이는데, 둘이 항상 같은 의미일까요?

CPU usage is now 25%. The numbers seem to line up. Does a load of 2.00 always mean 25% utilization here?

<details markdown="1">
<summary>판단 근거 2 / Reasoning 2</summary>

Linux는 실행 중이거나 실행 가능한 작업과 중단 불가능한 대기의 작업도 부하에 셉니다. CPU 사용률은 일정 구간에 CPU가 일을 한 시간의 비율입니다. 두 값은 측정 구간도 다를 수 있습니다.

Linux load includes running and runnable tasks as well as tasks in uninterruptible sleep. CPU utilization measures busy time. The sampling windows can also differ.

</details>

## 3 · 장애 진단 / Diagnosis

아래는 `vmstat 1 4`의 첫 보고를 뺀 세 표본입니다. 주문 지연의 99번째 백분위수(p99)가 900ms입니다. 어떤 가설을 먼저 검사하겠습니까?

These are the last three samples of vmstat 1 4. Order latency at the 99th percentile (p99) is 900 ms. Which hypothesis would you test first?

```text
r  b    us sy id wa st
1  6    18  7 55 20  0
2  7    19  6 56 19  0
1  8    17  8 53 22  0
```

<details markdown="1">
<summary>판단 근거 3 / Reasoning 3</summary>

`r`은 실행 가능한 작업 수이고 `b`는 입출력에 막힌 작업 수입니다. 짧은 관측에서 `b`가 늘었습니다. `ps -eo pid,stat,wchan:24,comm`으로 주문 프로세스가 실제로 기다리는지 보고, 같은 시각의 장치 지연을 확인합니다. 별도 배치만 막혔다면 주문 경로로 돌아갑니다.

The runnable count is small and the blocked count rises. Check task wait locations and device latency in the same window. If only a separate batch is blocked, trace the order path again.

</details>

## 4 · 내부 동작 / Internals

문맥 전환(context switch)이 초당 3천 회에서 2만 회로 증가했습니다. 스케줄러의 실행 대기열(run queue)이 원인이라고 어떻게 검증하겠습니까?

Context switches rose from 3,000 to 20,000 per second. How would you test whether waiting for the scheduler is the bottleneck?

<details markdown="1">
<summary>판단 근거 4 / Reasoning 4</summary>

작업이 자발적으로 잠들어도 전환은 일어납니다. `pidstat -w -t 1 5`로 자발적 전환과 강제 전환을 나누고, 같은 작업의 실행 대기 시간과 CPU 압력(PSI)을 비교합니다. CPU 고정이나 특정 코어 포화도 확인합니다.

Tasks also switch when they sleep voluntarily. Compare voluntary and involuntary switches with runnable delay and CPU pressure. Check affinity and per-core saturation. Switch counts alone do not measure queueing time.

</details>

## 5 · 운영 판단 / Senior decision

같은 저장 장치를 쓰는 인덱싱 작업이 시작됐습니다. 응답 목표는 p99 300ms 이하이고 인덱싱 완료 기한은 30분 뒤입니다. CPU 증설과 인덱싱 속도 조절 중 어떤 실험을 먼저 하겠습니까?

An indexing job started on the same storage device. The p99 target is 300 ms and indexing is due in 30 minutes. Would you test more CPU or slower indexing first?

<details markdown="1">
<summary>판단 근거 5 / Reasoning 5</summary>

인덱싱 속도만 5분간 낮추고 비슷한 유입량에서 장치 대기와 주문 p99를 봅니다. p99가 300ms 아래로 회복해도 남은 작업량을 새 처리율로 나눠 기한을 확인합니다. 지연 개선이 없거나 기한이 위태로우면 원래 속도로 복원하고 다른 의존성을 조사합니다.

Slow only the indexer for five minutes under comparable traffic. Check device wait and order p99. Divide remaining work by the new rate to verify the deadline. Restore the old rate if latency fails to improve or the deadline is at risk.

</details>

<details markdown="1">
<summary>말하기 예시 / Sample spoken answer</summary>

최근 부하 평균은 낮아졌습니다. 입출력을 기다리는 작업은 늘고 있습니다. 인덱싱 속도만 조절해 주문 지연이 줄어드는지 보겠습니다.

Recent load is lower. More tasks are waiting on I/O. I’d slow the indexer and check whether order latency improves.

</details>

## 로컬 실습 / Local probe

두 표본의 `running`·`blocked`와 부하 평균을 비교하세요. 순간의 작업 수가 바뀌어도 반올림된 평균은 같을 수 있습니다.

Compare running and blocked counts with load across two snapshots. Rounded averages can stay flat while instantaneous counts change.

저장소 최상위 폴더에서 Linux 또는 WSL2로 실행합니다. [실습 준비와 제약 / Setup and limitations](../labs/README.md)

Run from the repository root on Linux or WSL2.

```bash
python3 job-interview/systems/labs/linux_probe.py cpu
```

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 두 표본의 `running`·`blocked`와 부하 평균을 비교하세요. 순간의 작업 수가 바뀌어도 반올림된 평균은 같을 수 있습니다.

**Goal** Compare running and blocked counts with load across two snapshots. Rounded averages can stay flat while instantaneous counts change.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

## 더 읽기 / References

[부하 평균 / Load average](https://man7.org/linux/man-pages/man5/proc_loadavg.5.html) · [실행과 대기 / vmstat](https://man7.org/linux/man-pages/man8/vmstat.8.html) · [자원 압력 / PSI](https://docs.kernel.org/accounting/psi.html)

[이전 / Previous](08-backlog.md) · [다음 / Next](10-memory.md) · [실행 기록 / Validation](../labs/validation.md)
