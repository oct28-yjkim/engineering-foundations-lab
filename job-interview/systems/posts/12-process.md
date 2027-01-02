# 12. 종료한 작업이 왜 프로세스 목록에 남아 있을까요?

**Why does an exited job still appear in the process list?**

[Linux 8개 주제 / All Linux topics](../linux/README.md) · 프로세스와 신호 / Processes and signals

아래 시나리오는 가상 기록입니다. 각 질문에 먼저 답한 뒤 판단 근거를 여세요. 2단계 뒤에 페이지 하단의 실습을 실행해도 됩니다.

The incident data is simulated. Answer each question before opening the reasoning. Try the local probe after level two.

## 1 · 기초 / Foundations

작업이 종료됐는데도 `ps`에 Z 상태로 보입니다. 아직 CPU를 쓰고 있는 걸까요?

A finished job still shows up as Z in ps. Is it still consuming CPU?

<details markdown="1">
<summary>판단 근거 1 / Reasoning 1</summary>

Z는 종료된 자식의 상태를 부모가 아직 회수하지 않은 좀비(zombie)입니다. 더 실행되지는 않지만 종료 정보와 프로세스 식별자가 남아 있습니다.

A zombie has exited and no longer executes. Its exit record and process ID remain until it is reaped.

</details>

## 2 · 지표 해석 / Metrics

다음 표에서 어느 프로세스가 종료 상태를 회수해야 합니까?

Which process should collect the exit status shown here?

```text
 PID   PPID   STAT  COMMAND
 410      1   S     dispatcher
 412    410   Z     invoice
 413    410   D     storage-write
```

<details markdown="1">
<summary>판단 근거 2 / Reasoning 2</summary>

412의 부모는 410입니다. 부모의 자식 회수 경로에서 `waitpid()` 호출과 종료 이벤트 처리를 확인합니다. 412 자체는 이미 종료했습니다.

PID 410 is the parent of 412. Inspect its child-reaping path and waitpid calls. PID 412 has already exited.

</details>

## 3 · 장애 진단 / Diagnosis

같은 부모 아래 Z가 10분간 5개에서 500개로 늘었습니다. 새 작업 실패와의 연관성을 어떻게 검증하겠습니까?

Z entries under the same parent rose from five to 500 in ten minutes. How would you check whether this explains failed jobs?

<details markdown="1">
<summary>판단 근거 3 / Reasoning 3</summary>

`ps -eo pid,ppid,stat,etime,comm`과 생성 실패 시각을 맞추고 생성 오류 코드, 사용자·시스템 한도와 해당 그룹의 `pids.events`를 비교합니다. 좀비 수만 보고 특정 한도에 도달했다고 결론 내리지 않습니다.

Correlate process snapshots with spawn errors. Check the error code, user and system limits and group PID events. A high zombie count alone does not identify the limit.

</details>

## 4 · 내부 동작 / Internals

D 상태인 413번에 종료 신호를 보냈지만 남아 있습니다. Z와 달리 왜 즉시 사라지지 않을 수 있습니까?

PID 413 stays in D after a kill signal. Why might it persist, and how does it differ from Z?

<details markdown="1">
<summary>판단 근거 4 / Reasoning 4</summary>

D는 커널에서 대기 중인 살아 있는 작업입니다. 일반적인 중단 불가능 대기라면 SIGKILL도 대기가 풀릴 때까지 종료를 완료하지 못할 수 있습니다. 치명적 신호에 반응하는 대기도 있으므로 `wchan`과 장치 상황을 봅니다. Z에는 신호를 반복해도 회수되지 않습니다.

D is a live task waiting in the kernel. A fully uninterruptible wait can delay termination even after SIGKILL. Some waits can wake for fatal signals. Check the wait location and dependency. Sending more signals cannot reap a zombie.

</details>

## 5 · 운영 판단 / Senior decision

부모를 재시작하면 아직 처리 중인 배송 작업이 중복 실행될 수 있습니다. 어떤 순서로 복구하겠습니까?

Restarting the parent could repeat shipments already in progress. How would you recover safely?

<details markdown="1">
<summary>판단 근거 5 / Reasoning 5</summary>

새 할당을 줄이고 진행 중인 작업 ID와 외부 완료 기록을 대조합니다. 한 인스턴스에서 회수 로직을 고쳐 재시작하고, 중복 배송이나 재시도 급증 시 확대를 멈춥니다. 여러 작업 주기 동안 Z 증가와 생성 오류가 사라지는지 확인합니다.

Pause new assignments and reconcile active job IDs with shipment records. Roll out a reaping fix on one instance. Stop if duplicates or retries rise. Verify that zombies no longer accumulate and spawning succeeds across several cycles.

</details>

<details markdown="1">
<summary>말하기 예시 / Sample spoken answer</summary>

자식은 이미 종료됐습니다. 부모의 회수 로직을 확인하겠습니다. 재시작하기 전에 처리 중이던 배송을 대조하겠습니다.

The child has already exited. I’d check how the parent reaps children. Before restarting, I’d reconcile in-flight shipments.

</details>

## 로컬 실습 / Local probe

실습은 자식 하나만 만들어 종료 상태를 잠시 남긴 뒤 `waitpid()`로 회수합니다. `Z`, 종료 코드 7, `reaped True` 순서를 확인하세요.

The probe creates a single child, observes its exit without collecting it, then calls waitpid. Look for Z, exit code 7 and confirmation of reaping.

저장소 최상위 폴더에서 Linux 또는 WSL2로 실행합니다. [실습 준비와 제약 / Setup and limitations](../labs/README.md)

Run from the repository root on Linux or WSL2.

```bash
python3 job-interview/systems/labs/linux_probe.py process
```

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 실습은 자식 하나만 만들어 종료 상태를 잠시 남긴 뒤 `waitpid()`로 회수합니다. `Z`, 종료 코드 7, `reaped True` 순서를 확인하세요.

**Goal** The probe creates a single child, observes its exit without collecting it, then calls waitpid. Look for Z, exit code 7 and confirmation of reaping.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

## 더 읽기 / References

[작업 상태 / Process state](https://man7.org/linux/man-pages/man5/proc_pid_stat.5.html) · [자식 회수 / wait](https://man7.org/linux/man-pages/man2/wait.2.html) · [신호 / Signals](https://man7.org/linux/man-pages/man7/signal.7.html)

[이전 / Previous](11-disk.md) · [다음 / Next](13-fd.md) · [실행 기록 / Validation](../labs/validation.md)
