# 11. 공간이 남았는데 왜 영수증을 저장하지 못할까요?

**Why can’t we save receipts with space left?**

[Linux 8개 주제 / All Linux topics](../linux/README.md) · 디스크와 아이노드 / Disk and inodes

아래 시나리오는 가상 기록입니다. 각 질문에 먼저 답한 뒤 판단 근거를 여세요. 2단계 뒤에 페이지 하단의 실습을 실행해도 됩니다.

The incident data is simulated. Answer each question before opening the reasoning. Try the local probe after level two.

## 1 · 기초 / Foundations

영수증 생성이 `ENOSPC`로 실패하는데 저장 공간은 40% 남았습니다. 파일시스템에서 무엇을 더 확인하겠습니까?

Receipt creation fails with ENOSPC while 40% of disk space is free. What else would you check on the filesystem?

<details markdown="1">
<summary>판단 근거 1 / Reasoning 1</summary>

파일을 만들 때는 데이터 블록 외에 파일의 속성을 관리할 아이노드도 필요합니다. 대상 마운트에서 `df -h`와 `df -i`를 함께 봅니다.

A file needs metadata as well as data space. Compare block and inode availability on the destination mount.

</details>

## 2 · 지표 해석 / Metrics

다음 결과에서 바이트와 아이노드(inode) 중 무엇이 먼저 소진됐습니까?

Which resource ran out first here, bytes or inodes?

```text
path           blocks_used   inodes_used   free_inodes
/srv/receipts          60%          100%             0
/tmp                   12%            4%         82000
```

<details markdown="1">
<summary>판단 근거 2 / Reasoning 2</summary>

이 기록에서는 영수증 볼륨의 남은 아이노드가 0입니다. 작은 파일이 많다면 바이트가 충분해도 새 파일을 만들 수 없습니다. 다른 파일시스템의 여유는 이 경로에 직접 쓰이지 않습니다.

No free inodes remain on the receipts volume. Many tiny files can exhaust metadata with bytes to spare. Capacity on another mount does not automatically help this path.

</details>

## 3 · 장애 진단 / Diagnosis

호스트의 `/tmp`는 정상입니다. 앱이 실제로 쓰는 경로에서 같은 장애를 검증하려면 어디서 어떤 명령을 실행하겠습니까?

The host’s /tmp is fine. Where and how would you verify the failure on the app’s actual write path?

<details markdown="1">
<summary>판단 근거 3 / Reasoning 3</summary>

앱과 같은 마운트 네임스페이스에서 `findmnt -T /srv/receipts`, `df -hi /srv/receipts`, `df -h /srv/receipts`로 장치와 수치를 맞춥니다. 둘 다 여유가 있으면 실제 임시 파일 경로나 볼륨 계층을 확인합니다.

Use the application’s mount namespace. Match the real mount, inode availability and free bytes. If both have room, check the actual staging directory and backing storage layers.

</details>

## 4 · 내부 동작 / Internals

다른 노드에서는 파일 생성은 되지만 `iostat -xz`의 `await`가 3ms에서 90ms로 늘었습니다. 두 사건을 같은 원인으로 묶어도 됩니까?

A different node can create files but device await rose from 3 ms to 90 ms. Should you group the two incidents under one cause?

<details markdown="1">
<summary>판단 근거 4 / Reasoning 4</summary>

`await`는 완료된 장치 요청의 대기열 시간과 서비스 시간을 포함한 평균입니다. 메타데이터 고갈과 지연은 구분해야 합니다. 읽기·쓰기별 지연과 대기열 길이, 앱의 동기 쓰기 시간을 같은 구간에서 비교합니다.

Device await combines queueing and service time for completed I/O. Separate exhaustion from latency. Correlate read and write waits, queue depth and application sync time over the same interval.

</details>

## 5 · 운영 판단 / Senior decision

영수증 원본과 재생성 가능한 미리보기가 같은 볼륨에 있습니다. 복구 과정에서 어떤 데이터를 우선 보호하고 어떤 조치를 중단하겠습니까?

Receipts and rebuildable previews share a volume. What would you protect, and what would make you stop the mitigation?

<details markdown="1">
<summary>판단 근거 5 / Reasoning 5</summary>

원본 보존을 우선하고 미리보기 생산을 일시 정지합니다. 소유자와 재생성 가능성을 확인한 만료 캐시만 작은 묶음으로 정리합니다. 원본이 섞이거나 지연이 악화되면 멈춥니다. 남은 아이노드, 신규 영수증의 생성·재조회, 실패 주문의 중복 여부를 확인합니다.

Preserve originals and pause preview production. Expire only confirmed disposable cache in small batches. Stop on ambiguous ownership or worse latency. Verify free inodes, create and retrieve a receipt, and reconcile failed orders without duplicates.

</details>

<details markdown="1">
<summary>말하기 예시 / Sample spoken answer</summary>

바이트는 남았지만 아이노드가 없습니다. 미리보기 생성을 잠시 멈추겠습니다. 영수증 한 건을 만들고 다시 읽어서 확인하겠습니다.

We have free bytes but no free inodes. I’d pause preview generation. I’d verify recovery by creating and reading back a receipt.

</details>

## 로컬 실습 / Local probe

임시 폴더에 빈 파일 12개를 만든 전후를 비교합니다. 다른 작업과 파일시스템 구현 때문에 여유량 차이가 정확히 12가 아닐 수도 있습니다.

Compare capacity before and after creating twelve empty temporary files. Concurrent activity and filesystem design may change the exact delta.

저장소 최상위 폴더에서 Linux 또는 WSL2로 실행합니다. [실습 준비와 제약 / Setup and limitations](../labs/README.md)

Run from the repository root on Linux or WSL2.

```bash
python3 job-interview/systems/labs/linux_probe.py disk
```

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 임시 폴더에 빈 파일 12개를 만든 전후를 비교합니다. 다른 작업과 파일시스템 구현 때문에 여유량 차이가 정확히 12가 아닐 수도 있습니다.

**Goal** Compare capacity before and after creating twelve empty temporary files. Concurrent activity and filesystem design may change the exact delta.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

## 더 읽기 / References

[파일시스템 / df](https://man7.org/linux/man-pages/man1/df.1.html) · [입출력 통계 / iostat](https://man7.org/linux/man-pages/man1/iostat.1.html) · [자원 압력 / PSI](https://docs.kernel.org/accounting/psi.html)

[이전 / Previous](10-memory.md) · [다음 / Next](12-process.md) · [실행 기록 / Validation](../labs/validation.md)
