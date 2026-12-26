# 02. BCC·libbpf-tools — 이미 만들어진 eBPF 도구 모음

[← 01 bpftrace 기본](01-bpftrace-basics.md) · [코스 개요](../README.md) · [다음: 03 모니터링 시나리오 →](03-monitoring-scenarios.md)

[BCC 저장소](https://github.com/iovisor/bcc) · [BCC 도구 튜토리얼](https://github.com/iovisor/bcc/blob/master/docs/tutorial.md) · [libbpf-tools](https://github.com/iovisor/bcc/tree/master/libbpf-tools) · [Brendan Gregg의 도구 지도](https://www.brendangregg.com/ebpf.html)

새로 실행된 프로그램은 `execsnoop`으로, 각 프로그램이 열려고 한 파일은 `opensnoop`으로 확인합니다. 두 도구 모두 이미 만들어진 eBPF 프로그램을 사용합니다.

이 강의를 마치면:

- BCC 파이썬 도구와 libbpf-tools(CO-RE)의 차이를 알고, 환경에 맞는 쪽을 고릅니다.
- 프로세스·파일·네트워크·디스크·CPU 영역별 대표 도구를 실행하고 출력 열의 뜻을 읽습니다.
- 도구 출력과 기존 도구(`top`, `iostat`, `ss`)의 차이를 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| BCC | 현장에서 조립하는 공구 | 실행할 때 커널 헤더를 이용해 C 코드를 컴파일하는 eBPF 도구 모음. 주로 Python에서 제어합니다. |
| libbpf-tools | 공장에서 완성된 공구 | 미리 컴파일한 eBPF 프로그램을 쓰는 도구 모음. 커널이 제공하는 형식 정보(BTF)로 환경 차이를 맞춥니다. |
| `-bpfcc` 접미사 | 상표 | Ubuntu가 붙이는 이름. `execsnoop-bpfcc` |
| `/usr/share/bcc/tools/` | 공구함 위치 | Amazon Linux·Fedora 계열의 BCC 도구 경로 |
| snoop 류 | CCTV | 이벤트를 하나씩 출력 (`execsnoop`, `opensnoop`) |
| lat·dist 류 | 통계표 | 지연 분포를 히스토그램으로 요약 (`biolatency`, `runqlat`) |
| top 류 | 순위표 | 주기적으로 상위 항목 출력 (`biotop`, `tcptop`) |

## 2. 구조: 두 가지 구현

**그림 2-1. 논리 구조: BCC와 libbpf-tools의 빌드·로드 경로**

```mermaid
flowchart TB
    subgraph BCC["BCC 파이썬 도구 (execsnoop-bpfcc 등)"]
        PY["Python 스크립트"] --> CC["내장 Clang/LLVM<br/>실행 시 C 컴파일"]
        HD["커널 헤더<br/>/lib/modules/$(uname -r)/build"] --> CC
    end
    subgraph CORE["libbpf-tools (execsnoop 등)"]
        BIN["미리 컴파일된 실행 파일<br/>+ eBPF 객체"] --> RELO["libbpf: BTF로 필드 위치 보정"]
        BTF["/sys/kernel/btf/vmlinux"] --> RELO
    end
    CC --> KERN["커널: verifier → JIT → attach"]
    RELO --> KERN
```

**그림 2-2. 물리 구조: 두 도구 묶음이 설치되는 곳**

```mermaid
flowchart TB
    subgraph HOST["리눅스 호스트"]
        subgraph PKG1["패키지 bpfcc-tools (Ubuntu) · bcc-tools (AL2023)"]
            PYS[("/usr/sbin/*-bpfcc<br/>/usr/share/bcc/tools/*<br/>Python 스크립트")]
            LLVM[("libbcc + LLVM<br/>수십 MB")]
        end
        subgraph PKG2["패키지 libbpf-tools (Ubuntu)"]
            BINS[("/usr/sbin/execsnoop ...<br/>(26.04+: *-libbpf)<br/>실행 파일 + 내장 .bpf.o")]
        end
        HDR[("/lib/modules/커널/build<br/>커널 헤더")]
        BTF[("/sys/kernel/btf/vmlinux")]
        KERN["커널 eBPF 서브시스템"]
    end
    PYS -->|"실행 시 C 컴파일"| LLVM
    LLVM -->|"읽기"| HDR
    LLVM -->|"bpf() 로드"| KERN
    BINS -->|"CO-RE 보정 정보"| BTF
    BINS -->|"bpf() 로드"| KERN
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class KERN proc
    class PYS,LLVM,BINS,HDR,BTF store
```

| 비교 | BCC 파이썬 | libbpf-tools |
| --- | --- | --- |
| 설치 | Ubuntu `bpfcc-tools`, AL2023 `bcc-tools` | Ubuntu·AL2023 `libbpf-tools` |
| 필요 조건 | **커널 헤더**, Python | **BTF** |
| 시작 시간 | 수 초(컴파일) | 즉시 |
| 메모리 | 수십~수백 MB(LLVM) | 수 MB |
| 도구 수 | 가장 많음 | 주요 도구 대부분 |
| 이 코스의 `bcc` 함수 | libbpf-tools에 없는 도구, 또는 `EBPF_TOOLS=bcc` | 설치돼 있으면 먼저 선택, `EBPF_TOOLS=core`로 강제 |

## 3. 동작 흐름: `opensnoop`이 한 줄을 출력하기까지

**그림 2-3. 동작 흐름: `opensnoop`이 한 줄을 출력하기까지**

```mermaid
sequenceDiagram
    autonumber
    participant T as opensnoop
    participant K as 커널
    participant A as 앱 (cat)
    T->>K: eBPF 프로그램 로드, sys_enter_openat · sys_exit_openat에 attach
    A->>K: openat("/etc/does-not-exist")
    K->>K: 진입 프로그램: 경로·PID를 map에 임시 저장
    K-->>A: -ENOENT 반환
    K->>K: 종료 프로그램: 반환값과 합쳐 이벤트 생성
    K->>T: ring/perf buffer로 이벤트 전달
    T-->>T: "2710 cat -1 2 /etc/does-not-exist" 출력
```

01 강의의 [opens.bt](../labs/bt/opens.bt)와 같은 원리입니다. 도구는 옵션(필터·타임스탬프·실패만 보기)과 예외 처리가 이미 갖춰져 있다는 점이 다릅니다.

## 4. 기능 한눈에: 영역별 대표 도구

| 영역 | 도구 | 무엇을 보여 주나 | 자주 쓰는 옵션 |
| --- | --- | --- | --- |
| 프로세스 | `execsnoop` | 새로 실행된 프로그램과 인자, 부모 PID, 반환값 | `-T` 시각, `-x` 실패만, `-n 이름` |
| 프로세스 | `exitsnoop` | 종료된 프로세스, 수명(초), 종료 코드·시그널 | `-x` 실패만 |
| 파일 | `opensnoop` | 파일 열기와 결과(FD 또는 오류) | `-x` 실패만, `-p PID`, `-n 이름` |
| 파일 | `filetop` | 읽기·쓰기가 많은 파일 순위 | `-C` 화면 지우지 않기 |
| 시스템 호출 | `syscount` | 시스템 호출별/프로세스별 횟수 | `-P` 프로세스별, `-L` 지연 포함 |
| 네트워크 | `tcpconnect` | 나가는 TCP 연결 시도 | `-t` 시각, `-p PID` |
| 네트워크 | `tcpaccept` | 들어온 TCP 연결 수락 | |
| 네트워크 | `tcplife` | 끝난 TCP 세션의 주소·포트·송수신 KB·지속 시간(ms) | `-T` 시각 |
| 네트워크 | `tcpretrans` | TCP 재전송(패킷 손실 신호) | |
| 디스크 | `biolatency` | 블록 I/O 지연 히스토그램 | `-D` 장치별, `-m` 밀리초, `간격 횟수` |
| 디스크 | `biosnoop` | I/O 하나하나: 프로세스·장치·크기·지연 | |
| 디스크 | `biotop` | I/O가 많은 프로세스 순위 | |
| CPU | `runqlat` | 실행 대기열(run queue) 대기 시간 분포 | `-m`, `간격 횟수` |
| CPU | `profile` | CPU 스택 샘플링 | `-F 99`, `-f`(flame graph용 출력) |
| CPU | `offcputime` | CPU를 못 쓰고 기다린 시간과 원인 스택 | |
| 메모리 | `oomkill` | OOM killer가 죽인 프로세스 | |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　프로세스별 파일 접근 기록 → 작업을 발생시킨 PID와 대기 구간

1. **Skydive에 요청** “이 실습에서 ‘프로세스별 파일 접근 기록’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 2-1. 프로세스: 무엇이 실행되고 끝나나’입니다.
3. **결과 확인** **작업을 발생시킨 PID와 대기 구간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 서버의 CPU 사용률이 60%로 높은데 top에는 눈에 띄는 프로세스가 없습니다. 어떤 도구로 먼저 확인할까요?

실행기 계획 · 실행 후 직접 확인 10 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source observability/ebpf/labs/env.sh   # 저장소 루트에서
```

`bcc <도구>`는 libbpf-tools 버전(Ubuntu 24.04는 `/usr/sbin/<도구>`, 26.04는 `<도구>-libbpf`)이 있으면 그것을, 없으면 Ubuntu에서 `<도구>-bpfcc`, Amazon Linux에서 `/usr/share/bcc/tools/<도구>`를 실행합니다. libbpf-tools를 먼저 쓰는 이유는 시작이 빠르고, 새 커널(예: Ubuntu 26.04)에서 BCC 파이썬 도구가 `Failed to compile BPF module`로 깨지는 경우를 피하기 때문입니다. BCC 파이썬 버전을 직접 보고 싶으면 `EBPF_TOOLS=bcc bcc execsnoop`처럼 실행합니다.

### LAB 2-1. 프로세스: 무엇이 실행되고 끝나나

```bash
with_load exec 5 bcc execsnoop -T
```

[01 강의](01-bpftrace-basics.md#5-lab)처럼 `with_load`가 [load.sh](../labs/load.sh) 부하를 함께 돌리고 끝나면 도구를 멈춥니다. 두 터미널로 하려면 `with_load exec 5`를 빼고 실행한 뒤 다른 터미널에서 `bash observability/ebpf/labs/load.sh exec 5`를 돌립니다.

출력 예시:

```text
TIME     PCOMM            PID    PPID   RET ARGS
01:58:52 date             2520   2516     0 /bin/date
01:58:52 true             2528   2516     0 /bin/true
01:58:52 env              2530   2516     0 /usr/bin/env
```

`top`은 1~3초마다 화면을 찍기 때문에 0.01초 만에 끝나는 `date`·`true`는 보이지 않습니다. `execsnoop`은 exec 이벤트를 하나도 빠짐없이 받습니다.

같은 방식으로 `with_load files 5 bcc exitsnoop`을 실행하면 `cat /etc/does-not-exist`가 `EXIT_CODE`에 `code 1`로 찍힙니다.

### LAB 2-2. 파일: 실패한 열기만 보기

```bash
with_load files 5 bcc opensnoop -x
```

출력 예시:

```text
PID    COMM              FD ERR PATH
2710   cat               -1   2 /etc/does-not-exist
2707   curl              -1   2 /root/.curlrc
```

`ERR 2`는 `ENOENT`(파일 없음)입니다. `curl`이 설정 파일(`~/.curlrc`)을 찾다가 없어서 넘어가는 것처럼, 정상 동작 중에도 ENOENT는 흔합니다. **실패 자체보다 "평소와 다른 실패"를 찾는 것**이 요령입니다.

### LAB 2-3. 시스템 호출 집계

```bash
with_load all 5 bcc syscount -P -d 5        # 5초 동안 프로세스별 시스템 호출 상위
with_load all 5 bcc syscount -d 5           # 5초 동안 시스템 호출 종류별 상위
```

예상: 프로세스별로는 `dd`, 종류별로는 `read`·`write`가 최상위.

### LAB 2-4. 네트워크: 연결 시도와 세션 수명

```bash
with_load net 5 bcc tcpconnect -t
```

예상: `curl`이 `ebpf.io`(외부)와 `127.0.0.1:9`(열려 있지 않은 포트)로 연결을 시도한 줄. `tcpconnect`는 **시도**를 보여 주므로 연결 거부도 찍힙니다.

```bash
with_load net 5 bcc tcplife
```

출력 예시(주소는 환경마다 다름):

```text
PID     COMM             LADDR           LPORT RADDR           RPORT TX_KB  RX_KB  MS
3954    curl             10.0.0.5        57400 104.21.x.x      443   0.10   5.26   256.55
3970    curl             127.0.0.1       32854 127.0.0.1       9     0.00   0.00   0.03
```

`127.0.0.1:9`는 0.03ms·0KB로 끝났습니다(즉시 거부). 외부 HTTPS는 수백 ms 동안 수 KB를 주고받았습니다. `ss`는 지금 열린 연결만 보여 주지만, `tcplife`는 **이미 끝난 짧은 연결**까지 남깁니다.

### LAB 2-5. 디스크: I/O 지연 분포

```bash
with_load disk 11 bcc biolatency -D 5 2       # 장치별, 5초 간격으로 2번 출력
```

출력 예시(0인 구간은 생략):

```text
disk = vda
     usecs               : count    distribution
        16 -> 31         : 6422     |****************************************|
        32 -> 63         : 863      |*****                                   |
       128 -> 255        : 115      |                                        |
      1024 -> 2047       : 39       |                                        |
```

`iostat`의 `await`는 **평균**이라 대부분 20µs인데 가끔 2ms인 상황을 구분하지 못합니다. 히스토그램은 꼬리(느린 요청)를 그대로 보여 줍니다. 01 강의의 [biolat.bt](../labs/bt/biolat.bt)로도 같은 분포를 만들 수 있습니다.

```bash
with_load disk 5 bt observability/ebpf/labs/bt/biolat.bt
```

### LAB 2-6. CPU: 실행 대기 시간과 프로파일

```bash
bcc runqlat 5 1                     # 부하 없이
with_load cpu 6 bcc runqlat 5 1     # CPU 부하와 함께
```

| 상태 | 예상 분포 |
| --- | --- |
| 부하 없음 | 대부분 `0 -> 1`·`2 -> 3` µs |
| CPU 개수의 2배만큼 바쁜 작업 | `1024 -> 2047`, `2048 -> 4095` µs까지 꼬리가 길어짐 (ms 단위 대기) |

`runqlat`은 "실행할 준비가 됐는데 CPU를 못 받아 기다린 시간"입니다. CPU 사용률 100%보다 **실제로 기다린 시간**이 응답 지연에 직접 연결됩니다.

CPU를 누가 쓰는지는 샘플링으로 봅니다. Ubuntu 24.04의 libbpf-tools(0.29)에는 `profile`이 없으므로(26.04의 0.35에는 `profile-libbpf`가 있음), 어느 배포판에서나 도는 bpftrace의 `profile` probe로 합니다.

```bash
with_load cpu 5 bt -e 'profile:hz:99 { @samples[comm] = count(); }'   # 5초 동안 99Hz로 "지금 CPU에서 도는 프로세스" 세기
```

출력 예시:

```text
@samples[stress-ng-cpu]: 1180
@samples[swapper/0]: 230
```

`stress-ng-cpu`가 표본 대부분을 차지하면 CPU를 쓰는 범인입니다. `swapper/N`은 CPU N이 쉬고 있던 표본입니다. 함수 단위까지 보려면 `@[kstack] = count()`(커널 스택)이나 `@[ustack] = count()`(사용자 스택)로 바꾸고, BCC가 정상인 환경에서는 `bcc profile -F 99 5`도 같은 정보를 줍니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| BCC는 커널 헤더 필요 | 헤더가 없거나 버전이 다르면 `Failed to compile BPF module` | 헤더 설치, 또는 libbpf-tools 사용 |
| BCC 시작 비용 | 실행마다 컴파일: CPU 수 초, 메모리 수백 MB | 작은 VM·운영 서버에서는 libbpf-tools |
| 도구마다 hook이 다름 | `tcpconnect`(BCC·libbpf)는 kprobe 사용 → kprobe가 없는 커널에서 실패. `tcplife`는 tracepoint 사용 | 실패하면 tracepoint 기반 대안(`bt/tcpconnect.bt`, `tcplife`) |
| 옵션 차이 | BCC와 libbpf-tools 버전의 옵션이 조금 다름 | `bcc <도구> -h`로 확인 |
| 배포판 이름 차이 | Ubuntu `-bpfcc`, AL2023 `/usr/share/bcc/tools/`. libbpf-tools는 Ubuntu 24.04 `/usr/sbin/<도구>`, 26.04 `<도구>-libbpf`, Fedora 계열 `bpf-<도구>` | `env.sh`의 `bcc` 함수 사용 |
| 새 커널과 BCC 파이썬 | Ubuntu 26.04 GitHub 러너에서 `execsnoop-bpfcc` 등 BCC 파이썬 도구가 헤더가 있어도 전부 `Failed to compile BPF module`(2026-12 실측) | libbpf-tools 버전 사용(`bcc` 함수 기본값) |
| 오버헤드 | `biosnoop`, `opensnoop`처럼 이벤트마다 출력하는 도구는 I/O·파일 열기가 초당 수만 건이면 부담 | 먼저 `*lat`·`*top`·`syscount`로 요약을 보고, 필요한 범위만 snoop(`-p PID`) |
| 컨테이너 안 프로세스 | PID가 호스트 기준으로 보임 | 컨테이너 PID는 `docker inspect -f '{{.State.Pid}}'`로 호스트 PID 확인 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `chdir(/lib/modules/.../build): No such file or directory` | 커널 헤더 미설치 → [환경 준비 문제 해결](../environment.md#5-문제-해결) |
| `failed to create kprobe ... No such file or directory` | 커널에 kprobe가 없거나 함수 이름이 다름. tracepoint 기반 도구로 대체 |
| `command not found` | Ubuntu는 `-bpfcc`, AL2023은 `/usr/share/bcc/tools/`. `bcc` 함수 사용 |
| 출력이 안 나옴 | 이벤트가 있었나(`load.sh`), `-p`·`-n` 필터가 맞나 |
| `Possibly lost N samples` | 출력이 밀림. 필터를 좁히거나 요약 도구로 전환 |

## 확인 문제

1. 서버의 CPU 사용률이 60%로 높은데 `top`에는 눈에 띄는 프로세스가 없습니다. 어떤 도구로 먼저 확인할까요?
2. `iostat` 평균 지연은 정상인데 가끔 요청이 느리다는 신고가 있습니다. 어떤 도구로 무엇을 보나요?
3. 커널 헤더를 설치할 수 없는 서버에서 `opensnoop`을 쓰려면?

<details><summary>답 보기</summary>

1. `execsnoop`. 아주 짧게 살다 죽는 프로세스가 반복 실행되면 `top`의 표본 간격 사이에 끝나서 보이지 않습니다. `exitsnoop`으로 수명과 종료 코드도 확인합니다.
2. `biolatency`(필요하면 `-D` 장치별). 평균이 아니라 분포에서 ms 단위 꼬리가 있는지 보고, 있으면 `biosnoop`으로 그 I/O의 프로세스를 찾습니다.
3. BTF가 있다면 `libbpf-tools`를 설치해 CO-RE 버전 `opensnoop`을 씁니다(`EBPF_TOOLS=core bcc opensnoop`). 또는 bpftrace의 [opens.bt](../labs/bt/opens.bt).

</details>
