# 02. DNS에서 찾은 주소를 앱은 왜 모를까요?

**Why can DNS find a name that the app cannot resolve?**

[사건 목록 / All cases](../README.md) · [환경과 정리 / Setup and cleanup](../labs/README.md) · DNS · TCP

운영자는 DNS 서버에서 주문 서비스의 주소를 찾았지만 앱은 이름을 해석하지 못합니다. 두 프로그램은 같은 컴퓨터에서 실행됩니다.

DNS returns an address for the order service, but the application cannot resolve it on the same computer.

**네임서버를 바꾸기 전에 어떤 두 조회를 비교할까요?**

**Which two lookups would you compare before changing the nameserver?**

<details markdown="1">
<summary>1 · 관측 기록 보기 / Inspect the evidence</summary>

**조회 결과 예시 / Sample lookup results**

```text
getent -s dns ahostsv4 gateway      → 172.18.0.3
getent -s files ahostsv4 gateway    → no match
getent ahostsv4 gateway             → 172.18.0.3
GET /order                          → 200, 3 18000
```

</details>

<details markdown="1">
<summary>2 · 가설과 점검 순서 / Compare hypotheses</summary>

실습에서는 이름 서비스 전환기(NSS)가 조회할 출처를 명령 한 번에 한해 바꿉니다. 로컬 파일만 보면 서비스 이름을 못 찾지만 DNS는 주소를 줍니다. 호스트의 설정 파일은 수정하지 않습니다.

The lab selects one Name Service Switch (NSS) source for a single lookup. Local files lack the service name, while DNS returns an address. The host configuration stays intact.

실제 장애에서는 앱과 같은 컨테이너에서 `getent ahosts`와 DNS 직접 조회를 비교하고 `/etc/nsswitch.conf`의 hosts 항목, `/etc/resolv.conf`와 앱의 이름 해석기를 확인합니다. DNS 성공만으로 TCP 연결은 검증되지 않습니다.

In the application container, compare the system lookup with a DNS query. Check the hosts entry, resolver configuration and the application’s resolver. A DNS answer alone cannot establish TCP connectivity.

</details>

## 직접 실습 / Run the lab

<details class="skydive" markdown="1">
<summary>Skydive와 연습하기 / Practice with Skydive</summary>

**실습 목표** 이름 조회 실패와 포트 연결 실패를 구별합니다.

**Goal** Separate a name lookup failure from a TCP connection failure.

1. **Skydive에 요청** “결론은 숨기고 내 가설을 반박할 질문을 하나만 해 줘.”<br>**Ask Skydive** “Keep the answer hidden. Ask one question that challenges my hypothesis.”
2. **직접 실습** 예상값을 먼저 적은 다음, 기록이나 실행 결과와 대조하세요.<br>**Try it** Predict a value, then check it against the evidence or the output.
3. **결과 확인** 예측과 달랐던 값 하나 또는 가설을 기각할 조건 하나를 말하세요.<br>**Check** Name one surprise or one observation that would rule out your hypothesis.

[Skydive 사용법 / Skydive guide](../../../foundations/preparation.md#skydive)

</details>

저장소 최상위 폴더의 Linux 또는 WSL2 터미널에서 실행하세요.

Run from the repository root in a Linux or WSL2 terminal.

```bash
python3 job-interview/systems/labs/web.py dns
```

DNS만 사용한 결과와 기본 조회가 같은지 확인합니다. 파일 조회 실패는 의도한 조건입니다. 마지막에 컨테이너 안에서 서비스 이름으로 실제 주문 응답을 확인합니다. IP는 달라질 수 있습니다.

Compare DNS-only and default lookups. The file-only miss is intentional. The final request checks the order through the service name inside the container. The address may vary.

## 면접 후속 질문 / Interview follow-up

서버에서 SYN 수신과 SYN-ACK 송신만 관찰했다면 클라이언트가 응답을 받았다고 결론 내릴 수 있나요?

A server trace shows an incoming SYN and an outgoing SYN-ACK. Does that prove the client received it?

<details markdown="1">
<summary>답변 예시 / Sample answer</summary>

클라이언트에서도 같은 연결의 패킷을 확인하겠습니다. SYN-ACK 수신과 마지막 ACK 송신을 따로 확인해야 조사할 구간을 좁힐 수 있습니다.

I’d capture the same connection on the client. I’d check whether the SYN-ACK arrived and whether the client sent the final ACK.

</details>

[요청 한 번의 여행 / Request path](../../../service-network/basics/00-request-path.md) · [getent 매뉴얼 / Manual](https://man7.org/linux/man-pages/man1/getent.1.html)

[이전 사건 / Previous case](01-gateway.md) · [다음 사건 / Next case](03-log.md) · [실행 기록 / Validation](../labs/validation.md)
