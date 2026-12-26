# 06. 패킷을 빠르게 보냈는데 한 건이 사라졌다면

[← 05 XDP](05-xdp.md) · [12주 학습 순서](../README.md) · [용어 사전](../glossary.md) · [07 디스크 읽기 →](07-io.md)

지난주에는 파일을 저장할 서버를 찾아 요청을 보냈습니다. 이번에는 파일을 전송하는 사람이 휴대전화의 5G 회선을 쓴다고 생각해 보세요. 통신사 망 안에는 서로 다른 가입자의 패킷을 받아 목적지로 전달하는 서버가 있습니다. 이 서버가 밀리면 파일을 받는 쪽에 아무리 여유가 있어도 전송이 늦어집니다.

초당 300만 패킷을 보냈다는 수치를 받았습니다. 다섯 번 반복했는데 마지막 회차에서 한 건이 빠졌습니다. 이 조건을 무손실로 보고해도 될까요? 이번 주에는 **보낸 양과 올바르게 받은 양을 따로 세고**, 전용 CPU와 NIC를 배정할 근거를 찾습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| UPF | 가입자별 전달 창구 | 5G 코어에서 가입자 세션에 맞춰 데이터 패킷을 처리하고 전달하는 기능 |
| SR-IOV | 한 장치가 여러 전용 창구를 제공 | 하나의 장치를 여러 가상 기능(VF)으로 나눠 각 기능을 별도의 PCI 장치처럼 쓸 수 있게 하는 기술 |
| VFIO | 허용 범위가 있는 장치 사용권 | 이 실습에서는 IOMMU로 DMA 범위를 제한하면서 사용자 공간에서 장치를 다루는 Linux 인터페이스 |
| DPDK와 폴 모드 드라이버(PMD) | 도착함을 계속 확인하는 담당자 | 사용자 공간에서 NIC 큐를 반복 확인하고 여러 패킷을 묶어서 처리할 수 있는 라이브러리와 드라이버 |
| AF_PACKET | Linux의 패킷 접수 창구 | 네트워크 장치 수준에서 프레임을 송수신하는 Linux 패킷 소켓 |
| pps | 초마다 지나간 건수 | 초당 처리한 패킷 수. 1Mpps는 100만 pps |

## 2. 구조

**그림 6-1. 물리 구조: 5G 코어의 시험 서버와 전용 장치**

```mermaid
flowchart TB
    G["시험 송신기"] -->|"가입자 쪽 시험 패킷"| INP
    subgraph HOST["UPF 실습 서버"]
        subgraph NODE["NUMA 노드 0"]
            INP["수신 VF"] -->|"DMA로 기록"| RAM["패킷 버퍼"]
            CPU["전용 CPU"] -->|"버퍼를 읽고 처리"| RAM
            RAM -->|"DMA로 읽기"| OUTP["송신 VF"]
        end
        MGMT["관리 NIC와 관리 CPU"]
    end
    OUTP -->|"처리한 패킷"| R["시험 수신기"]
```

지난 [NUMA 과정의 Kubernetes 배치](../../numa/kubernetes.md)를 다시 펼쳐 보세요. VF가 할당돼도 CPU나 버퍼가 멀리 놓일 수 있습니다. DPDK를 켜면서 NUMA 위치까지 바꾸면 어느 변화가 결과에 영향을 줬는지 구분하기 어렵습니다.

**그림 6-2. 논리 구조: 같은 UPF가 두 가지 방식으로 패킷을 읽는 경우**

```mermaid
flowchart LR
    V["수신 VF"] -->|"커널 드라이버"| K["AF_PACKET"]
    V -->|"지원 PMD"| D["DPDK"]
    K -->|"패킷 전달"| U["가입자 세션과 전달 규칙"]
    D -->|"패킷 전달"| U
    U -->|"규칙을 적용"| O["출력 패킷"]
```

[OMEC UPF](https://github.com/omec-project/upf)는 AF_PACKET, AF_XDP, DPDK 모드를 지원합니다. 같은 구현에서 입력 방식을 바꿀 수 있으므로 가입자 처리 규칙을 고정한 비교가 가능합니다. 각 모드의 장치 드라이버 요구사항은 다를 수 있습니다.

## 3. 동작 흐름

**그림 6-3. 동작 흐름: 한 건의 시험 패킷 추적**

```mermaid
sequenceDiagram
    autonumber
    participant G as 시험 송신기
    participant N as 수신 NIC
    participant W as UPF 작업자
    participant R as 시험 수신기
    G->>N: 내부 데이터에 일련번호를 넣은 패킷
    loop 전용 CPU에서 수신 큐 확인
        W->>N: 완료된 수신 항목 조회
        N-->>W: 읽을 수 있는 항목
    end
    W->>W: 세션 규칙 확인과 터널 헤더 처리
    W->>R: 송신 NIC를 통해 전달
    R->>R: 일련번호와 예상 결과 대조
```

터널 헤더를 벗기면 입력과 출력의 바이트 수가 달라집니다. 여기서는 시험 패킷 하나가 올바른 출력 한 건으로 이어지는 규칙을 씁니다. 내부 데이터에 넣은 일련번호로 누락과 중복을 찾습니다. 1번이 두 번 도착하고 2번이 빠지면 단순 수신 수는 맞아도 전송은 실패입니다.

## 4. 기능 한눈에

| 질문 | 확인 지점 |
| --- | --- |
| 어떤 물리 포트에서 VF를 만들었나 | PF의 `sriov_totalvfs`, `sriov_numvfs`, `virtfn*`와 VF의 `physfn` |
| 어떤 드라이버가 해당 VF를 쓰나 | PCI 장치의 `driver`와 `iommu_group/devices` |
| CPU와 메모리가 같은 곳에 있나 | `numa_node`, 프로세스의 `Cpus_allowed_list`, `numa_maps`, 앱의 버퍼 풀 로그 |
| 전달 중 어디에서 잃었나 | 시험 송신·수신 수, 포트 드롭, UPF 규칙별 카운터 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　패킷 전송 속도와 앱 처리 속도 → 전송량과 서비스 지연의 차이

1. **Skydive에 요청** “이 실습에서 ‘패킷 전송 속도와 앱 처리 속도’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 6-1. 장치 없이 무손실 구간 판정하기’입니다.
3. **결과 확인** **전송량과 서비스 지연의 차이**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 1억 8천만 패킷 중 하나가 사라지면 무손실인가요?

실행기 계획 · 출력 대조 1 / 기본 제외 3 · [Skydive 사용법](../../preparation.md#skydive)

</details>

### LAB 6-1. 장치 없이 무손실 구간 판정하기

[분석기](../labs/network/report.py)를 저장소 루트에서 실행합니다. 기본 자료는 60초씩 다섯 번 측정했다고 가정한 **가상 기록**입니다. [실습 환경](../environment.md)에 따라 여기서 시작해 6-2와 6-3을 선택합니다.

```bash
python3 foundations/acceleration/labs/network/report.py upf
```

**예상 출력**

<!-- lab: expect match=contains -->
```text
af_packet 2000000pps pass=5/5
af_packet 3000000pps pass=4/5
...
highest_tested_lossless_pps=2000000
...
dpdk 3000000pps pass=5/5
dpdk 4000000pps pass=4/5
highest_tested_lossless_pps=3000000
```

3Mpps에서 60초 동안 보낸 패킷은 1억 8천만 건입니다. AF_PACKET의 마지막 회차에서 딱 한 건이 사라지면 손실률을 소수 둘째 자리까지 표시했을 때 0.00%가 됩니다. 그래서 비율을 반올림하기 전에 정수로 대조합니다.

AF_PACKET은 시험한 값 중 2Mpps까지, DPDK는 3Mpps까지 다섯 번 모두 통과했습니다. 2.5Mpps는 아직 모릅니다. 다음에 보낼 부하를 직접 골라 보세요. 이 수치는 판정 연습용이며 실제 장치의 성능을 예측하지 않습니다.

### LAB 6-2. 물리 포트 없이 DPDK 작업자 관찰하기

선택 실습입니다. DPDK 23.11 계열의 `dpdk-testpmd`와 [NULL 가상 드라이버](https://doc.dpdk.org/guides-23.11/nics/null.html)가 있는 격리된 Ubuntu 시험 환경에서 진행합니다. 이 드라이버는 테스트용 패킷을 자체 생성합니다. `--no-pci`로 실제 PCI 장치 탐색을 제외하고 `--no-huge`로 일반 메모리를 사용합니다. [DPDK 실행 옵션](https://doc.dpdk.org/guides-23.11/linux_gsg/linux_eal_parameters.html)

<!-- lab: skip reason="선택 도구가 설치된 VM에서 두 논리 CPU를 사용해 대화형으로 관찰" -->
```bash
(
    set -eu
    command -v dpdk-testpmd
    cpus=$(python3 -c 'import os; a=sorted(os.sched_getaffinity(0)); print(",".join(map(str,a[:2])))')
    [[ $cpus == *,* ]] || { echo "두 개의 논리 CPU가 필요합니다"; exit 1; }
    echo "$cpus"
    dpdk-testpmd -l "$cpus" --no-pci --no-huge -m 128 --vdev net_null0 -- \
      -i --nb-cores=1 --total-num-mbufs=4096 --port-topology=loop --forward-mode=io
)
```

`testpmd>`가 보이면 다음을 한 줄씩 입력합니다. `start` 직후 한 작업자가 코어를 계속 사용할 수 있어 몇 초만 관찰하고 `stop`과 `quit`으로 마칩니다. [testpmd 실행 방법](https://doc.dpdk.org/guides-23.11/testpmd_app_ug/run_app.html) · [포트 통계](https://doc.dpdk.org/guides-23.11/testpmd_app_ug/testpmd_funcs.html)

```text
show port info all
show port stats all
start
show port stats all
stop
quit
```

첫 화면의 포트가 `net_null0`인지 확인합니다. 전달을 시작한 뒤 수신·송신 통계가 늘고 멈춘 뒤에 작업 요약이 표시되는지 기록하세요. 가상 포트만 썼으므로 실제 회선 속도나 VF 처리량은 이 결과로 판단할 수 없습니다.

[WSL2 실행 기록](../labs/validation.md)에서도 시작 전에는 RX와 TX가 모두 0이었고, 중지한 뒤 전달 요약에서 두 값이 같았습니다. 메모리 잠금에 실패했다는 `mlockall` 경고가 있어 기능 확인까지만 기록했습니다.

### LAB 6-3. VF가 있는 장비에서 데이터 경로 확인하기

아래 블록은 준비된 시험용 PF의 정보를 읽습니다. 실습용 VF가 없다면 6-1 결과로 판정 연습을 마칩니다.

<!-- lab: skip reason="실습 서버의 물리 포트와 제공된 VF를 읽는 명령" -->
```bash
(
    set -eu
    pf=ens5f0
    root="/sys/class/net/$pf/device"
    cat "$root/sriov_totalvfs" "$root/sriov_numvfs"
    for vf in "$root"/virtfn*; do
        [ -L "$vf" ] || continue
        readlink -f "$vf"
        cat "$vf/numa_node"
        readlink "$vf/driver" || echo "장치 드라이버 미연결"
        ls "$vf/iommu_group/devices" || echo "IOMMU 그룹 미확인"
    done
)
```

PF와 VF는 서로 다른 PCI 주소를 갖습니다. VFIO 경로에서는 실습에 배정된 장치만 해당 격리 그룹에 속하는지 확인합니다. 그룹에 관리 장치가 섞여 있거나 IOMMU를 확인하기 어렵다면 진행을 보류합니다. 일부 PMD는 커널 드라이버를 유지하므로 장치별 설명서를 먼저 확인합니다. [Linux SR-IOV](https://docs.kernel.org/PCI/pci-iov-howto.html) · [VFIO 그룹](https://docs.kernel.org/driver-api/vfio.html) · [DPDK 드라이버 선택](https://doc.dpdk.org/guides/linux_gsg/linux_drivers.html)

### LAB 6-4. 5G 시험망에서 두 경로 비교하기

이미 구성된 **격리된 OMEC 시험망**과 양쪽 시험기가 있는 경우에만 진행합니다. 가입자 세션 수, 입력 프레임 크기, 전달 규칙, 포트와 NUMA 위치, 워커 수와 코어 예산을 기록합니다. 모든 시험 패킷이 통과하도록 설계한 세션을 씁니다. [OMEC 설정 예](https://github.com/omec-project/upf/blob/main/conf/upf.jsonc) · [RFC 2544 처리량 측정 절차](https://www.rfc-editor.org/rfc/rfc2544#section-26.1)

1. 현재 배포 설정, PCI 주소, 드라이버와 장치 할당 목록을 저장합니다. 같은 이미지의 `conf/upf.jsonc`에서 `mode`가 각각 `af_packet`과 `dpdk`인 두 구성을 준비합니다. 포트가 같은 VF에 대응하는지, 드라이버가 각 모드에 맞는지 확인합니다.
2. 각 조건에서 소량의 시험 패킷으로 세션 규칙과 출력 일련번호를 먼저 대조합니다. 생성기와 수신기 자체가 목표 부하를 처리할 수 있는지도 별도로 확인합니다.
3. 한 번에 한 구성만 가동합니다. 준비 구간을 제외하고 고정된 초당 패킷 수로 60초간 보냅니다. 전송이 끝나고 남은 패킷이 도착할 시간을 동일하게 둡니다. 같은 부하에서 실행 순서를 바꿔 가며 조건별 5회 이상 반복합니다.
4. 한 실행을 CSV 한 줄로 적습니다. `sent`는 실제 시험 송신 수, `unique_ok`는 일련번호와 결과가 맞는 고유 수신 수, `duplicates`는 중복 수입니다. 형식 예시는 `af_packet,60,120000000,120000000,0`입니다. 카운터에는 시험 패킷만 포함합니다.
5. 부하를 바꿔 반복하고 수집한 모든 행에 아래 헤더를 붙여 `upf.csv`로 저장합니다. 구성별 p99 지연과 유휴 CPU 점유도 별도 열람 자료로 남깁니다.

```text
mode,seconds,sent,unique_ok,duplicates
```

<!-- lab: skip reason="직접 수집한 시험망 CSV가 필요" -->
```bash
python3 foundations/acceleration/labs/network/report.py upf upf.csv
```

시험기를 멈추고 시험 배포를 내린 뒤 이전 장치 할당과 UPF 배포 구성을 복원합니다. 6-3의 PCI 주소·드라이버와 복구 전 기록을 대조하고 기존 세션의 소량 전송이 다시 성공하는지 확인합니다. 이 과제는 무손실 구간을 찾는 연습이며 RFC 전체 시험을 대체하지 않습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 폴링 코어 | 유휴 상태에도 CPU를 점유할 수 있음 | 무손실 처리량과 필요한 전용 코어 수를 함께 보고 |
| 시험 부하 간격 | 2와 3Mpps 사이의 한계는 아직 모름 | 통과와 실패 사이를 더 작은 간격으로 재시험 |
| 순서가 뒤섞인 결과 | 낮은 부하에서만 손실이 난다면 환경 변동 가능 | 모든 회차를 확인하고 CPU 경쟁과 시험기를 먼저 점검 |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인과 복구 |
| --- | --- | --- |
| `net_null0` 생성 실패 | NULL 드라이버가 없는 설치본 | 패키지의 가상 드라이버 지원과 `dpdk-testpmd --help` 확인 |
| VF가 목록에 없음 | PF 선택 오류 또는 VF 미할당 | `sriov_numvfs`와 배정 내역 대조. 다른 작업이 쓰는 VF 수는 유지 |
| UPF 출력 수가 적음 | 세션 폐기 규칙, 포트 손실, 시험기 한계 | UPF 규칙 카운터와 포트별 수를 비교한 뒤 낮은 부하에서 다시 시작 |

## 확인 문제

1. 1억 8천만 패킷 중 하나가 사라지면 무손실인가요?
2. VF를 할당하면 CPU와 버퍼도 가까운 곳에 놓일까요?
3. 가상 드라이버의 초당 패킷 수를 물리 회선 속도로 바꿔도 될까요?

<details>
<summary>해설 보기</summary>

1. 한 건이라도 누락되면 해당 부하의 무손실 조건을 만족하지 않습니다.
2. CPU의 실제 실행 위치와 버퍼 메모리 위치를 따로 확인해야 합니다.
3. 가상 드라이버에서는 물리 NIC와 링크를 거치지 않으므로 회선 성능을 추정할 수 없습니다.

</details>

이제 처음의 백업 서버로 돌아갑니다. 네트워크에 여유가 있는데 파일 목록을 조회하는 화면도 느리다면 [다음 주에는 디스크 읽기](07-io.md)를 살펴볼 차례입니다.
