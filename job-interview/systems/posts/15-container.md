# 15. 서버가 한가한데 왜 컨테이너가 멈칫할까요?

**Why does a container stall on a quiet host?**

[Linux 8개 주제 / All Linux topics](../linux/README.md) · 컨테이너 CPU 제한 / Container CPU limits

아래 시나리오는 가상 기록입니다. 각 질문에 먼저 답한 뒤 판단 근거를 여세요. 2단계 뒤에 페이지 하단의 실습을 실행해도 됩니다.

The incident data is simulated. Answer each question before opening the reasoning. Try the local probe after level two.

## 1 · 기초 / Foundations

호스트 CPU 사용률은 25%인데 주문 컨테이너의 p99가 주기적으로 뜁니다. 호스트 평균만으로 CPU 병목을 배제할 수 있습니까?

Host CPU is at 25%, yet order latency spikes periodically in one container. Can the host average rule out CPU contention?

<details markdown="1">
<summary>판단 근거 1 / Reasoning 1</summary>

CPU를 사용할 수 있는 범위가 다릅니다. 제어 그룹(cgroup)은 자원 사용을 제한하며 특정 CPU 집합이나 상위 그룹의 한도도 영향을 줄 수 있습니다.

The container can have a smaller CPU budget than the host. Check the control group (cgroup), permitted CPU set and ancestor limits.

</details>

## 2 · 지표 해석 / Metrics

다음은 같은 그룹의 cgroup v2 기록입니다. `cpu.max`가 허용하는 평균 CPU 용량은 얼마입니까?

These are cgroup v2 readings for one group. What average CPU capacity does cpu.max allow?

```text
cpu.max          50000 100000
time             nr_periods  nr_throttled  throttled_usec
12:00:00               4100           925        80000000
12:00:10               4200           995        83500000
```

<details markdown="1">
<summary>판단 근거 2 / Reasoning 2</summary>

100,000µs마다 50,000µs의 실행 예산입니다. 이 한도만 놓고 보면 평균 논리 CPU 0.5개에 해당합니다. 고정된 한 코어의 절반을 독점한다는 뜻은 아닙니다.

The group has 50,000 microseconds of CPU time per 100,000-microsecond period. This cap averages half a logical CPU and gives no dedicated core.

</details>

## 3 · 장애 진단 / Diagnosis

10초 사이에 제한이 걸린 주기의 비율은 얼마이며, 이 값을 주문 실패 비율로 해석해도 됩니까?

What fraction of periods were throttled over ten seconds? Can that be interpreted as the order failure rate?

<details markdown="1">
<summary>판단 근거 3 / Reasoning 3</summary>

주기 증분은 100, 제한 주기 증분은 70입니다. 70%는 제한을 겪은 기간의 비율입니다. 요청의 비율이나 손실 시간으로 환산하지 마세요. 요청 지연, 처리율과 같은 구간에서 대조합니다.

The deltas are 100 periods and 70 throttled periods. The 70% describes periods, not requests or wall time lost. Correlate with latency and throughput for that window.

</details>

## 4 · 내부 동작 / Internals

여러 스레드가 동시에 CPU를 사용하면 왜 주기 후반에 지연될 수 있습니까? 네임스페이스와 상위 그룹도 고려하세요.

Why can several threads running in parallel stall later in a period? Consider namespaces and ancestor limits.

<details markdown="1">
<summary>판단 근거 4 / Reasoning 4</summary>

두 스레드가 서로 다른 CPU를 25ms씩 동시에 사용하면 50ms 예산을 일찍 소진할 수 있습니다. `/proc/self/cgroup` 경로는 네임스페이스에 따라 다릅니다. 마운트와 실제 PID 소속을 확인한 뒤 보이는 상위 한도까지 봅니다. v1은 `cpu.cfs_quota_us`와 `cpu.cfs_period_us`를 씁니다.

Two threads on separate CPUs could consume 50 ms of budget in 25 ms. Namespace views can change paths. Confirm group membership and mounts before checking accessible ancestors. On v1, read the separate quota and period files.

</details>

## 5 · 운영 판단 / Senior decision

동시성을 줄이는 방법과 한도를 올리는 방법 중 어떤 실험을 먼저 하겠습니까? 이웃 서비스의 지연 목표도 지켜야 합니다.

Which would you test first, reducing concurrency or raising quota? A neighboring service also has a latency target.

<details markdown="1">
<summary>판단 근거 5 / Reasoning 5</summary>

한 복제본에서 동시성만 낮춰 지연과 처리량을 비교합니다. 대기열만 늘면 원복하고 여유가 있는 노드에서 한도만 늘린 실험을 분리합니다. 이웃 p99가 목표를 넘거나 완료율이 떨어지면 중단합니다.

Reduce concurrency on one replica and compare latency and throughput. Revert if the queue grows, then test quota alone on a node with headroom. Stop if the neighbor misses its p99 target or completion rate falls.

</details>

<details markdown="1">
<summary>말하기 예시 / Sample spoken answer</summary>

100주기 중 70주기에서 제한이 걸렸습니다. 같은 구간의 응답 시간을 비교하겠습니다. 한 복제본에서만 동시성을 바꿔 보겠습니다.

The group was throttled in 70 of 100 periods. I’d compare latency over the same window. I’d change concurrency on just one replica.

</details>

## 로컬 실습 / Local probe

실행 프로세스가 속한 그룹의 버전과 예산을 읽습니다. v1의 음수 한도나 v2의 `max`는 그 계층의 제한이 없다는 의미입니다. `SKIP`이면 제공한 기록으로 계산하세요.

Read the version and budget for the probe’s own group. A negative v1 quota or v2 max means no cap at that level. Use the fixture if the probe reports SKIP.

저장소 최상위 폴더에서 Linux 또는 WSL2로 실행합니다. [실습 준비와 제약 / Setup and limitations](../labs/README.md)

Run from the repository root on Linux or WSL2.

```bash
python3 job-interview/systems/labs/linux_probe.py container
```

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 실행 프로세스가 속한 그룹의 버전과 예산을 읽습니다. v1의 음수 한도나 v2의 `max`는 그 계층의 제한이 없다는 의미입니다. `SKIP`이면 제공한 기록으로 계산하세요.

**Goal** Read the version and budget for the probe’s own group. A negative v1 quota or v2 max means no cap at that level. Use the fixture if the probe reports SKIP.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

## 더 읽기 / References

[제어 그룹 / cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) · [이름 공간 / Namespaces](https://man7.org/linux/man-pages/man7/cgroup_namespaces.7.html) · [자원 압력 / PSI](https://docs.kernel.org/accounting/psi.html) · [CPU 예산 / CPU bandwidth](https://docs.kernel.org/scheduler/sched-bwc.html)

[이전 / Previous](14-network.md) · [다음 / Next](16-profile.md) · [실행 기록 / Validation](../labs/validation.md)
