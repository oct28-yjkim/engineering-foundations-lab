# 16. 느린 주문을 추적하다가 더 느려졌다면?

**What if tracing makes slow orders slower?**

[Linux 8개 주제 / All Linux topics](../linux/README.md) · 성능 분석과 관측 비용 / Profiling overhead

아래 시나리오는 가상 기록입니다. 각 질문에 먼저 답한 뒤 판단 근거를 여세요. 2단계 뒤에 페이지 하단의 실습을 실행해도 됩니다.

The incident data is simulated. Answer each question before opening the reasoning. Try the local probe after level two.

## 1 · 기초 / Foundations

단일 스레드의 주문 한 건이 900ms 걸렸는데 같은 구간의 스레드 CPU 시간은 40ms입니다. 나머지 시간에 대해 무엇을 알 수 있습니까?

One single-threaded order takes 900 ms of wall time and 40 ms of thread CPU time. What do you know about the rest?

<details markdown="1">
<summary>판단 근거 1 / Reasoning 1</summary>

동일 구간에서 해당 스레드가 CPU를 사용하지 않은 시간이 약 860ms입니다. 실행 대기, 잠금, 타이머 또는 입출력이 모두 가능합니다. 다른 스레드가 일을 했는지도 확인합니다.

About 860 ms elapsed off that thread’s CPU. Runnable delay, locks, timers and I/O all remain possible. Check whether other threads did work.

</details>

## 2 · 지표 해석 / Metrics

같은 요청에서 자발적 문맥 전환은 20회, 비자발적 전환은 1회입니다. 이 숫자로 대기 시간 860ms의 원인을 알 수 있습니까?

The request shows 20 voluntary switches and one involuntary switch. Can these counts explain the 860 ms gap?

<details markdown="1">
<summary>판단 근거 2 / Reasoning 2</summary>

전환 횟수에는 각 대기의 길이나 대상이 없습니다. 요청의 시간 구간별 기록을 보고 실행 대기와 잠든 시간을 나눕니다. 짧은 대기 20회보다 긴 대기 한 번이 더 클 수도 있습니다.

Counts omit durations and causes. Break the request into spans and distinguish waiting to run from sleeping. One long wait can dominate twenty short ones.

</details>

## 3 · 장애 진단 / Diagnosis

아래와 같이 워커 한 대에서 추적을 시작했습니다. 고객 영향을 줄이기 위해 첫 번째로 무엇을 바꾸겠습니까?

Tracing started on one worker as shown below. What would you change first to protect customers?

```text
same request mix     baseline p99    tracing window p99
worker A (traced)          280 ms              760 ms
worker B (control)         285 ms              295 ms
service target             350 ms
```

<details markdown="1">
<summary>판단 근거 3 / Reasoning 3</summary>

추적을 중지하고 A와 B의 유입량, 오류와 p99를 다시 비교합니다. A만 원래 수준으로 돌아오면 관측 비용 가설이 강해집니다. 동시에 바뀐 배포나 요청 구성도 확인합니다.

Stop tracing and compare load, errors and p99 on both workers again. Recovery on A strengthens the overhead hypothesis. Check for changes in deployment or request mix too.

</details>

## 4 · 내부 동작 / Internals

`strace`, `perf`, eBPF 중 어느 도구를 어떤 가설에 사용하겠습니까?

Which hypothesis would lead you to use strace, perf or eBPF?

<details markdown="1">
<summary>판단 근거 4 / Reasoning 4</summary>

`strace`는 시스템 호출 종류와 소요 시간을 좁힐 때, `perf stat`은 CPU 작업량과 전환 수를 비교할 때 유용합니다. 허용된 eBPF 집계는 스케줄링 지연의 분포를 볼 수 있습니다. 대기 원인을 CPU 표본만으로 확정할 수 없고 권한과 관측 비용도 다릅니다.

Use strace for syscall behavior and timing, perf stat for CPU work and switches, and approved eBPF aggregation for scheduling delay distributions. CPU samples alone cannot explain all off-CPU time. Permissions and costs vary.

</details>

## 5 · 운영 판단 / Senior decision

지연 예산이 빠듯하고 요청에 고객 정보가 포함됩니다. 과부하와 정보 노출을 피할 수 있는 조사 계획을 제안하세요.

Latency headroom is tight and requests contain customer data. Design an investigation that limits overhead and data exposure.

<details markdown="1">
<summary>판단 근거 5 / Reasoning 5</summary>

테스트 환경에서 재현하고 기존 집계 지표부터 봅니다. 추가 관측은 허용된 한 워커에서 인자와 본문 없이 10초간 횟수와 시간만 수집합니다. 350ms 목표 이탈이나 오류 증가 시 즉시 중지하고 대조군과 회복을 확인합니다. 관측 비용 자체를 기록합니다.

Reproduce in staging and start with existing aggregates. On one authorized worker, collect counts and durations only for ten seconds without arguments or payloads. Stop on a 350 ms target breach or rising errors. Compare recovery with the control and record the overhead.

</details>

<details markdown="1">
<summary>말하기 예시 / Sample spoken answer</summary>

추적한 워커만 목표를 초과했습니다. 추적을 중단하고 대조군과 비교하겠습니다. 다음에는 요청 내용 없이 시간만 집계하겠습니다.

Only the traced worker missed the target. I’d stop tracing and compare it with the control. Next time I’d collect timings without request data.

</details>

## 로컬 실습 / Local probe

이 프로세스가 200ms 잠드는 동안 경과 시간과 CPU 시간을 비교합니다. 이 차이는 의도한 수면입니다. 실제 요청의 대기 원인은 별도의 증거가 필요합니다.

Compare elapsed and CPU time during a deliberate 200 ms sleep. The wait is known in this probe. Real requests require independent evidence.

저장소 최상위 폴더에서 Linux 또는 WSL2로 실행합니다. [실습 준비와 제약 / Setup and limitations](../labs/README.md)

Run from the repository root on Linux or WSL2.

```bash
python3 job-interview/systems/labs/linux_probe.py profile
```

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 이 프로세스가 200ms 잠드는 동안 경과 시간과 CPU 시간을 비교합니다. 이 차이는 의도한 수면입니다. 실제 요청의 대기 원인은 별도의 증거가 필요합니다.

**Goal** Compare elapsed and CPU time during a deliberate 200 ms sleep. The wait is known in this probe. Real requests require independent evidence.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

## 더 읽기 / References

[성능 계수 / perf](https://man7.org/linux/man-pages/man1/perf-stat.1.html) · [시스템 호출 / strace](https://man7.org/linux/man-pages/man1/strace.1.html) · [커널 계측 / BPF](https://docs.kernel.org/bpf/index.html) · [문맥 전환 / Switches](https://man7.org/linux/man-pages/man5/proc_pid_status.5.html)

[이전 / Previous](15-container.md) · [처음으로 / Start again](../linux/README.md) · [실행 기록 / Validation](../labs/validation.md)
