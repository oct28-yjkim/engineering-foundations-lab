# NUMA 실습용 OS 빌드와 하드웨어 제어

[NUMA 학습 순서](README.md) · [Ubuntu 환경](environment.md) · [Kubernetes 적용](kubernetes.md)

이 과정에서 **OS 빌드의 결과물은 같은 입력으로 다시 설치할 수 있는 Ubuntu Server 24.04 LTS 환경**입니다. 설치 이미지와 패키지 버전을 정하고, 부팅 옵션과 하드웨어 설정을 따로 기록합니다. 그 뒤 기준 환경과 튜닝 환경에서 CPU·메모리·NIC가 실제로 어떻게 배치됐는지 검증합니다.

## 1. 같은 OS를 다시 설치하기

| 기록할 입력 | 구체적인 방법 | 설치 후 대조할 값 |
| --- | --- | --- |
| 설치 이미지와 가상 하드웨어 | Ubuntu Server 24.04 LTS ISO 파일명과 SHA-256을 기록합니다. VM이면 vCPU·RAM·가상 NUMA·NIC 구성도 기록합니다. | 게스트 배포판 버전, 노드별 CPU와 메모리 |
| 설치 레시피 | 한 번 설치해 기준선을 얻은 뒤 Subiquity Autoinstall로 반복합니다. 설치 소스 ID는 같은 ISO의 `casper/install-sources.yaml`에서 확인하고, 사용자·디스크·패키지 설정을 전용 VM의 레시피로 관리합니다. | 사용자 영역, 파일시스템, 설치 패키지 목록 |
| 커널과 패키지 | 배포판 기본 Ubuntu 커널과 사용할 DPDK 버전을 정합니다. 설치 시점이 달라져도 비교군의 버전이 같도록 ISO와 패키지 저장소의 스냅샷 ID를 기록합니다. | `uname -r`, `dpkg-query`, DPDK 버전 |
| 부팅 설정 | 기준과 튜닝 환경의 커널 인자 차이, BIOS/UEFI 설정과 NIC 펌웨어 버전을 기록합니다. 변경 전 VM 스냅샷을 보존합니다. | `/proc/cmdline`, CPU 토폴로지, NIC 드라이버·펌웨어 |

[Ubuntu 24.04 이미지](https://releases.ubuntu.com/noble/) · [Autoinstall 시작하기](https://canonical-subiquity.readthedocs-hosted.com/en/latest/howto/autoinstall-quickstart.html) · [Autoinstall 설정 참조](https://canonical-subiquity.readthedocs-hosted.com/en/latest/reference/autoinstall-reference.html) · [Ubuntu Snapshot Service](https://snapshot.ubuntu.com/)

전용 VM에 설치한 뒤, 선택한 패키지 스냅샷의 UTC ID를 `UBUNTU_SNAPSHOT`에 지정하고 아래 명령으로 기본 도구와 설치 증거를 남깁니다. 스냅샷 사용 범위는 이 A/B 실험의 재현에 맞춥니다.

```bash
(
    set -euo pipefail
    : "${UBUNTU_SNAPSHOT:?Ubuntu 패키지 스냅샷 ID를 지정하세요}"
    sudo apt install --update --snapshot "$UBUNTU_SNAPSHOT" \
      build-essential numactl util-linux pciutils ethtool
    mkdir -p "$HOME/numa-platform-record"
    dpkg-query -W -f='${binary:Package}\t${Version}\n' | LC_ALL=C sort \
      > "$HOME/numa-platform-record/packages.tsv"
    uname -r > "$HOME/numa-platform-record/kernel-release.txt"
    printf '%s\n' "$UBUNTU_SNAPSHOT" > "$HOME/numa-platform-record/ubuntu-snapshot.txt"
)
```

기준 커널로 먼저 아래 실험을 수행합니다. 드라이버 패치, 커널 설정, 추적 기능을 바꾸는 것이 연구 과제라면 그때 별도 VM에서 Ubuntu 커널 소스 리비전, 패치, 설정과 컴파일러를 기록하고 `fakeroot debian/rules binary`로 `.deb`를 빌드합니다. 기존 Ubuntu 커널과 비교 부팅하고 `uname -r`로 실제 부팅된 커널을 확인합니다. 사용자 영역 DPDK의 설치 버전을 바꾸는 일은 이 커널 빌드와 별개의 변경으로 기록합니다. [Canonical 커널 빌드 가이드](https://ubuntu.com/kernel/docs/how-to/develop-customise/build-kernel/) · [Ubuntu Noble DPDK 패키지](https://packages.ubuntu.com/en/noble/dpdk)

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
