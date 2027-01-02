# 04. 접속은 줄었는데 왜 새 연결을 못 받을까요?

**Why are new connections failing as traffic falls?**

[사건 목록 / All cases](../README.md) · [환경과 정리 / Setup and cleanup](../labs/README.md) · FD · CLOSE_WAIT

연결 한도를 늘렸는데 다음 날 또 새 고객이 접속하지 못했습니다. 로그에는 `accept4() failed (24: Too many open files)`가 보입니다.

New clients cannot connect again the day after a limit increase. The worker reports error 24 while accepting connections.

**어느 프로세스가 어떤 자원을 계속 붙잡고 있는지 어떻게 구분할까요?**

**Which process and resource would you check for growth?**

<details markdown="1">
<summary>1 · 관측 기록 보기 / Inspect the evidence</summary>

```text
One process · loopback
before   FD delta=0
during   FD delta=12    CLOSE_WAIT=12
after    FD delta=0
```

</details>

<details markdown="1">
<summary>2 · 가설과 점검 순서 / Compare hypotheses</summary>

같은 워커의 `/proc/<pid>/limits`와 `/proc/<pid>/fd`를 대조합니다. `lsof -nP -p <pid>`에서 파일과 소켓을 나누고 `ss -tanp`로 연결 상태와 주소를 확인합니다. PID는 지금 실행 중인 번호로 바꿉니다.

Compare limits and descriptors for the same worker. Group open handles by type and check socket state and peer address. Substitute the current process ID.

상대가 종료를 알린 뒤 로컬 앱이 닫기를 마치지 않은 연결이 CLOSE_WAIT입니다. 일시적인 증가는 정상일 수 있습니다. 커널이 관리하는 TIME_WAIT 수를 그 워커의 열린 FD 수에 더하지 마세요.

CLOSE_WAIT means the peer has finished sending and the local application has yet to close its side. A short rise can be normal. Keep kernel TIME_WAIT counts separate from open worker descriptors.

</details>

## 직접 실습 / Run the lab

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 종료 신호를 받은 프로세스와 열린 소켓을 연결합니다.

**Goal** Identify the process that received the peer’s FIN and still holds the socket.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

저장소 최상위 폴더의 Linux 또는 WSL2 터미널에서 실행하세요.

Run from the repository root in a Linux or WSL2 terminal.

```bash
python3 job-interview/systems/labs/observe.py sockets
```

로컬 TCP 연결 12개에서 한쪽을 닫은 뒤 나머지 소켓의 inode(파일 식별 번호)를 커널 표와 대조합니다. 종료 후 FD 증가분이 0인지 보세요. Nginx 누수나 운영 한도 소진을 직접 재현하는 실험은 아닙니다.

The test closes one end of 12 loopback connections, then matches the remaining socket inodes to the kernel table. Verify a final FD delta of zero. The experiment isolates socket lifecycle and leaves Nginx limits untouched.

## 면접 후속 질문 / Interview follow-up

한도를 올렸는데 잠시 후 다시 소진된다면 어떤 그래프가 필요할까요?

What would you graph if a higher limit only buys a little time?

<details markdown="1">
<summary>답변 예시 / Sample answer</summary>

워커별 FD 사용량과 연결 상태를 같은 부하에서 비교하겠습니다. 요청이 끝난 뒤에도 같은 상대의 소켓이 계속 쌓인다면 종료 경로를 추적하겠습니다.

I’d compare FD usage and socket states per worker under the same load. If sockets to the same peer keep accumulating after requests finish, I’d trace the close path.

</details>

[소켓 실습 / Socket lab](../../../foundations/posix-linux/lessons/05-sockets.md) · [TCP 상태 / TCP states](https://www.rfc-editor.org/rfc/rfc9293.html#section-3.3.2)

[이전 사건 / Previous case](03-log.md) · [다음 사건 / Next case](05-load.md) · [실행 기록 / Validation](../labs/validation.md)
