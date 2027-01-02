# 03. 로그를 지웠는데 왜 디스크가 꽉 찼을까요?

**Why is the disk still full after deleting logs?**

[사건 목록 / All cases](../README.md) · [환경과 정리 / Setup and cleanup](../labs/README.md) · Linux · df / du

서점의 주문 로그를 삭제했습니다. 폴더 사용량은 줄었는데 파일 시스템의 남은 공간은 그대로입니다. 두 명령 모두 같은 마운트를 봅니다.

An order log was deleted. Directory usage fell, but the filesystem did not regain space. Both checks target the same mount.

**파일 이름이 사라진 뒤에도 누가 그 공간을 사용하고 있는지 어떻게 알아낼까요?**

**How would you identify who still owns the space after the filename disappears?**

<details markdown="1">
<summary>1 · 관측 기록 보기 / Inspect the evidence</summary>

```text
before   path_exists=True    links=1
open     path_exists=False   links=0   bytes=1048576   .../orders.log (deleted)
after    handle_exists=False
```

</details>

<details markdown="1">
<summary>2 · 가설과 점검 순서 / Compare hypotheses</summary>

디렉터리에서 이름을 지워도 열린 파일 디스크립터(FD)는 남을 수 있습니다. `du`는 경로를 따라가고 `df`는 파일 시스템 전체를 봅니다. 같은 마운트인지 먼저 확인하고 `lsof +L1`에서 프로세스와 파일 크기를 확인하세요.

A file descriptor can survive removal of a directory entry. du walks names while df reports the filesystem. Match the mount first, then inspect the owner and size of unlinked open files.

운영 중인 Nginx가 일반 파일에 기록한다면 새 로그를 열 공간과 권한을 확인한 후 로그 재열기(reopen)를 검토합니다. 컨테이너의 표준 출력 로그는 수집기 경로를 확인합니다.

For file-based Nginx logs, check space and permissions before reopening logs. For container standard output, inspect the logging driver or collector.

</details>

## 직접 실습 / Run the lab

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 경로 삭제와 공간 반환의 시점 차이를 설명합니다.

**Goal** Explain why unlinking a file and freeing its space can happen at different times.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

저장소 최상위 폴더의 Linux 또는 WSL2 터미널에서 실행하세요.

Run from the repository root in a Linux or WSL2 terminal.

```bash
python3 job-interview/systems/labs/observe.py log
```

임시 파일 1 MiB만 사용합니다. 링크 수가 0인데 여전히 읽을 수 있는 크기와 마지막 참조 종료 후의 상태를 대조합니다. 새 파일에 주문 번호도 기록합니다. 전체 디스크 사용률이 반올림되어 변하지 않을 수 있습니다.

The script uses a 1 MiB temporary file. Compare its size at zero links with the handle after close. It also writes a new order log. Rounded disk percentages may not change.

## 면접 후속 질문 / Interview follow-up

로그 재열기를 실행했다면 무엇을 확인하고 장애를 종료할까요?

What would you verify after reopening the log?

<details markdown="1">
<summary>답변 예시 / Sample answer</summary>

기존 파일을 참조하는 프로세스가 없는지 보고 여유 공간을 확인하겠습니다. 테스트 요청 하나가 새 로그에 남는지도 확인하겠습니다.

I’d check for remaining references and verify that free space recovered. I’d send a test request and find it in the new log.

</details>

[파일과 디스크립터 / File descriptors](../../../foundations/posix-linux/lessons/02-file-descriptors.md) · [Nginx 로그 재열기 / Reopening logs](https://nginx.org/en/docs/control.html)

[이전 사건 / Previous case](02-dns.md) · [다음 사건 / Next case](04-sockets.md) · [실행 기록 / Validation](../labs/validation.md)
