# eBPF 환경 준비 — Ubuntu · Amazon Linux 2023 · Windows

[코스 개요](README.md) · [다음: 00 개요와 첫 프로그램 →](lessons/00-overview.md)

eBPF는 **리눅스 커널 기능**입니다. 그래서 LAB은 리눅스 머신 한 대에서 `sudo` 권한으로 실행합니다. 컨테이너 안에서도 가능하지만, 처음에는 VM이나 EC2 인스턴스를 그대로 쓰는 편이 막힐 곳이 적습니다.

## 1. 어디서 실행할까

| 내 환경 | 권장 경로 | 메모 |
| --- | --- | --- |
| Windows PC | **Hyper-V(또는 VirtualBox) Ubuntu 24.04 VM** | 가장 무난합니다. OpenStack 코스의 [Windows PC에서 Hyper-V VM](../../infrastructure/openstack/devstack-setup.md#2-c-windows-pc에서-hyper-v-vm) 절로 VM만 만든 뒤(DevStack 설치는 하지 않음) 이 문서로 돌아옵니다. vCPU 2, RAM 4GB, 디스크 20GB면 충분합니다 |
| Windows PC + AWS 계정 | **EC2 Ubuntu 24.04 또는 Amazon Linux 2023** (t3.small 이상) | 배포판 기본 커널을 그대로 쓰므로 헤더 패키지가 항상 있습니다 |
| Windows PC + WSL2 | 가능하지만 제약이 있음 | WSL2 커널은 Microsoft가 빌드한 커널이라 `linux-headers-$(uname -r)` 패키지가 없습니다. bpftrace와 libbpf-tools(BTF만 필요)는 동작할 수 있지만 BCC 파이썬 도구는 헤더가 없어 실패할 수 있습니다. 먼저 `ls /sys/kernel/btf/vmlinux`로 BTF가 있는지 확인합니다 |
| macOS | Linux VM (UTM, Lima, Multipass 등) | 호스트 macOS 커널에는 eBPF가 없습니다 |
| 리눅스 PC | 그대로 사용 | 커널 5.15 이상이면 됩니다 |

> 왜 Windows에서 바로 안 되나: eBPF 프로그램은 리눅스 커널 안의 hook(시스템 호출, 스케줄러, 블록 I/O 등)에 붙습니다. Windows 커널에는 이 hook이 없으므로 리눅스 커널이 도는 VM·WSL2·원격 서버가 필요합니다. ([ebpf.io](https://ebpf.io/what-is-ebpf/))

## 2. 설치: 배포판별 차이

저장소를 받아 둔 리눅스 머신에서 아래 한 줄이면 됩니다. 배포판을 감지해 알맞은 패키지를 설치합니다.

```bash
git clone https://github.com/oct28-yjkim/engineering-foundations-lab.git
cd engineering-foundations-lab
sudo bash observability/ebpf/labs/setup.sh
```

스크립트가 하는 일을 표로 보면 이렇습니다. 손으로 설치할 때도 이 표를 따릅니다.

| 구성 요소 | Ubuntu 22.04 / 24.04 | Amazon Linux 2023 | 없으면 |
| --- | --- | --- | --- |
| bpftrace | `apt install bpftrace` | `dnf install bpftrace` | 01·03 강의 불가 |
| BCC 도구 | `apt install bpfcc-tools` → `execsnoop-bpfcc`처럼 **이름 끝에 `-bpfcc`** | `dnf install bcc-tools` → **`/usr/share/bcc/tools/execsnoop`** (PATH에 없음) | 02 강의 불가 |
| libbpf-tools (선택) | `apt install libbpf-tools` → `/usr/sbin/execsnoop` | `dnf install libbpf-tools` | 헤더 없는 환경의 대안 |
| bpftool | `apt install linux-tools-common linux-tools-$(uname -r)` | `dnf install bpftool` | 00 강의 일부만 생략 |
| 커널 헤더 | `apt install linux-headers-$(uname -r)` | `dnf install kernel-devel-$(uname -r)` | BCC 파이썬 도구가 컴파일 오류 |
| 부하 도구 | `apt install stress-ng fio curl` | `dnf install stress-ng fio` | `load.sh`가 dd·bash 루프로 대체 |

두 배포판에서 직접 마주치는 차이는 세 가지입니다.

1. **BCC 도구 이름과 위치.** Ubuntu는 `opensnoop-bpfcc`, Amazon Linux는 `/usr/share/bcc/tools/opensnoop`입니다. ([BCC 설치 문서](https://github.com/iovisor/bcc/blob/master/INSTALL.md))
2. **bpftrace 버전.** Ubuntu 24.04는 0.20, Amazon Linux 2023 저장소에 처음 들어온 버전은 0.17입니다([ALAS2023-2024-627](https://alas.aws.amazon.com/AL2023/ALAS-2024-627.html)). bpftrace 0.19부터 tracepoint 인자를 `args.filename`으로 쓰고, 그 전에는 `args->filename`으로 씁니다([bpftrace 튜토리얼](https://github.com/bpftrace/bpftrace/blob/master/docs/tutorial_one_liners.md)). 강의는 새 문법으로 적었고, `bt` 함수가 옛 버전에서 자동으로 바꿔 실행합니다.
3. **커널 헤더 패키지 이름.** Ubuntu는 `linux-headers-<커널 버전>`, Amazon Linux 2023은 `kernel-devel-<커널 버전>`입니다. 커널을 업데이트한 뒤 재부팅하지 않으면 헤더와 실행 중인 커널 버전이 어긋나므로, `dnf update`·`apt upgrade` 뒤에는 재부팅하고 헤더를 다시 설치합니다.

Amazon Linux 2(AL2)는 대상이 아닙니다. AL2는 2026-06-30에 지원이 끝났고 bpftrace 패키지가 없습니다.

## 3. 점검

```bash
bash observability/ebpf/labs/check.sh
```

예상 출력(Ubuntu 24.04 VM 예):

```text
커널: 6.8.0-49-generic (x86_64)
  [OK]   커널 5.15 이상
  [OK]   BTF 있음 (/sys/kernel/btf/vmlinux)
  [OK]   CONFIG_BPF_SYSCALL=y
  [OK]   CONFIG_BPF_JIT=y
  [OK]   CONFIG_DEBUG_INFO_BTF=y
  [OK]   CONFIG_KPROBES=y
  [OK]   CONFIG_UPROBES=y
  [OK]   커널 헤더 있음
  [OK]   bpftrace: /usr/bin/bpftrace
  [OK]   bpftool: /usr/sbin/bpftool
  [OK]   BCC 도구: *-bpfcc (Ubuntu)
  [OK]   root/sudo 사용 가능
  [OK]   tracefs 마운트됨 (tracepoint 목록 접근 가능)
  [정보] kernel.unprivileged_bpf_disabled=2 (1·2면 일반 사용자 BPF 금지, sudo로 실행)
  [OK]   bpftrace로 BPF 프로그램 로드 성공
```

마지막 줄이 `[OK]`이면 LAB을 시작할 수 있습니다.

## 4. 매 터미널에서 한 번

```bash
cd ~/engineering-foundations-lab
source observability/ebpf/labs/env.sh
```

이후 강의의 `bt ...`는 bpftrace, `bcc <도구> ...`는 BCC 도구 실행입니다.

```bash
bt -e 'BEGIN { printf("hello\n"); exit(); }'
bcc execsnoop -T        # Ubuntu: execsnoop-bpfcc -T, Amazon Linux: /usr/share/bcc/tools/execsnoop -T
```

LAB은 터미널 두 개를 씁니다. **터미널 A**에서 eBPF 도구를 켜 두고, **터미널 B**에서 `bash observability/ebpf/labs/load.sh <종류>`로 부하를 만듭니다.

## 5. 문제 해결

| 증상 | 원인 | 조치 |
| --- | --- | --- |
| BCC 도구: `chdir(/lib/modules/<버전>/build): No such file or directory`, `Failed to compile BPF module` | 실행 중인 커널의 헤더가 없음 | Ubuntu `sudo apt install linux-headers-$(uname -r)`, AL2023 `sudo dnf install kernel-devel-$(uname -r)`. 패키지가 없으면(WSL2·직접 빌드 커널) `libbpf-tools`를 설치하면 `bcc` 함수가 자동으로 CO-RE 버전을 씁니다 |
| `ERROR: tracepoint not found: syscalls:...` | tracefs가 마운트되지 않음, 또는 커널에 해당 tracepoint 없음 | `sudo mount -t tracefs tracefs /sys/kernel/tracing` 후 `bt -l 'tracepoint:syscalls:sys_enter_open*'`로 확인 |
| `couldn't set RLIMIT_MEMLOCK` 경고 | 컨테이너 등에서 memlock 한도 변경 불가 | 커널 5.11 이상은 memlock 대신 cgroup 메모리로 계산하므로 대부분 무시해도 됩니다. 로드가 실패하면 `ulimit -l unlimited` |
| `Operation not permitted` | sudo 없이 실행, 또는 Secure Boot lockdown | `sudo`로 실행. `cat /sys/kernel/security/lockdown`이 `[integrity]`·`[confidentiality]`면 일부 기능(kprobe 쓰기 등)이 제한됩니다 |
| `kfunc/kretfunc not available`, kprobe 도구가 `failed to create kprobe` | 커널에 `CONFIG_KPROBES`·BTF 기반 fentry가 없음 | tracepoint만 쓰는 도구·스크립트(opens.bt, tcpconnect.bt, execsnoop, opensnoop, tcplife)로 진행 |
| `apt`가 `linux-tools-<버전>`을 못 찾음 | 클라우드·HWE 커널의 tools 패키지 이름이 다름 | `apt-cache search linux-tools-$(uname -r)`로 맞는 이름 확인. 없어도 bpftool만 빠집니다 |
