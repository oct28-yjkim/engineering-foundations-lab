# 실습 환경 — Ubuntu Server 24.04 LTS

[코스 목차](README.md) · [첫 강의](lessons/00-interfaces.md)

Ubuntu Server 24.04 LTS VM을 기준으로 통일합니다. 기존 과정에서 Ubuntu 24.04를 쓰는 eBPF·OpenStack 문서가 있고, 기본 실습에서 `dash`·glibc·systemd·apt를 같은 배포판 안에서 비교할 수 있습니다. Canonical의 표준 보안 유지보수 일정은 2029년 5월까지입니다. [Ubuntu 릴리스 주기](https://ubuntu.com/about/release-cycle) · [eBPF 환경](../../observability/ebpf/environment.md) · [OpenStack 환경](../../provisioning/openstack/devstack-setup.md)

| 항목 | 실습 기준 |
| --- | --- |
| 게스트 | Ubuntu Server 24.04 LTS, Windows x64 호스트라면 amd64 ISO |
| 가상화 | Windows의 Hyper-V 또는 사용 중인 하이퍼바이저, UEFI 게스트 |
| 자원 | vCPU 2개 · RAM 4 GiB · 가상 디스크 30 GiB 권장 |
| 네트워크 | 인터넷 패키지 설치용 NAT, 서비스 바인딩은 게스트의 `127.0.0.1` |
| 계정 | 게스트 일반 사용자 1명, 패키지 설치에만 `sudo` 필요 |
| 초기 상태 | 설치·업데이트·도구 설치 후 VM 체크포인트 또는 스냅샷 1개 |

## 1. VM 설치

1. [Ubuntu 24.04 이미지 목록](https://releases.ubuntu.com/noble/)에서 호스트 아키텍처에 맞는 Server 이미지를 받습니다. Windows x64에서는 `live-server-amd64.iso`를 고르고 다운로드한 파일의 SHA-256을 같은 페이지의 `SHA256SUMS` 값과 비교합니다.
2. 가상 디스크와 NAT 네트워크를 연결하고 ISO로 부팅합니다. Hyper-V에서는 2세대 VM을 사용합니다. Secure Boot가 켜져 있으면 Linux 게스트용 **Microsoft UEFI Certificate Authority** 템플릿을 선택합니다. 설치 대상은 새 VM의 가상 디스크입니다. [Hyper-V 세대와 Secure Boot](https://learn.microsoft.com/en-us/windows-server/virtualization/hyper-v/plan/should-i-create-a-generation-1-or-2-virtual-machine-in-hyper-v)
3. 일반 사용자로 로그인합니다. 콘솔만으로 전 실습을 진행할 수 있습니다. [Ubuntu Server 설치 문서](https://ubuntu.com/server/docs/tutorial/basic-installation/)

## 2. 패키지와 작업 폴더

게스트에서 한 번 실행합니다.

```bash
sudo apt-get update
sudo apt-get install -y bash dash build-essential git python3 curl strace \
  iproute2 procps util-linux man-db manpages-dev
```

저장소가 없다면 `git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git`으로 가져옵니다. 이 코스가 포함된 체크아웃의 루트에서 실행합니다. 아래 예시는 홈 디렉터리에 저장소를 복제한 경우입니다.

```bash
cd ~/engineering-foundations-lab
source foundations/posix-linux/labs/env.sh
lab_up && lab_check && lab_down
```

버전과 설치 조건을 실습 기록 앞에 남깁니다. 패키지 업데이트 후에도 관찰 차이를 비교할 수 있도록 커널 버전과 libc 버전을 같이 기록합니다.

```bash
. /etc/os-release
printf '%s\n' "$PRETTY_NAME"
uname -r
getconf GNU_LIBC_VERSION
dpkg-query -W bash dash gcc python3 systemd strace
findmnt -n -o FSTYPE /sys/fs/cgroup
```

정상 설치 뒤 체크포인트를 만들면 다음 주차에도 같은 상태에서 시작할 수 있습니다. 06에서 `findmnt`가 `cgroup2`를 보여야 cgroup v2 절차를 진행할 수 있습니다.

## 3. WSL2에서 먼저 시작하기

Windows 터미널에서 `wsl --list --online`으로 이름을 확인하고 `Ubuntu-24.04`가 표시되면 `wsl --install -d Ubuntu-24.04`를 사용할 수 있습니다. 기존 Ubuntu가 있다면 `wsl --list --verbose`로 WSL 버전을, Ubuntu 안의 `/etc/os-release`로 배포판 버전을 확인합니다. 실습 파일은 Linux 홈 아래에 둡니다. Windows 마운트 경로의 권한 동작은 마운트 옵션에 따라 달라집니다. [WSL 설치](https://learn.microsoft.com/en-us/windows/wsl/install) · [WSL 파일 권한](https://learn.microsoft.com/en-us/windows/wsl/file-permissions)

01~05와 07의 일반 사용자 단계는 WSL2 Ubuntu에서 먼저 진행할 수 있습니다. 06은 사용자 systemd 세션과 cgroup v2가 필요한 VM 실습입니다. WSL2의 커널은 Windows가 제공하고 systemd 지원은 세션·구성에 영향을 받으므로 Ubuntu Server의 부팅이나 서비스 계층 증거는 VM에서 수집합니다. [WSL2 동작 방식](https://learn.microsoft.com/en-us/windows/wsl/compare-versions) · [WSL systemd](https://learn.microsoft.com/en-us/windows/wsl/systemd)
