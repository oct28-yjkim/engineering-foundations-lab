# 00. 백업이 늦어진 날, 어느 서버에서 다시 해 볼까

[← NUMA 실습](../../numa/README.md) · [12주 학습 순서](../README.md) · [용어 사전](../glossary.md) · [01 커널 빌드 →](01-kernel.md)

여기서는 메모리에서 실행할 최소 루트 파일시스템을 만듭니다. 디스크에 설치한 Ubuntu가 필요하면 [ISO로 가상 디스크 빌드하기](../../numa/platform-build.md)를 먼저 진행하세요.

어제는 새벽 두 시에 끝났던 백업이 오늘은 세 시가 되어도 끝나지 않습니다. 옆 서버에서 같은 파일을 보내 보니 훨씬 빨리 끝납니다. 두 서버 모두 Ubuntu 24.04라고 적혀 있습니다. 그렇다면 느린 서버의 네트워크 카드부터 바꿔야 할까요?

우선 두 서버의 `uname -r` 결과가 다르다고 가정해 보세요. 커널이 다르면 같은 카드에도 다른 버전의 드라이버가 붙을 수 있습니다. 가상 머신(VM)에서 보이는 카드가 실제 물리 카드와 다를 수도 있고요. **다음 실험을 다시 할 수 있도록 무엇을 설치했고 어떤 장치가 보였는지** 먼저 남깁니다.

이번 주에는 서버의 장치 하나를 찾아 주소와 드라이버를 기록하고, 다음 주에 직접 부팅할 Ubuntu 사용자 공간을 파일 하나로 조립합니다. [실습 환경](../environment.md)에서 자신의 장비로 할 수 있는 범위를 먼저 확인하세요.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 루트 파일시스템(rootfs) | 처음 열리는 파일 서랍 | `/` 아래의 실행 파일, 라이브러리와 설정을 담은 트리 |
| 초기 RAM 파일시스템(initramfs) | 부팅 때 메모리에 푸는 짐 | 부팅할 때 커널이 메모리에 풀어 놓는 파일 묶음. 처음 실행할 프로그램과 필요한 파일이 들어 있습니다. |
| PCIe와 PCI 주소(BDF) | 장치가 연결된 길과 번지 | 장치 연결 규격과 `도메인:버스:장치.기능` 형식의 식별자 |
| DMA | 운송을 장치에 맡기기 | CPU가 설정한 버퍼에 장치가 직접 데이터를 읽고 쓰는 방식 |
| IOMMU | 장치 전용 주소 변환표 | 장치가 사용하는 주소를 메모리 주소에 대응시키고 접근 범위를 제한하는 하드웨어 |
| NIC | 네트워크 출입구 | 데이터를 송수신하는 네트워크 인터페이스 카드 |

## 2. 구조

**그림 0-1. 물리 구조: 백업 데이터를 읽고 보내는 장치**

```mermaid
flowchart LR
    SSD["NVMe SSD"] -->|읽기 DMA| RAM["호스트 RAM"]
    CPU["CPU"] <-->|버퍼 처리| RAM
    RAM -->|송신 DMA| NIC["NIC"]
    NIC --> R["백업 수신 서버"]
```

디스크에 있던 파일이 호스트 메모리를 지나 NIC로 나가는 한 가지 예입니다. 이미 캐시에 있는 데이터는 디스크를 다시 읽지 않을 수 있습니다. IOMMU가 활성화되면 장치의 DMA 주소 변환과 접근 제한에 관여합니다. 주소 변환을 위해 파일을 한 번 더 복사하는 단계가 생기는 것은 아닙니다. [Linux DMA 가이드](https://docs.kernel.org/core-api/dma-api-howto.html) · [IOMMU 그룹](https://docs.kernel.org/driver-api/vfio.html)

**그림 0-2. 논리 구조: 백업 한 건에서 시작하는 12주 과정**

```mermaid
flowchart TB
    A["1~2주 · OS 조립과 시험 부팅"] --> B["3~4주 · CPU와 메모리 배치"]
    B --> C["5~7주 · 패킷이 지나는 경로"]
    B --> D["8~9주 · 파일을 읽는 경로"]
    C --> E["10주 · 암호화와 복사를 맡길 장치"]
    D --> E
    E --> F["11주 · GPU와 장치 간 전송"]
    F --> G["12주 · 클라우드 적용과 전후 비교"]
```

먼저 CPU가 바쁜지, 데이터를 기다리는지 구분합니다. 읽기가 늦으면 스토리지 쪽으로, 읽은 데이터가 전송 큐에 쌓이면 네트워크 쪽으로 갑니다. 각 주의 결론은 다음 검사를 선택하는 근거입니다.

## 3. 동작 흐름

**그림 0-3. 동작 흐름: 소스와 실행 환경을 분리해 기록하기**

```mermaid
sequenceDiagram
    participant B as 빌드용 Ubuntu VM
    participant A as Ubuntu 패키지 저장소
    participant G as 시험용 QEMU 게스트
    B->>A: 고정한 날짜의 noble 패키지 요청
    A-->>B: 서명된 배포 정보와 패키지
    B->>B: 파일 트리 조립과 버전 기록
    B->>B: 초기 파일 묶음 생성과 해시 계산
    B->>G: 다음 주에 커널과 함께 전달
    G-->>B: 배포판과 커널 버전과 장치 이름
```

여기서 VM이 두 번 등장합니다. **빌드용 VM**에는 작업 파일과 컴파일러가 남습니다. 그 안에서 띄울 **시험용 게스트**는 결과물을 메모리에 풀고 확인한 뒤 종료합니다. 앞으로 실제 장치 성능은 측정 대상 서버에서 따로 잽니다.

## 4. 기능 한눈에

| 알고 싶은 것 | 어디서 읽을까 |
| --- | --- |
| 실행 중인 커널과 CPU 배치 | `uname -r`, `lscpu -e=CPU,CORE,SOCKET,NODE` |
| PCI 주소와 장치에 연결된 드라이버 | `lspci -Dnnk`, `ethtool -i`의 `bus-info` |
| 장치의 NUMA 노드와 격리 단위 | `/sys/bus/pci/devices/<BDF>/numa_node`, `iommu_group` |
| 파일 묶음의 정체 | `dpkg-query`로 설치 버전, `sha256sum`으로 생성물 확인 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　장비별 가속 기능과 작업 특성 → 비교할 서버를 고른 근거

1. **Skydive에 요청** “이 실습에서 ‘장비별 가속 기능과 작업 특성’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 0-1. 네트워크 카드 한 장을 끝까지 추적하기’입니다.
3. **결과 확인** **비교할 서버를 고른 근거**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 같은 Ubuntu 24.04에서 드라이버 버전이 달라질 수 있는 이유는 무엇일까요?

실행기 계획 · 출력 대조 1 / 기본 제외 4 · [Skydive 사용법](../../preparation.md#skydive)

</details>

### LAB 0-1. 네트워크 카드 한 장을 끝까지 추적하기

[NUMA 플랫폼 확인 스크립트](../../numa/labs/platform-check.sh)를 재사용합니다. 저장소 루트에서 실행하세요. PCI 도구가 없는 환경에서도 커널과 CPU 배치를 남길 수 있습니다.

```bash
bash foundations/numa/labs/platform-check.sh
```

<!-- lab: expect -->
```text
os=
kernel=
online_nodes=
```

이제 인터페이스 이름을 찾고 PCI 장치 목록에서 네트워크 장치와 드라이버를 찾습니다.

<!-- lab: skip reason="학습자가 인터페이스와 실제 PCI 장치를 고르는 읽기 전용 단계" -->
```bash
ip -br link
lspci -Dnnk
```

예를 들어 백업 경로가 `ens5`라면 아래처럼 이어갑니다. 첫 줄을 실제 이름으로 바꾸세요.

<!-- lab: skip reason="선택한 NIC의 PCI 주소와 드라이버 확인" -->
```bash
(
    set -eu
    dev=ens5
    ethtool -i "$dev"
    bdf=$(ethtool -i "$dev" | awk '/^bus-info:/ {print $2}')
    if [[ -n $bdf && -d /sys/bus/pci/devices/$bdf ]]; then
        bash foundations/numa/labs/platform-check.sh "$bdf"
    else
        echo '이 인터페이스에서 직접 대응되는 PCI 장치를 찾지 못했습니다.'
    fi
)
```

`numa_node=-1`은 위치가 공개되지 않았다는 뜻입니다. `iommu_group=unavailable`도 그대로 기록합니다. 물리 장치 정보가 드러나지 않는 환경에서는 게스트에서 본 드라이버와 인터페이스까지만 경로에 적습니다.

### LAB 0-2. 다음 주에 부팅할 Ubuntu 조립하기

별도의 Ubuntu Server 24.04 **amd64 빌드 VM**을 사용합니다. 두 주를 합쳐 4 vCPU, 메모리 8 GiB, 여유 디스크 30 GiB를 권장합니다. VM 스냅샷을 먼저 만들고, 아래 작업은 VM 내부 Linux 파일시스템에서 진행합니다. `debootstrap`은 루트 권한으로 별도 디렉터리에 최소 Ubuntu를 조립합니다. [debootstrap 매뉴얼](https://manpages.debian.org/bookworm/debootstrap/debootstrap.8.en.html) · [Ubuntu Snapshot](https://snapshot.ubuntu.com/)

<!-- lab: skip reason="전용 VM에서 네트워크와 관리자 권한으로 Ubuntu 사용자 공간 생성" -->
```bash
(
    set -euo pipefail
    sudo apt-get update
    sudo apt-get install -y debootstrap ubuntu-keyring ca-certificates cpio gzip
    mkdir -m 700 "$HOME/accel-lab"
    cd "$HOME/accel-lab"
    snapshot=20250115T000000Z
    mirror="https://snapshot.ubuntu.com/ubuntu/$snapshot/"
    printf '%s\n' "$mirror" > mirror.txt
    dpkg-query -W debootstrap ubuntu-keyring > builder.tsv
    sudo debootstrap --arch=amd64 --variant=minbase --components=main,universe \
        --keyring=/usr/share/keyrings/ubuntu-archive-keyring.gpg \
        --include=busybox-static,kmod,iproute2 noble "$PWD/rootfs" "$mirror"
    sudo chroot rootfs dpkg-query -W -f='${binary:Package}\t${Version}\n' \
        | LC_ALL=C sort > packages.tsv
    sudo chroot rootfs /bin/sh -c '. /etc/os-release; echo "$PRETTY_NAME"'
    grep -E '^(busybox-static|kmod|iproute2)[[:space:]]' packages.tsv
)
```

예상 결과에는 Ubuntu 24.04 계열의 이름과 세 패키지 버전이 나타납니다. 여기서 `chroot` 안에서 `uname -r`을 실행하면 여전히 **빌드 VM의 커널**이 보입니다. 파일 트리만 바꿨기 때문입니다. 직접 만든 커널을 확인하려면 한 번 더 부팅해야 하는 이유입니다.

### LAB 0-3. 새 커널에서 가장 먼저 돌 프로그램 넣기

이 작은 OS는 백업을 실행하기 전에 부팅과 드라이버를 확인하는 데 씁니다. 첫 프로그램 `/init`이 커널 이름을 출력하고, 다음 주에 추가할 가상 네트워크 모듈 `dummy.ko`를 읽어 인터페이스를 확인합니다. 시험이 끝나면 RAM에서 실행 중인 게스트가 꺼집니다. [Linux initramfs](https://docs.kernel.org/filesystems/ramfs-rootfs-initramfs.html)

<!-- lab: skip reason="앞에서 만든 rootfs 안에 전용 초기 프로그램을 넣고 cpio 생성" -->
```bash
(
    set -euo pipefail
    cd "$HOME/accel-lab"
    sudo tee rootfs/init >/dev/null <<'INIT'
#!/bin/sh
export PATH=/usr/sbin:/usr/bin:/sbin:/bin
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
. /etc/os-release
echo "guest_os=$PRETTY_NAME"
echo "guest_kernel=$(uname -r)"
if insmod /dummy.ko numdummies=1 && ip link show dummy0; then
    echo 'probe=ok'
else
    echo 'probe=failed'
fi
busybox poweroff -f
INIT
    sudo chmod 755 rootfs/init
    sudo test -c rootfs/dev/console
    sudo bash -euo pipefail -c '
        cd rootfs
        find . -xdev -print0 | LC_ALL=C sort -z | cpio --null -o -H newc
    ' | gzip -n -1 > rootfs.cpio.gz
    sha256sum mirror.txt builder.tsv packages.tsv rootfs.cpio.gz > rootfs.sha256
    sha256sum -c rootfs.sha256
)
```

네 항목이 모두 `OK`여야 합니다. 패키지 목록은 재조립할 때 입력 차이를 찾는 데 쓰고, 해시는 지금 만든 파일이 나중에 바뀌었는지 확인하는 데 씁니다. 파일 시각과 설치 로그가 포함되므로 다시 빌드했을 때 바이트 단위로 같다는 보장은 없습니다.

**이번 주 결과물**은 장치 관찰 기록 한 줄과 `~/accel-lab`입니다. [다음 주](01-kernel.md)에 그대로 이어서 쓰세요. 전용 VM이 없다면 첫 실습과 `chroot`에서 관찰할 커널 버전 예측까지 하고, 조립·부팅 칸에는 미측정으로 기록합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 고정한 과거 패키지 시점 | 운영에 필요한 최신 수정이 빠질 수 있음 | 외부 네트워크가 없는 일회용 시험 게스트에서만 사용 |
| 작은 초기 파일 묶음 | 부팅용 커널과 영구 디스크, 서비스 관리 기능이 별도로 필요함 | 2주 차 QEMU 직접 부팅에 사용 |
| VM에서 측정한 장치 정보 | 하이퍼바이저가 장치를 가상화함 | 물리 토폴로지와 성능은 대상 장비에서 재확인 |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인과 복구 |
| --- | --- | --- |
| `mkdir`에서 이미 존재한다는 메시지 | 이전 빌드가 남음 | `ls -la ~/accel-lab` 확인 후, 기존 자료를 보존하고 새 VM 스냅샷에서 시작 |
| 저장소 서명 확인 실패 | 시간·키링·미러 문제 | `date -u`와 `mirror.txt`, `ubuntu-keyring` 버전을 확인하고 서명 검증을 유지 |
| `rootfs/dev/console` 확인 실패 | 장치 파일 생성이 제한된 호스트 | `findmnt -T ~/accel-lab`으로 위치 확인 후 전용 Ubuntu VM의 로컬 파일시스템에서 다시 생성 |

## 확인 문제

1. 같은 Ubuntu 24.04에서 드라이버 버전이 달라질 수 있는 이유는 무엇일까요?
2. `numa_node=-1`이 나온 NIC를 노드 0에 가깝다고 기록해도 될까요?
3. 패키지 목록은 같은데 빌드 해시가 달라졌다면 무엇을 확인할까요?

<details>
<summary>해설 보기</summary>

1. 배포판 버전이 같아도 실행하는 커널과 설치된 모듈이 다를 수 있습니다.
2. 위치가 알려지지 않았으므로 미확인으로 남깁니다.
3. 파일의 시각, 설치할 때 생성된 로그와 설정, 초기 프로그램 등 패키지 버전 외의 입력을 확인합니다.

</details>
