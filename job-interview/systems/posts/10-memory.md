# 10. 여유 메모리가 있는데 왜 워커가 종료됐을까요?

**Why did a worker die with memory to spare?**

[Linux 8개 주제 / All Linux topics](../linux/README.md) · 메모리와 OOM / Memory and OOM

아래 시나리오는 가상 기록입니다. 각 질문에 먼저 답한 뒤 판단 근거를 여세요. 2단계 뒤에 페이지 하단의 실습을 실행해도 됩니다.

The incident data is simulated. Answer each question before opening the reasoning. Try the local probe after level two.

## 1 · 기초 / Foundations

서점 서버에서 `free -m`이 free 180MiB, available 6,200MiB를 보입니다. 새 주문을 처리할 여유는 어느 수치로 추정하겠습니까?

The bookstore host reports 180 MiB free and 6,200 MiB available. Which figure would you use to estimate room for new work?

<details markdown="1">
<summary>판단 근거 1 / Reasoning 1</summary>

`MemFree`는 비어 있는 물리 메모리입니다. `MemAvailable`은 스왑 없이 새 앱에 제공할 수 있는 양을 회수 가능한 캐시 등을 감안해 추정합니다. 컨테이너에는 별도 제한이 있을 수 있습니다.

MemFree counts unused physical memory. MemAvailable estimates what applications could use without swapping, allowing for reclaimable memory. Check the container’s own limit separately.

</details>

## 2 · 지표 해석 / Metrics

페이지 캐시(page cache)가 5GiB이고 스왑(swap) 사용량은 1GiB로 일정합니다. 캐시를 비워야 한다는 주장에 어떤 수치로 답하겠습니까?

Page cache is 5 GiB and swap usage is stable at 1 GiB. What evidence would you use to evaluate a proposal to drop caches?

<details markdown="1">
<summary>판단 근거 2 / Reasoning 2</summary>

`vmstat 1 5`의 후속 표본에서 `si`·`so`로 현재 스왑 입출력을 확인합니다. 메모리 압력(PSI)과 주문 지연이 함께 늘었는지도 봅니다. 캐시 제거는 재읽기를 늘릴 수 있습니다.

Check current swap movement in subsequent vmstat samples and correlate memory pressure stalls (PSI) with latency. Dropping cache can force extra reads.

</details>

## 3 · 장애 진단 / Diagnosis

한 컨테이너에서만 워커가 종료됐습니다. 다음은 같은 cgroup v2의 60초간 이벤트 증가량과 종료 직전 수치입니다. 호스트 전체의 메모리 부족으로 판단해도 될까요?

Only one container lost a worker. These are 60-second event deltas and readings just before exit for the same cgroup v2. Does this prove host-wide memory exhaustion?

```text
memory.current    1015 MiB
memory.max        1024 MiB
memory.events     high +40   max +12   oom +1   oom_kill +1
host MemAvailable 6200 MiB
```

<details markdown="1">
<summary>판단 근거 3 / Reasoning 3</summary>

해당 그룹의 한도와 OOM(메모리 부족) 사건을 먼저 조사합니다. `memory.events`에는 하위 그룹도 집계될 수 있으니 `memory.events.local`, 상위 한도, 종료 시점의 커널 기록을 맞춥니다. 피해 프로세스만으로 한도가 걸린 위치를 확정할 수 없습니다.

Start with the group limit and out-of-memory events. Compare local events with parent limits and kernel logs at exit. A victim in this group alone cannot establish where the constraint originated.

</details>

## 4 · 내부 동작 / Internals

이벤트의 `high`와 `oom_kill`은 어떤 점에서 다릅니까?

How do the high and oom_kill events differ?

<details markdown="1">
<summary>판단 근거 4 / Reasoning 4</summary>

`memory.high`를 넘으면 메모리를 회수하느라 작업이 느려질 수 있습니다. 이 경계 자체는 OOM 종료를 일으키지 않습니다. `oom_kill`은 OOM 처리로 종료된 프로세스 수입니다. `memory.max` 한도에서 회수에 실패한 경로를 별도로 확인합니다.

Above memory.high, tasks can stall in reclaim. Crossing high alone does not trigger an OOM kill. The kill counter counts processes killed by an OOM killer. Check whether reclaim failed at memory.max.

</details>

## 5 · 운영 판단 / Senior decision

배치 동시성을 8에서 4로 낮추면 주문 메모리를 보호할 수 있지만 마감까지 20분뿐입니다. 어떤 기준으로 변경을 유지하겠습니까?

Halving batch concurrency from eight to four could protect order processing. The batch is due in 20 minutes. When would you keep the change?

<details markdown="1">
<summary>판단 근거 5 / Reasoning 5</summary>

소수 워커에서 먼저 줄입니다. 새 종료가 없고 주문 p99가 회복되며 남은 건수÷분당 완료량이 남은 시간보다 작아야 합니다. 기한이 위태로우면 여유가 확인된 별도 풀로 배치를 나누고 메모리 증가 원인은 계속 조사합니다.

Reduce concurrency on a subset. Require no new kills, recovered order p99 and a projected finish before the deadline. If time runs short, move work to a pool with verified headroom and continue investigating growth.

</details>

<details markdown="1">
<summary>말하기 예시 / Sample spoken answer</summary>

호스트에는 여유가 있습니다. 워커가 속한 그룹에서 OOM 종료가 기록됐습니다. 한도를 바꾸기 전에 상위 그룹과 종료 시점을 확인하겠습니다.

The host has headroom. The worker’s group recorded an OOM kill. I’d check its parent and the timing before changing limits.

</details>

## 로컬 실습 / Local probe

메모리 값과 PSI 제공 여부를 확인하세요. PSI가 없으면 ‘측정 불가’로 적습니다. 0으로 해석하지 마세요.

Check the memory estimates and PSI availability. Mark a missing pressure file as unavailable, never zero.

저장소 최상위 폴더에서 Linux 또는 WSL2로 실행합니다. [실습 준비와 제약 / Setup and limitations](../labs/README.md)

Run from the repository root on Linux or WSL2.

```bash
python3 job-interview/systems/labs/linux_probe.py memory
```

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 메모리 값과 PSI 제공 여부를 확인하세요. PSI가 없으면 ‘측정 불가’로 적습니다. 0으로 해석하지 마세요.

**Goal** Check the memory estimates and PSI availability. Mark a missing pressure file as unavailable, never zero.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

## 더 읽기 / References

[메모리 / meminfo](https://man7.org/linux/man-pages/man5/proc_meminfo.5.html) · [제어 그룹 / cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html) · [자원 압력 / PSI](https://docs.kernel.org/accounting/psi.html)

[이전 / Previous](09-cpu.md) · [다음 / Next](11-disk.md) · [실행 기록 / Validation](../labs/validation.md)
