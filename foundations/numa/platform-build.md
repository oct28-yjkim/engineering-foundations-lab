# NUMA 실습용 OS 빌드와 하드웨어 제어

[NUMA 학습 순서](README.md) · [Ubuntu 환경](environment.md) · [Kubernetes 적용](kubernetes.md)

Ubuntu Server 24.04 설치 ISO로 **부팅 가능한 가상 디스크 `ubuntu-numa.qcow2`**를 만듭니다. 빈 디스크에 Ubuntu를 설치하고, 설치 매체를 모두 뺀 뒤 디스크 안의 GRUB과 커널로 부팅해 봅니다.

Ubuntu 사용자 공간을 패키지부터 조립하려면 [debootstrap으로 루트 파일시스템 만들기](../acceleration/lessons/00-hardware.md), 커널 설정을 직접 바꾸려면 [Linux 커널 컴파일과 부팅](../acceleration/lessons/01-kernel.md)을 따라가세요.

## 1. 같은 OS를 다시 설치하기

### 1-1. 빌드할 공간 준비

호스트는 Ubuntu 24.04 amd64입니다. 게스트에 CPU 2개와 RAM 4 GiB를 할당합니다. ISO와 가상 디스크를 위해 약 32 GiB 여유 공간을 권장합니다. `/dev/kvm`을 쓸 수 없으면 소프트웨어 방식인 TCG로 실행돼 설치가 오래 걸립니다.

아래 명령을 **같은 Bash 터미널**에서 순서대로 실행합니다. 도구 설치에만 관리자 권한을 씁니다. 스크립트는 현재 디렉터리에 새 파일을 만들며 물리 디스크를 연결하지 않습니다.

```bash
sudo apt-get update
sudo apt-get install -y curl ca-certificates ubuntu-keyring gpgv openssl xorriso qemu-system-x86 qemu-utils
work=$(mktemp -d "$HOME/numa-image.XXXXXXXX")
cd "$work" && pwd
curl -fsSLo ubuntu-image.sh https://raw.githubusercontent.com/oct28-yjkim/engineering-foundations-lab/main/foundations/numa/labs/ubuntu-image.sh
bash -n ubuntu-image.sh
```

이미 저장소를 받았다면 [빌드 스크립트 원본](https://github.com/oct28-yjkim/engineering-foundations-lab/blob/main/foundations/numa/labs/ubuntu-image.sh)을 작업 디렉터리에 복사해도 됩니다. 아래 네 단계는 각각 어디에서 실패했는지 확인할 수 있게 분리했습니다.

### 1-2. 설치 ISO 받기

```bash
bash ubuntu-image.sh fetch
ls -lh ubuntu-*-live-server-amd64.iso
```

`fetch`는 [Ubuntu 24.04 배포 디렉터리](https://releases.ubuntu.com/noble/)에서 체크섬 목록과 서명을 받아 `gpgv`로 검증합니다. 서명된 목록에서 최신 24.04 계열 서버 ISO를 고르고, 내려받은 파일의 SHA-256을 비교합니다. 마지막에 파일명 뒤로 `OK`가 나와야 합니다. 같은 버전을 다시 만들려면 ISO와 두 서명 관련 파일을 함께 보관하세요.

### 1-3. 자동 설치 설정과 빈 디스크 만들기

```bash
bash ubuntu-image.sh prepare
ls -lh vmlinuz initrd seed.iso ubuntu-numa.qcow2
qemu-img info ubuntu-numa.qcow2
```

게스트의 `lab` 계정에 쓸 새 암호를 입력합니다. `prepare`는 ISO의 `/casper/vmlinuz`와 `/casper/initrd`를 꺼내고, 암호 해시가 든 `user-data`와 설치 식별자가 든 `meta-data`를 만듭니다. 해시가 포함된 파일, 설정 ISO, 완성한 디스크는 공개하지 마세요.

설치기가 읽는 [Autoinstall 설정](https://canonical-subiquity.readthedocs-hosted.com/en/latest/reference/autoinstall-reference.html)에서 디스크를 고르는 부분입니다.

```yaml
storage:
  layout:
    name: direct
    match:
      serial: NUMALAB01
```

설치할 가상 디스크에만 이 일련번호를 할당합니다. [NoCloud](https://docs.cloud-init.io/en/latest/reference/datasources/nocloud.html)가 설정 파일을 찾도록 두 파일을 `CIDATA`라는 볼륨에 넣습니다. 다음은 스크립트가 실행한 핵심 명령입니다. 이미 만든 파일에 다시 실행하지 마세요.

```bash
xorriso -as mkisofs -o seed.iso -V CIDATA -J -r user-data meta-data
qemu-img create -f qcow2 ubuntu-numa.qcow2 24G
```

`qemu-img info`의 가상 용량은 24 GiB입니다. 실제 사용량은 쓰기가 일어나면서 늘어납니다. 이 시점에는 디스크 안에 운영체제가 없습니다.

### 1-4. 빈 디스크에 설치하기

```bash
bash ubuntu-image.sh install
```

[Ubuntu 자동 설치 절차](https://canonical-subiquity.readthedocs-hosted.com/en/latest/howto/autoinstall-quickstart.html)에 따라 설치 ISO와 설정 ISO를 읽기 전용 CD로 연결합니다. QEMU는 추출한 커널과 initrd를 `autoinstall` 옵션으로 시작합니다. 설치기는 네트워크 없이 ISO에서 패키지를 복사하고, 부팅 메시지를 직렬 콘솔로 보내도록 GRUB을 설정한 다음 VM을 끕니다.

설치에 사용한 QEMU 명령을 직접 읽어보면 세 가지 입력이 구분됩니다. `vmlinuz`와 `initrd`가 설치기를 시작하고, 첫 CD에서 Ubuntu 패키지를 읽으며, 두 번째 CD에서 설치 설정을 가져옵니다. 쓰기 대상은 `serial=NUMALAB01`이 붙은 디스크 하나입니다.

<details markdown="1">
<summary>스크립트 대신 직접 설치할 때의 명령</summary>

1-3까지 끝내고 **아직 설치를 시작하지 않은 경우에만** 아래 명령으로 `install`을 대신할 수 있습니다. TCG 기준이며 설치가 끝난 디스크에는 다시 실행하지 마세요.

```bash
(
  set -euo pipefail
  sha256sum -c inputs.sha256
  iso=$(awk 'NR==1 {print $2}' inputs.sha256)
  qemu-system-x86_64 -accel tcg -m 4096 -smp 2 -nic none \
    -display none -serial stdio -monitor none -no-reboot \
    -drive file=ubuntu-numa.qcow2,if=none,format=qcow2,id=os \
    -device virtio-blk-pci,drive=os,serial=NUMALAB01 \
    -drive "file=$iso,media=cdrom,readonly=on,format=raw" \
    -drive file=seed.iso,media=cdrom,readonly=on,format=raw \
    -kernel vmlinuz -initrd initrd \
    -append 'autoinstall noprompt console=ttyS0,115200n8 ---' 2>&1 | tee install.log
  qemu-img check ubuntu-numa.qcow2
)
```

</details>

다른 터미널에서는 1-1에서 출력한 디렉터리로 이동해 `tail -f install.log`로 진행 상황을 봅니다. 설치가 끝나면 `qemu-img check`가 디스크 형식을 검사합니다. OS가 부팅되는지는 다음 단계에서 확인합니다.

### 1-5. 설치 매체 없이 부팅하기

```bash
bash ubuntu-image.sh boot
```

이번에는 ISO, 외부 커널, initrd를 연결하지 않습니다. 콘솔에 `numa-lab login:`이 나타나면 `lab`과 앞에서 지정한 암호로 로그인합니다. **게스트에서** 실행하세요.

```bash
. /etc/os-release
printf '%s %s\n' "$ID" "$VERSION_ID"
uname -r
findmnt -n -o SOURCE,FSTYPE /
lsblk -o NAME,SIZE,TYPE,MOUNTPOINTS
lscpu -e=CPU,NODE
```

**실제 부팅 결과**입니다. 2026년 12월 13일에 Ubuntu 24.04.5 설치 ISO와 QEMU 8.2.2의 TCG 모드로 확인했습니다. 이 환경에서는 설치에 약 17분, 디스크로 부팅해 로그인하기까지 약 4분이 걸렸습니다. [검증 기록과 ISO 체크섬](labs/validation.md)

```text
ubuntu 24.04
6.8.0-139-generic
/dev/vda2 ext4
```

- 첫 줄은 `ubuntu 24.04`입니다. 커널 릴리스는 ISO에 따라 달라집니다.
- 루트 파일시스템이 `/dev/vda` 아래 파티션에 있어야 합니다. `overlay`나 `/cow`가 보이면 설치 환경인지 확인합니다.
- CPU 두 개가 같은 노드에 보여도 정상입니다. 이 VM에서는 부팅과 CPU 고정을 확인할 수 있습니다. 물리 노드 간 지연 비교는 [다중 노드 환경](environment.md)에서 진행하세요.

게스트에서 `sudo poweroff`로 종료합니다. `boot`는 `-snapshot`을 써서 부팅 뒤의 변경을 종료할 때 버립니다. 호스트에서 아래 명령으로 기준 디스크를 보관하고, 설정을 계속 바꿀 실험용 복제본을 만들 수 있습니다.

```bash
sha256sum ubuntu-numa.qcow2 > baseline.sha256
qemu-img create -f qcow2 -F qcow2 -b "$PWD/ubuntu-numa.qcow2" trial.qcow2
qemu-system-x86_64 -m 4096 -smp 2 -nic none -nographic -drive file=trial.qcow2,format=qcow2,if=virtio
```

복제본은 원본을 참조합니다. 원본을 옮기거나 수정하면 복제본에서 읽지 못할 수 있습니다. 복제본에서 `sudo poweroff`를 실행한 뒤 호스트에서 `sha256sum -c baseline.sha256`으로 원본이 그대로인지 확인합니다.

### 1-6. 어디서 멈췄는지 확인하기

| 증상 | 확인과 재시도 |
| --- | --- |
| 서명 또는 체크섬 검증 실패 | 호스트 시각과 `ubuntu-keyring`을 확인하고 새 디렉터리에서 `fetch`부터 다시 실행합니다. |
| 수동 설치 화면이 열림 | `xorriso -indev seed.iso -ls /`로 두 파일을 확인하고 `head -n 2 user-data`에서 `#cloud-config`와 `autoinstall:`을 확인합니다. |
| 설치할 디스크를 찾지 못함 | `grep NUMALAB01 user-data ubuntu-image.sh`로 설정과 가상 장치의 일련번호를 대조합니다. |
| 종료 시 `Failed unmounting cdrom.mount` 표시 | 설치 매체 분리 중에도 보일 수 있습니다. `finish: subiquity/Install/install`, `Power down`, 디스크 검사 결과를 확인한 뒤 설치 매체 없이 부팅해 루트 파티션을 확인합니다. |
| 부팅 중 `systemd-networkd-wait-online`에서 대기 | 실습 VM은 네트워크 카드 없이 시작합니다. 서비스의 대기가 끝나고 로그인 프롬프트가 뜨는지 기다립니다. |
| 설치 후 부팅하지 못함 | `tail -n 60 install.log`에서 설치 완료와 종료를 확인합니다. 중단된 디스크를 덮어쓰지 말고 새 디렉터리에 스크립트·ISO·`SHA256SUMS`·`SHA256SUMS.gpg`를 복사해 `prepare`부터 다시 진행합니다. |

### 설치 기준선 남기기

기본 VM은 오프라인입니다. 아래 패키지 설치는 저장소에 접근할 수 있는 별도 실험용 VM이나 전용 서버에서 진행합니다. 같은 ISO를 사용해도 암호 해시와 파일시스템 식별자가 달라질 수 있어 설치 입력과 실행 결과를 함께 비교합니다.

| 기록할 입력 | 구체적인 방법 | 설치 후 대조할 값 |
| --- | --- | --- |
| 설치 이미지와 가상 하드웨어 | Ubuntu Server 24.04 LTS ISO 파일명과 SHA-256을 기록합니다. VM이면 vCPU·RAM·가상 NUMA·NIC 구성도 기록합니다. | 게스트 배포판 버전, 노드별 CPU와 메모리 |
| 설치 레시피 | 한 번 설치해 기준선을 얻은 뒤 Subiquity Autoinstall로 반복합니다. 설치 소스 ID는 같은 ISO의 `casper/install-sources.yaml`에서 확인하고, 사용자·디스크·패키지 설정을 전용 VM의 레시피로 관리합니다. | 사용자 영역, 파일시스템, 설치 패키지 목록 |
| 커널과 패키지 | 배포판 기본 Ubuntu 커널과 사용할 DPDK 버전을 정합니다. 설치 시점이 달라져도 비교군의 버전이 같도록 ISO와 패키지 저장소의 스냅샷 ID를 기록합니다. | `uname -r`, `dpkg-query`, DPDK 버전 |
| 부팅 설정 | 기준과 튜닝 환경의 커널 인자 차이, BIOS/UEFI 설정과 NIC 펌웨어 버전을 기록합니다. 변경 전 VM 스냅샷을 보존합니다. | `/proc/cmdline`, CPU 토폴로지, NIC 드라이버·펌웨어 |

[Ubuntu 24.04 이미지](https://releases.ubuntu.com/noble/) · [Autoinstall 시작하기](https://canonical-subiquity.readthedocs-hosted.com/en/latest/howto/autoinstall-quickstart.html) · [Autoinstall 설정 참조](https://canonical-subiquity.readthedocs-hosted.com/en/latest/reference/autoinstall-reference.html) · [Ubuntu Snapshot Service](https://snapshot.ubuntu.com/)

네트워크가 연결된 실험용 Ubuntu 24.04에서 선택한 패키지 스냅샷의 UTC ID를 `UBUNTU_SNAPSHOT`에 지정하고 아래 명령으로 기본 도구와 설치 증거를 남깁니다. 스냅샷 사용 범위는 이 A/B 실험의 재현에 맞춥니다.

```bash
(
    set -euo pipefail
    UBUNTU_SNAPSHOT=${UBUNTU_SNAPSHOT:-$(date -u -d yesterday +%Y%m%dT000000Z)}
    sudo apt install --update --snapshot "$UBUNTU_SNAPSHOT" \
      build-essential numactl util-linux pciutils ethtool
    mkdir -p "$HOME/numa-platform-record"
    dpkg-query -W -f='${binary:Package}\t${Version}\n' | LC_ALL=C sort \
      > "$HOME/numa-platform-record/packages.tsv"
    uname -r > "$HOME/numa-platform-record/kernel-release.txt"
    printf '%s\n' "$UBUNTU_SNAPSHOT" > "$HOME/numa-platform-record/ubuntu-snapshot.txt"
)
```

### 선택 실습. Ubuntu 커널 소스에서 패키지 만들기

앞에서 만든 디스크는 Canonical이 배포한 커널로 부팅합니다. 드라이버 코드나 설정을 바꿔 비교하려면 Ubuntu의 패키징 규칙으로 커널을 다시 컴파일합니다. 여기서는 Noble의 기본 `linux` 소스와 `generic` 구성을 사용합니다. HWE나 WSL 전용 커널은 대상에서 제외합니다.

**별도의 Ubuntu 24.04 amd64 빌드 VM**을 준비합니다. 네트워크가 연결돼 있어야 하고 RAM 8GB 이상과 빈 디스크 공간 40GB 이상을 권장합니다. 위에서 만든 24 GiB 실습 디스크에는 공간이 부족합니다. [Canonical의 커널 빌드 절차](https://ubuntu.com/kernel/docs/how-to/develop-customise/build-kernel/)를 기준으로 진행합니다.

**1. 소스 저장소를 켭니다.** 새 VM의 기본 `ubuntu.sources` 파일에서 `Types: deb`를 `Types: deb deb-src`로 바꿉니다. 이미 `deb-src`가 있는 항목은 유지합니다. 작업이 끝나면 변경했던 줄만 원래대로 돌리고 `sudo apt-get update`를 실행하세요.

```bash
sudoedit /etc/apt/sources.list.d/ubuntu.sources
sudo apt-get update
apt-cache showsrc linux | grep -m 1 '^Version:'
sudo apt-get build-dep -y linux
sudo apt-get install -y build-essential fakeroot llvm libncurses-dev dwarves dpkg-dev
```

버전이 출력되지 않으면 먼저 `Types`와 `Suites`에 Noble 소스 저장소가 포함됐는지 확인합니다.

**2. 빈 작업 디렉터리에 소스를 풀고 버전을 구분합니다.** 일반 사용자로 진행합니다. `999`는 이번 실습용 ABI 번호입니다. 공식 패키지와 파일 이름이 겹치지 않도록 첫 줄의 ABI만 바꿉니다.

```bash
build=$(mktemp -d "$HOME/noble-kernel.XXXXXXXX")
cd "$build" && apt-get source linux
cd "$build"/linux-*/
head -n 1 debian.master/changelog
chmod a+x debian/scripts/* debian/scripts/misc/*
fakeroot debian/rules clean
sed -Ei '1s/^(linux \([0-9.]+-)[0-9]+(\.)/\1999\2/' debian.master/changelog
head -n 1 debian.master/changelog
```

예를 들어 `6.8.0-52.53`이면 `6.8.0-999.53`으로 바뀝니다. `debian.master/changelog`가 없거나 버전이 바뀌지 않았으면 소스 종류를 확인하고 중단하세요. 커널 옵션을 바꿀 때만 `fakeroot debian/rules editconfigs`로 설정을 편집합니다.

**3. 컴파일과 패키징을 실행합니다.** 같은 터미널의 소스 디렉터리에서 실행합니다. 컴파일이 실패하면 `build.log`에서 첫 오류를 확인합니다.

```bash
(
  set -eo pipefail
  grep -Eq '^linux \([0-9.]+-999\.' debian.master/changelog
  fakeroot debian/rules clean
  fakeroot debian/rules binary 2>&1 | tee "$build/build.log"
  cd "$build"
  for deb in linux-image-unsigned-*-999-generic_*.deb \
             linux-modules-*-999-generic_*.deb linux-headers-*-999-generic_*.deb; do
    test -f "$deb"
    dpkg-deb -f "$deb" Package Version Architecture
    sha256sum "$deb"
  done
)
```

이미지·모듈·헤더 세 종류의 패키지 이름에 같은 `-999-generic`이 있어야 합니다. 이 단계의 완료 기준은 `.deb` 생성과 버전 일치입니다. 설치하지 않은 빌드 VM에서 `uname -r`을 실행하면 여전히 원래 커널이 표시됩니다. 별도 커널로 부팅하면서 모듈 동작까지 비교하려면 [커널과 모듈을 함께 QEMU에서 부팅하는 실습](../acceleration/lessons/01-kernel.md)을 이어서 진행하세요.

## 2. 제어할 층과 확인할 값

| 대상 | 변경 지점 | 실제 결과를 확인하는 곳 |
| --- | --- | --- |
| CPU·RAM·PCIe 토폴로지 | 전용 장비의 BIOS/UEFI에서 SMT, 지원하는 NUMA 분할 및 IOMMU를 선택. VM은 하이퍼바이저에서 가상 하드웨어를 설정 | `lscpu -e=CPU,CORE,SOCKET,NODE`, `numactl --hardware`, NIC의 `numa_node` |
| CPU 고정과 격리 | 한 작업은 `taskset`, 서비스는 `AllowedCPUs=`로 허용 범위 설정. 배타적 CPU가 필요하면 cgroup v2의 cpuset partition과 유효 상태를 확인 | `Cpus_allowed_list`, `cpuset.cpus.effective`, `cpuset.cpus.partition` |
| 타이머·IRQ·전력 | `nohz_full`, IRQ 친화도, CPUFreq 정책 등을 별도 변수로 실험. 하우스키핑 CPU를 남기고, IRQ 조정은 실제 IRQ 번호와 인터럽트 사용 경로부터 확인 | `/proc/cmdline`, `/proc/interrupts`, `/proc/irq/<IRQ>/effective_affinity_list`, CPUFreq 정책 |
| 메모리 위치와 HugeTLB | `numactl`·`AllowedMemoryNodes=`로 정책과 허용 범위를 설정. 노드별 `nr_hugepages`로 큰 페이지를 예약하고, DPDK의 큐·mbuf 풀에 사용할 노드를 지정 | `Mems_allowed_list`, `numa_maps`, 노드별 `nr_hugepages`·`free_hugepages`, 앱 초기화 로그 |
| NIC·VF·DMA | 관리 NIC와 분리된 데이터 경로 PF를 선택. PF에서 SR-IOV VF를 만들고 선택한 PMD에 맞춰 사용자 공간 접근을 준비 | PCI BDF, 드라이버, `sriov_numvfs`·`sriov_totalvfs`·`virtfn*`, `iommu_group`, 인터페이스 통계 |

한 프로세스의 CPU 친화도는 어디에서 실행할 수 있는지를 정합니다. 전용 CPU는 다른 그룹의 사용도 제한해야 성립합니다. `nohz_full`은 조건에 맞는 CPU에서 스케줄러 틱을 줄이며, NIC의 IRQ 배치와 CPU 주파수 정책은 별도로 검증합니다. 펌웨어와 커널이 노출한 기능에 맞춰 해당 항목만 사용합니다. [cgroup v2 cpuset](https://docs.kernel.org/admin-guide/cgroup-v2.html#cpuset) · [Linux NO_HZ](https://docs.kernel.org/timers/no_hz.html) · [IRQ 친화도](https://docs.kernel.org/core-api/irq/irq-affinity.html) · [CPUFreq](https://docs.kernel.org/admin-guide/pm/cpufreq.html)

DPDK에 쓸 VF는 PCI 주소로 추적합니다. 하드웨어와 드라이버가 지원하면 PF의 `sriov_numvfs`로 VF 수를 제어할 수 있습니다. VFIO를 요구하는 PMD에서는 IOMMU와 그룹을 확인한 뒤 실습용 VF를 `vfio-pci`에 바인딩합니다. 분기형 드라이버를 사용하는 PMD는 커널 드라이버를 유지하는 자체 절차를 따릅니다. [Linux SR-IOV](https://docs.kernel.org/PCI/pci-iov-howto.html) · [Linux VFIO](https://docs.kernel.org/driver-api/vfio.html) · [DPDK 드라이버 방식](https://doc.dpdk.org/guides/linux_gsg/linux_drivers.html)

## 3. 바꾸기 전에 실제 장비 상태 수집

저장소 루트에서 [플랫폼 상태 확인 스크립트](labs/platform-check.sh)를 일반 사용자로 실행합니다. 스크립트는 CPU 토폴로지, 친화도, cgroup 파일시스템, HugeTLB 상태를 읽습니다. PCI 주소를 넘기면 해당 장치의 NUMA 노드, 드라이버, IOMMU 그룹과 MSI IRQ 친화도도 읽습니다.

```bash
bash foundations/numa/labs/platform-check.sh
```

장치를 추적할 때는 `lspci -Dnnk` 또는 커널 네트워크 드라이버의 `ethtool -i <인터페이스>`로 실제 BDF를 확인합니다. 아래 PCI 주소는 예시입니다. 해당 NIC가 커널 인터페이스에서 분리된 뒤에도 PCI BDF로 추적할 수 있습니다.

```bash
lspci -Dnnk
bash foundations/numa/labs/platform-check.sh 0000:3b:00.0
```

PCI `numa_node=-1`은 토폴로지 정보가 없다는 뜻입니다. `0`과 구분해 기록합니다. `free_hugepages`만 바뀌면 풀이 소비됐다는 뜻이고, `nr_hugepages`는 예약한 총수를 보여 줍니다. 어느 풀을 실제로 사용했는지는 앱의 메모리 배치와 대조합니다. [Linux PCI sysfs ABI](https://www.kernel.org/doc/Documentation/ABI/testing/sysfs-bus-pci) · [Linux HugeTLB](https://docs.kernel.org/admin-guide/mm/hugetlbpage.html#per-node-hugepages-attributes)

## 4. 작은 제어 실험부터 A/B까지

노드별 2 MiB HugeTLB 풀을 노출하는 전용 Ubuntu 장비에서 예약량을 16페이지만 늘렸다가 복원합니다. `LOCAL_NODE`는 앞서 확인한 실습 노드입니다. 결과로 **요청한 32 MiB와 실제 노드별 예약 변화**를 대조할 수 있습니다.

```bash
(
    set -euo pipefail
    node=${LOCAL_NODE:?실습 NUMA 노드 ID를 지정하세요}
    [[ $node =~ ^[0-9]+$ ]]
    pool="/sys/devices/system/node/node$node/hugepages/hugepages-2048kB"
    before=$(cat "$pool/nr_hugepages")
    free=$(cat "$pool/free_hugepages")
    test "$before" -eq "$free"
    sudo -v
    restore_pool() {
        printf '%s\n' "$before" | sudo tee "$pool/nr_hugepages" >/dev/null
        restored=$(cat "$pool/nr_hugepages")
        printf 'node=%s restored=%s\n' "$node" "$restored"
        test "$restored" -eq "$before"
    }
    trap restore_pool EXIT
    printf '%s\n' "$((before + 16))" | sudo tee "$pool/nr_hugepages" >/dev/null
    actual=$(cat "$pool/nr_hugepages")
    printf 'node=%s requested=%s actual=%s\n' "$node" "$((before + 16))" "$actual"
    test "$actual" -eq "$((before + 16))"
)
```

기준 환경과 변경 환경을 **같은 패키지, 같은 CPU 수, 같은 RAM 크기, 같은 트래픽**으로 비교합니다.

1. [메모리 LAB](lessons/02-measurement.md)에서는 같은 CPU에서 메모리 노드만 바꿉니다. `numa_maps`와 순차 읽기 대역폭으로 제어와 결과를 분리합니다.
2. 데이터 경로 장비가 있다면 NIC·VF·큐·버퍼 풀의 위치를 확인한 뒤, **같은 NIC·같은 버퍼 풀에서 실행 CPU만 로컬과 원격으로 바꿉니다.** 다른 단계에서는 같은 CPU·NIC를 유지하고 버퍼 풀만 바꿉니다.
3. 같은 패킷 크기·제공 부하·워커 수·큐 수로 **무손실 처리량, 드롭, p99 지연**을 기록합니다. 공개 DPDK 실험에서 같은 NIC 가까이 배치한 기본 L3 포워딩은 11.54에서 16.43 Mpps로 증가했습니다. 같은 장비의 IPsec에서 개선 폭이 달랐으므로 결과와 함께 조건을 남깁니다. [DPDK NUMA 비교 실험, 표 4·5](https://arxiv.org/pdf/2401.12815#page=8) · [OpenShift 지연 측정 방법](https://www.redhat.com/en/blog/dpdk-latency-in-openshift-part2)

## 5. OpenShift에 옮기는 방법

Ubuntu에서 익힌 제어를 OpenShift에서 선언적으로 표현합니다. RHCOS 워커의 OS와 노드 설정은 **Machine Config Operator**가 관리하고, 성능 정책은 대상 **MachineConfigPool**을 지정해 적용합니다. **PerformanceProfile**에 관리 작업용 `cpu.reserved`와 데이터 경로용 `cpu.isolated`, NUMA 노드별 `hugepages.pages[]`, `numa.topologyPolicy`를 작성합니다. 실시간 커널은 `realTimeKernel.enabled`로 선택하는 별도 실험 변수입니다. NIC의 VF 수와 종류는 SR-IOV Network Operator 정책으로 관리하며, DPDK 파드는 준비된 VF와 큰 페이지·CPU를 요청합니다.

MachineConfigPool의 적용 상태를 본 뒤 노드의 CPU·HugeTLB·VF와 kubelet이 파드에 배정한 장치·CPU를 순서대로 검증합니다. 한 워커의 자원 합계를 확인한 뒤, 해당 자원이 같은 NUMA 노드에 모여 있는지도 확인합니다. [OpenShift Machine Config Operator](https://docs.redhat.com/en/documentation/openshift_container_platform/4.20/html/machine_configuration/machine-config-index) · [OpenShift PerformanceProfile](https://docs.redhat.com/en/documentation/openshift_container_platform/4.20/html/scalability_and_performance/cnf-tuning-low-latency-nodes-with-perf-profile) · [SR-IOV·DPDK 구성](https://docs.redhat.com/en/documentation/openshift_container_platform/4.20/observability/hardware_networks/using-dpdk-and-rdma) · [Kubernetes 배치 사례](kubernetes.md)
