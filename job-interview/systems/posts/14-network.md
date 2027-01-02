# 14. 연결은 됐는데 왜 첫 응답이 오지 않을까요?

**Why can a connection succeed before the app responds?**

[Linux 8개 주제 / All Linux topics](../linux/README.md) · TCP 연결 대기열 / TCP accept queues

아래 시나리오는 가상 기록입니다. 각 질문에 먼저 답한 뒤 판단 근거를 여세요. 2단계 뒤에 페이지 하단의 실습을 실행해도 됩니다.

The incident data is simulated. Answer each question before opening the reasoning. Try the local probe after level two.

## 1 · 기초 / Foundations

TCP 연결 성공과 애플리케이션의 `accept()` 완료는 같은 사건인가요?

Does a successful TCP connect mean the application has already called accept on that connection?

<details markdown="1">
<summary>판단 근거 1 / Reasoning 1</summary>

커널이 연결을 처리해도 앱은 아직 수락하지 않았을 수 있습니다. 연결 시간과 첫 응답 시간 사이에는 수락 대기, TLS 협상, 앱과 의존성의 실행 시간이 들어갈 수 있습니다.

A connection can be established before the application accepts it. Time to first response can include waiting for accept, TLS, app work and dependencies.

</details>

## 2 · 지표 해석 / Metrics

아래는 Linux의 같은 수신 소켓에서 본 `ss -lnt` 표본입니다. 어느 대기열이 차고 있습니까?

These are Linux ss -lnt snapshots of the same listener. Which queue is filling?

```text
time       State     Recv-Q  Send-Q  Local
12:00:00   LISTEN         2     128  :8443
12:00:01   LISTEN       119     128  :8443
12:00:02   LISTEN       128     128  :8443
```

<details markdown="1">
<summary>판단 근거 2 / Reasoning 2</summary>

Linux TCP 수신 소켓의 `Recv-Q`는 앱이 수락하기를 기다리는 연결 수입니다. `Send-Q`는 표시된 대기열 한도입니다. 마지막 표본에서 128개가 기다립니다. 이미 연결된 일반 소켓의 바이트 수 해석과 다릅니다.

For this listening TCP socket, Recv-Q counts pending accepts and Send-Q shows the backlog limit. The last snapshot shows 128 waiting. Established sockets use different units.

</details>

## 3 · 장애 진단 / Diagnosis

같은 시간에 `ListenOverflows`가 증가했습니다. 특정 주문 포트가 원인이라는 가설을 어떻게 확인하겠습니까?

ListenOverflows increased in the same window. How would you check whether the order port is responsible?

<details markdown="1">
<summary>판단 근거 3 / Reasoning 3</summary>

같은 네트워크 네임스페이스의 `ss -lntp`로 포트와 소유자를 확인합니다. 전역에 가까운 네임스페이스 카운터 증분에 포트별 대기열, 워커의 수락률과 FD 오류를 맞춥니다. 다른 리스너가 포화됐을 수도 있습니다.

Match the port and owner in the same network namespace. Compare the namespace counter delta with per-listener queues, worker accept rate and FD errors. Another listener might be overflowing.

</details>

## 4 · 내부 동작 / Internals

연결 협상 중인 SYN 대기열과 연결 완료 후 수락 대기열(accept queue)을 분리해서 봐야 하는 이유는 무엇입니까?

Why distinguish the incomplete handshake queue from the queue of established connections waiting for accept?

<details markdown="1">
<summary>판단 근거 4 / Reasoning 4</summary>

아직 협상 중이라면 패킷 손실과 SYN 재전송을 봅니다. 완료된 연결이 쌓이면 앱이 수락하는 속도를 봅니다. `listen()`의 backlog는 완료 대기열에 쓰이고 커널의 `somaxconn` 상한도 적용됩니다.

For incomplete handshakes, inspect packet loss and SYN retries. For established connections waiting in line, inspect accept throughput. The listen backlog governs the latter and is capped by somaxconn.

</details>

## 5 · 운영 판단 / Senior decision

수신 대기열 한도(backlog)를 두 배로 바꾸면 어떤 비용을 감수해야 합니까? 피크가 3초인 경우와 30분인 경우를 비교하세요.

What does doubling the backlog cost? Compare a three-second burst with a thirty-minute surge.

<details markdown="1">
<summary>판단 근거 5 / Reasoning 5</summary>

짧은 피크에는 요청 기한 안에 빠질 수 있는지 계산하고 소수 인스턴스에서 시험합니다. 장기간 유입률이 수락률보다 높으면 메모리와 대기만 증가합니다. 과부하 제어와 워커 병목 해결을 우선하고 p99나 시간 초과가 악화되면 되돌립니다.

For a burst, estimate whether the queue can drain within client deadlines and test a small subset. Sustained excess arrivals add memory and wait time. Control admission and fix worker throughput. Revert if p99 or timeouts worsen.

</details>

<details markdown="1">
<summary>말하기 예시 / Sample spoken answer</summary>

연결은 성공했지만 워커가 아직 수락하지 못했습니다. 수락 속도와 FD 오류를 확인하겠습니다. 대기 시간을 늘리지 않고 회복되는지 보겠습니다.

Connections succeeded, but workers hadn’t accepted them yet. I’d check accept rates and descriptor errors. I’d verify recovery without increasing wait time.

</details>

## 로컬 실습 / Local probe

루프백에 두 번 연결한 뒤에만 서버가 수락합니다. 연결 성공 2건, 수락 0건에서 수락 2건으로 바뀌는지 봅니다. 포화는 유발하지 않습니다.

Two loopback clients connect before the server accepts either. Verify that the accept count goes from zero to two. The probe never fills the queue.

저장소 최상위 폴더에서 Linux 또는 WSL2로 실행합니다. [실습 준비와 제약 / Setup and limitations](../labs/README.md)

Run from the repository root on Linux or WSL2.

```bash
python3 job-interview/systems/labs/linux_probe.py network
```

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 루프백에 두 번 연결한 뒤에만 서버가 수락합니다. 연결 성공 2건, 수락 0건에서 수락 2건으로 바뀌는지 봅니다. 포화는 유발하지 않습니다.

**Goal** Two loopback clients connect before the server accepts either. Verify that the accept count goes from zero to two. The probe never fills the queue.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

## 더 읽기 / References

[수락 대기열 / listen](https://man7.org/linux/man-pages/man2/listen.2.html) · [소켓 / ss](https://man7.org/linux/man-pages/man8/ss.8.html) · [TCP 카운터 / Counters](https://docs.kernel.org/networking/snmp_counter.html)

[이전 / Previous](13-fd.md) · [다음 / Next](15-container.md) · [실행 기록 / Validation](../labs/validation.md)
