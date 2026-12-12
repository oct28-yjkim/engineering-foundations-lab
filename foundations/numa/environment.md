# NUMA 실습 환경

[학습 순서](README.md) · [OS 빌드와 하드웨어 제어](platform-build.md) · [POSIX·Linux 환경 준비](../posix-linux/environment.md)

기준 배포판은 기존 과정과 같은 **Ubuntu Server 24.04 LTS**입니다. 저장소 루트의 Bash에서 실행합니다. 다중 노드 실습은 자신이 사용하도록 허가받은 Linux 머신이나 VM에서 진행합니다.

| 환경 | 수행 범위 | 준비 조건 |
| --- | --- | --- |
| Ubuntu VM 또는 WSL2 | 00·01의 기본 실습, 02의 측정 코드 검산 | 일반 사용자, `cc`, `taskset`, Linux 홈 또는 Linux 임시 경로 |
| NUMA 노드가 두 개 이상 보이는 전용 Ubuntu | 페이지 강제 배치, 로컬·원격 비교, 배치 복구 | 실행 계정에서 CPU와 메모리 노드가 허용되고 두 대상 노드 모두 RAM 보유 |
| cgroup v2가 적용된 Ubuntu 로그인 세션 | 서비스 단위의 CPU·메모리 범위 제한, `memory.numa_stat` 확인 | 사용자 systemd 관리자와 부모 그룹의 cpuset·memory 컨트롤러 지원 |
| SR-IOV NIC가 있는 전용 장비 또는 패스스루 VM | NIC·VF·CPU·메모리 정렬과 DPDK 패킷 비교 | 데이터 경로용 PCI 장치, 드라이버와 IOMMU 지원, 트래픽 생성기 |

## 도구 설치와 확인

```bash
sudo apt-get update
sudo apt-get install -y build-essential numactl util-linux
```

```bash
lscpu -e=CPU,CORE,SOCKET,NODE
numactl --hardware
grep -E '^(Cpus_allowed_list|Mems_allowed_list):' /proc/self/status
findmnt -n -o FSTYPE /sys/fs/cgroup
```

`numactl --hardware`의 노드 CPU 목록·size·free를 읽고 `Cpus_allowed_list`와 `Mems_allowed_list`에 포함된 값을 고릅니다. 아래 예시는 **CPU 0이 노드 0에 속하고 노드 1에도 사용 가능한 메모리가 있을 때** 적용합니다. 다른 토폴로지에서는 세 값을 실제 ID로 바꿉니다. 강의에서는 이 모두를 같은 셸에 지정합니다.

```bash
CPU_LOCAL=0
LOCAL_NODE=0
REMOTE_NODE=1
```

WSL2에서 `lscpu`의 `NODE`가 `-`이거나 `/proc/self/numa_maps`가 없다면 기본 실습을 사용합니다. 이 출력은 게스트가 노출한 토폴로지의 증거입니다. VM의 두 가상 NUMA 노드에서 페이지 배치 규칙을 연습하고, 물리적인 접근 비용을 비교하려면 실제 다중 NUMA 하드웨어에서 결과를 수집합니다. [NUMA 정책](https://docs.kernel.org/admin-guide/mm/numa_memory_policy.html) · [WSL2 구조](https://learn.microsoft.com/en-us/windows/wsl/compare-versions)
