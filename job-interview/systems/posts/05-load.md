# 05. CPU는 25%인데 왜 주문이 밀릴까요?

**Why are orders backing up at 25% CPU?**

[사건 목록 / All cases](../README.md) · [환경과 정리 / Setup and cleanup](../labs/README.md) · Linux · I/O

가상 서버의 CPU 사용률은 25%입니다. 주문 응답은 200ms에서 5초로 늘었습니다. 메모리가 부족하다는 경보도 왔습니다. 아래 수치는 원인을 맞혀 보는 가상 기록입니다.

A virtual server reports 25% CPU usage. Order latency rose from 200 ms to five seconds. A memory alert also fired. The following trace is a fictional exercise.

**메모리를 늘리기 전에 어떤 대기 시간을 확인할까요?**

**Which wait would you examine before adding memory?**

<details markdown="1">
<summary>1 · 관측 기록 보기 / Inspect the evidence</summary>

```text
8 vCPU   load (1m / 5m / 15m) = 24 / 20 / 12
RAM      free=500 MiB   available=19 GiB
                         normal   incident   recovery
vmstat r                       2          2          2
vmstat b                       0         21          0
iostat await (ms)              3        145          4
p95 (ms)                     200       5000        210
```

</details>

<details markdown="1">
<summary>2 · 가설과 점검 순서 / Compare hypotheses</summary>

부하 평균에는 실행 대기와 중단 불가능한 대기가 반영됩니다. 즉시 비어 있는 메모리와 커널이 회수할 수 있는 양을 고려한 가용 메모리는 다릅니다. 이 숫자로 메모리 증설을 결정하기는 어렵습니다.

Load includes runnable tasks and tasks in uninterruptible sleep. Available memory accounts for potential reclaim. The free-memory figure alone gives little reason to add RAM.

같은 구간에 I/O 대기 작업 수(b)와 장치 요청 지연(await)이 함께 늘었습니다. `vmstat 1`, `iostat -xz 1`, `pidstat -d 1`에서 첫 누적 보고를 제외하고 장치와 프로세스를 연결합니다. 어떤 프로세스가 원인인지는 표만으로 확정할 수 없습니다.

Blocked tasks and device latency rose together. Compare interval samples and map I/O to processes. Skip the initial cumulative report where present. The table cannot identify the responsible process.

</details>

## 직접 실습 / Run the lab

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 부하 평균과 CPU 사용률이 다르게 움직인 이유를 조사합니다.

**Goal** Investigate why load and CPU utilization diverge.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

저장소 최상위 폴더의 Linux 또는 WSL2 터미널에서 실행하세요.

Run from the repository root in a Linux or WSL2 terminal.

```bash
python3 job-interview/systems/labs/observe.py cpu
```

실행 중인 Linux의 부하, 작업 수, 메모리를 1초 간격으로 두 번 읽습니다. 시스템에 부하를 만들지 않습니다. 제시한 예시와 실제 값의 차이를 기록하세요. 두 표본만으로 장기 추세를 말하기는 어렵습니다.

Read two live Linux samples one second apart. The script generates no load. Record how your readings differ from the case. Two samples cannot establish a sustained trend.

## 면접 후속 질문 / Interview follow-up

야간 백업이 원인이라는 가설은 어떻게 검증할까요?

How would you test whether the nightly backup caused the slowdown?

<details markdown="1">
<summary>답변 예시 / Sample answer</summary>

주문과 백업의 장치가 같은지 먼저 보겠습니다. 테스트 환경에서 백업 속도만 낮춰 장치 대기 시간과 주문 지연이 함께 줄어드는지 확인하겠습니다.

I’d first check whether orders and backups use the same device. In a test environment I’d throttle only the backup and check both device latency and order latency.

</details>

[Linux 모니터링 / Linux monitoring](../../../observability/linux-monitoring/README.md) · [부하 평균 / Load average](https://man7.org/linux/man-pages/man5/proc_loadavg.5.html)

[이전 사건 / Previous case](04-sockets.md) · [다음 사건 / Next case](06-php.md) · [실행 기록 / Validation](../labs/validation.md)
