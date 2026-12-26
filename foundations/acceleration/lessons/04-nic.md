# 04. 백업 속도는 같은데 CPU를 덜 썼다면

[← 03 메모리 배치](03-memory.md) · [12주 학습 순서](../README.md) · [용어 사전](../glossary.md) · [05 XDP →](05-xdp.md)

새벽 백업이 시작되면 관리 화면의 작은 요청까지 느려집니다. 송신 서버와 수신 서버의 평균 CPU 사용률은 둘 다 30%쯤입니다. 그런데 수신 서버의 코어별 그래프를 펴 보니 한 코어만 가득 차 있습니다. 평균값이 감춘 일이 하나 더 있겠네요.

수신 서버에서는 **어느 CPU가 패킷을 받는지**, 송신 서버에서는 **같은 양을 보내는 데 CPU를 얼마나 쓰는지** 확인해 봅시다. 두 질문을 한꺼번에 풀려고 양쪽 설정을 동시에 바꾸면 나중에 어느 쪽이 효과를 냈는지 알기 어렵습니다.

[실습 환경](../environment.md)에서 일반 PC로는 LAB 4-1, Linux에서는 4-2까지, 전용 링크가 있는 경우에는 4-3까지 진행합니다. 모든 명령은 저장소 루트에서 실행합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 수신 큐(RX queue) | 도착 순서대로 놓는 줄 | 네트워크 카드와 드라이버가 수신한 패킷의 위치와 상태를 주고받는 대기열 |
| RSS | 연결별 창구 배정 | NIC가 주소와 포트 등으로 흐름을 구분해 여러 수신 큐에 배치하는 기능 |
| TSO | 큰 묶음을 발송 직전에 나누기 | 송신 측이 준비한 큰 TCP 데이터를 NIC가 전송 단위로 분할하는 기능 |
| 체크섬 오프로드 | 검산 맡기기 | 여기서는 송신 체크섬 계산을 NIC가 담당하는 기능 |
| GSO와 GRO | 나눠 보내기와 모아 읽기 | Linux가 송신 데이터를 소프트웨어로 분할하거나 수신 데이터를 묶어 처리하는 기능 |

## 2. 구조

**그림 4-1. 물리 구조: 전용 링크로 연결한 두 호스트**

```mermaid
flowchart TB
    subgraph S["송신 서버"]
        P["iperf3 클라이언트"] -->|"TCP 송신"| TX["실습 NIC<br/>198.18.0.1"]
    end
    subgraph R["수신 서버"]
        RX["실습 NIC<br/>198.18.0.2"] -->|"큐 0 처리"| C0["CPU 2"]
        RX -->|"큐 1 처리"| C1["CPU 3"]
    end
    TX -->|"격리된 직접 연결"| RX
```

그림의 CPU 번호는 예입니다. [CPU와 IRQ 실습](02-cpu.md)에서 읽은 실제 인터럽트 배치와 비교하세요. 한 큐에서 처리하는 흐름이 많거나, 여러 큐의 인터럽트를 한 CPU가 처리하면 같은 증상이 나타납니다.

**그림 4-2. 논리 구조: TCP 한 연결과 여러 연결의 수신 분배**

```mermaid
flowchart LR
    A["연결 A"] -->|"해시 계산"| H["RSS 분배표"]
    B["연결 B"] -->|"해시 계산"| H
    C["연결 C"] -->|"해시 계산"| H
    H -->|"예시 A와 C"| Q0["수신 큐 0"]
    H -->|"예시 B"| Q1["수신 큐 1"]
```

하나의 TCP 연결은 보통 같은 큐로 들어갑니다. 파일 하나를 연결 한 개로 보내면서 수신 큐만 늘리면 새 큐가 한가할 수도 있습니다. 먼저 동시 연결 수를 확인하는 이유입니다. [Linux RSS 동작 원리](https://docs.kernel.org/networking/scaling.html)

## 3. 동작 흐름

**그림 4-3. 동작 흐름: IPv4 TSO를 바꿨을 때 분할하는 위치**

```mermaid
sequenceDiagram
    autonumber
    participant S as 송신 Linux
    participant T as 송신 NIC
    participant R as 수신 NIC
    alt TSO를 쓰는 TCP 전송
        S->>T: 큰 데이터와 분할 정보 전달
        T->>T: TCP 세그먼트로 분할
    else 소프트웨어 분할
        S->>S: 커널에서 분할
        S->>T: 분할한 데이터 전달
    end
    T->>R: 링크의 전송 단위에 맞춰 송신
```

TSO를 켜도 케이블의 속도는 같습니다. 링크가 이미 가득 찼다면 송신 CPU가 다른 일에 쓸 시간을 확보했는지 봅니다. 송신 체크섬을 끄면 TSO도 함께 꺼질 수 있으므로 이번에는 체크섬을 그대로 둡니다. [Linux 세그먼트 처리](https://docs.kernel.org/networking/segmentation-offloads.html) · [체크섬 오프로드](https://docs.kernel.org/networking/checksum-offloads.html)

## 4. 기능 한눈에

| 알고 싶은 것 | 확인할 값 |
| --- | --- |
| 수신 큐가 몇 개인가 | `ethtool -l`의 현재 채널 수와 `/sys/class/net/장치/queues/rx-*` |
| 어떤 큐에 실제로 들어갔나 | `ethtool -x`의 분배표와 `ethtool -S`의 큐별 패킷 증가량 |
| 어느 CPU가 처리했나 | `/proc/interrupts`, `/proc/softirqs`의 `NET_RX` 차이와 코어별 CPU 시간 |
| 송신 기능이 변했나 | `ethtool -k`의 `tx-tcp-segmentation`, 송신 체크섬, GSO |
| 같은 일을 끝냈나 | 수신 완료 바이트, 수신 소요 시간, 송신 호스트 CPU초 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 입력의 처리 방식 → 완료 시간과 CPU 소비의 차이

1. **Skydive에 요청** “이 실습에서 ‘같은 입력의 처리 방식’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 4-1. 같은 속도라는 숫자 뒤를 읽기’입니다.
3. **결과 확인** **완료 시간과 CPU 소비의 차이**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 파일 하나를 한 연결로 보낼 때 수신 큐 8개가 모두 바쁠까요?

실행기 계획 · 출력 대조 1 / 기본 제외 4 · [Skydive 사용법](../../preparation.md#skydive)

</details>

### LAB 4-1. 같은 속도라는 숫자 뒤를 읽기

[네트워크 분석기](../labs/network/report.py)는 CSV 없이 실행하면 **계산 연습용 가상 자료**를 만듭니다. 지금은 데이터가 밖으로 나가지 않습니다.

```bash
python3 foundations/acceleration/labs/network/report.py nic
```

**예상 출력**

<!-- lab: expect match=contains -->
```text
off n=5 median_GiB/s=1.000 median_CPU_s/GiB=0.600
on n=5 median_GiB/s=1.000 median_CPU_s/GiB=0.400
```

두 조건 모두 초당 1GiB를 받았습니다. CPU 한 개가 1초 일하면 1 CPU초입니다. 1GiB를 보낼 때 0.6 CPU초에서 0.4 CPU초로 줄었다면 같은 양에 드는 CPU 시간은 약 33% 감소했습니다. 관리 화면 응답도 나아졌는지는 같은 요청 부하에서 별도로 재야 합니다.

### LAB 4-2. 수신 큐가 실제로 일했을까

Linux의 실습 인터페이스를 선택하고 같은 시간만큼 두 번 관찰합니다. 아래 명령은 설정을 읽습니다.

<!-- lab: skip reason="실습 환경의 수신 인터페이스 이름 선택" -->
```bash
ip -br link
dev=ens5
ethtool -i "$dev"
ethtool -l "$dev"
ethtool -x "$dev"
ethtool -k "$dev"
ethtool -S "$dev"
grep NET_RX /proc/softirqs
cat /proc/interrupts
```

전송 직전과 직후의 값을 빼 보세요. 예를 들어 큐 0에서 98만, 큐 1에서 2만 개가 늘었다면 98%가 큐 0으로 왔습니다. 연결 한 개로 재현한 결과와 여러 연결로 재현한 결과를 구분하세요. 연결 수까지 바꾼 실험으로 RSS 설정 자체의 개선 폭을 계산할 수는 없습니다. 드라이버가 큐별 통계를 제공하지 않으면 미확인으로 남깁니다. [ethtool 사용법](https://man7.org/linux/man-pages/man8/ethtool.8.html)

### LAB 4-3. 전용 링크에서 송신 TSO만 바꿔 보기

두 Ubuntu 호스트에 `iperf3`, `ethtool`, `iproute2`, Python 3이 필요합니다. **관리망과 분리한 직결 포트**에 송신 `198.18.0.1/30`, 수신 `198.18.0.2/30`을 미리 준비합니다. 이 주소는 [장비 시험용 대역](https://www.iana.org/assignments/iana-ipv4-special-registry)에 속합니다. 운영 장비·원격 접속용 포트에서는 4-1로 마칩니다.

수신 호스트에서 실습 주소에만 서버를 엽니다. 실험이 끝나면 이 터미널에서 `Ctrl+C`로 종료합니다.

<!-- lab: skip reason="격리한 수신 호스트의 별도 터미널" -->
```bash
iperf3 -s -B 198.18.0.2
```

송신 호스트의 로컬 콘솔에서 장치 이름을 맞추고 경로를 확인합니다. [TSO 측정 도구](../labs/network/tso.py)는 옵션이 없으면 상태만 읽습니다.

<!-- lab: skip reason="송신 실습 NIC와 실제 라우팅 확인" -->
```bash
dev=ens5
ip route get 198.18.0.2
python3 foundations/acceleration/labs/network/tso.py "$dev"
```

경로에 `dev ens5 src 198.18.0.1`이 보이고 게이트웨이가 없어야 합니다. `[fixed]`나 `unsupported`면 중단하세요. 아래 블록은 명시적으로 실험을 선택했을 때만 실행합니다. **총 12GiB**를 전송하며 송신 설정을 일시 변경합니다. 각 전송은 45초 안에 완료할 수 있어야 합니다.

<!-- lab: skip reason="격리된 전용 링크에서만 IPv4 TSO를 변경하고 복구" -->
```bash
(
    set -eu
    dev=ens5
    out=$(mktemp -d)
    echo "$out"
    ethtool -k "$dev" > "$out/before"
    sudo -v
    python3 foundations/acceleration/labs/network/tso.py "$dev" --dedicated-test-link > "$out/raw.csv"
    ethtool -k "$dev" > "$out/after"
    diff -u "$out/before" "$out/after"
    python3 foundations/acceleration/labs/network/report.py nic "$out/raw.csv"
)
```

1. 송신기는 `off → on → on → off`를 세 번 반복합니다. 매회 같은 1GiB를 보내고 수신 호스트가 보고한 완료 바이트와 시간을 읽습니다. [iperf3 옵션](https://software.es.net/iperf/invoking.html)
2. `cpu_s`는 전송 전후 송신 호스트 전체의 사용자·nice·시스템·IRQ·softirq 시간을 합한 차이입니다. 다른 작업이 섞이면 그 비용도 들어갑니다. 같은 서버의 유휴 구간도 관찰하세요. [Linux CPU 시간](https://man7.org/linux/man-pages/man5/proc_stat.5.html)
3. 도구가 처음 설정으로 돌린 뒤 `diff`가 비어 있어야 합니다. 출력된 디렉터리의 원자료와 설정을 보관하세요. 측정 중 오류가 나면 일부 결과로 결론 내리지 않습니다.
4. 전송 시간과 CPU초가 달라졌는지 기록합니다. 실제 하드웨어 분할 여부를 입증하려면 드라이버가 제공하는 TSO 처리 카운터의 증가량도 대조하세요. 설정만 확인했다면 보고서에 그 범위를 적습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| VM 안의 NIC | 가상 장치가 기능을 대신 제공할 수 있음 | 관측 범위를 게스트로 한정 |
| RSS와 IRQ | 수신 큐와 처리 CPU가 다를 수 있음 | 분배표와 실제 카운터를 함께 확인 |
| 짧은 전송 | 프로세스 시작 시간과 계측 단위의 영향이 큼 | 원자료의 범위를 제시하고 차이가 작으면 판정 보류 |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인과 복구 |
| --- | --- | --- |
| `default-route device` 또는 경로 오류 | 관리망을 선택했거나 우회 경로가 있음 | `ip route get 198.18.0.2`와 기본 경로를 읽고 전용 링크가 준비될 때까지 중단 |
| 다른 기능도 바뀌었다는 경고 | 드라이버가 기능을 함께 조정 | 처음 저장한 `before`와 현재 `ethtool -k`를 비교하고 이 장치의 단일 변수 실험은 보류 |
| 강제 종료 후 설정 불일치 | 프로세스 강제 종료나 전원 차단으로 복구 생략 | 도구가 시작할 때 출력한 복구 명령을 같은 장치에서 실행하고 원본과 다시 대조 |

## 확인 문제

1. 파일 하나를 한 연결로 보낼 때 수신 큐 8개가 모두 바쁠까요?
2. 처리량이 그대로여도 얻는 것이 있나요?
3. TSO를 바꿀 때 송신 체크섬을 함께 바꾸면 어떤 문제가 생길까요?

<details>
<summary>해설 보기</summary>

1. 보통 한 흐름은 한 큐에 배정됩니다. 여러 흐름도 같은 큐에 배정될 수 있습니다.
2. 같은 수신량에 필요한 송신 CPU초가 줄면 다른 작업에 쓸 수 있는 CPU 시간이 늘어납니다.
3. 서로 의존하는 두 기능의 효과를 나누기 어렵습니다. 매번 적용된 기능 목록을 확인합니다.

</details>

이번에는 두 서버가 직접 연결됐습니다. [다음 주](05-xdp.md)에는 요청을 받은 서버가 다른 서버로 다시 전달해야 할 때 어디에서 시간이 드는지 살펴봅니다.
