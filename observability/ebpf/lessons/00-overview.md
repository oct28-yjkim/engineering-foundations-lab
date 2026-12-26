# 00. eBPF 한눈에 보기와 첫 프로그램

[← 환경 준비](../environment.md) · [코스 개요](../README.md) · [다음: 01 bpftrace 기본 →](01-bpftrace-basics.md)

서버에서 갑자기 파일을 여는 일이 늘었습니다. 어느 프로그램이 그런 건지 알고 싶은데, 앱 로그에는 파일을 열 때마다 기록을 남겨 두지 않았습니다. 지금 실행 중인 프로그램을 고치지 않고도 알아낼 방법이 있을까요?

리눅스에서 프로그램이 파일을 열려고 할 때 운영체제의 핵심인 커널에 요청하는 방법 중 하나가 `openat`입니다. 이번에는 커널이 이 요청을 받는 자리에 작은 관찰 프로그램을 붙이겠습니다. 커널이 코드를 검사한 뒤 특정 사건이 일어날 때마다 실행해 주는 기능이 **eBPF**입니다.

10초 동안 요청을 프로그램 이름별로 세어 봅시다. 예를 들어 `@opens[bash]: 31`이라면 bash라는 이름으로 31번 호출했다는 뜻입니다. 같은 파일을 여러 번 열려고 해도 숫자가 늘고, 열기에 실패해도 호출은 기록됩니다. 숫자를 읽을 때 관찰한 지점이 왜 중요한지 보여 주는 예입니다.

[공식 설명: ebpf.io](https://ebpf.io/what-is-ebpf/) · [커널 BPF 문서](https://docs.kernel.org/bpf/)

이 강의를 마치면:

- eBPF 프로그램이 작성 → 검증 → JIT 컴파일 → hook 연결 → 결과 전달되는 경로를 그림으로 설명합니다.
- 첫 bpftrace 프로그램을 실행하고, 실행 중인 eBPF 프로그램과 map을 `bpftool`로 직접 확인합니다.
- tracepoint와 kprobe의 차이, "왜 eBPF가 안전한가"를 verifier로 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| eBPF 프로그램 | 콘센트에 꽂는 작은 계측기 | 커널이 안전성 검사를 거친 뒤 지정된 사건이 일어날 때 실행하는 작은 프로그램 |
| Hook | 콘센트 | 프로그램을 붙일 수 있는 커널 지점. 시스템 호출 진입·종료, 함수 호출, 타이머, 네트워크 패킷 도착 등 |
| Tracepoint | 공장에서 미리 뚫어 둔 콘센트 | 커널 개발자가 일부러 만든 고정 관측 지점. 커널 버전이 바뀌어도 이름·인자가 잘 안 바뀜 |
| kprobe / kretprobe | 아무 전선에나 붙이는 집게 | 거의 모든 커널 함수의 시작·끝에 동적으로 붙는 지점. 강력하지만 커널 버전마다 함수가 바뀔 수 있음 |
| uprobe | 앱 전선에 붙이는 집게 | 사용자 프로그램(bash, libc, 내 앱)의 함수에 붙는 지점 |
| Verifier | 출입 검사대 | 로드 전에 프로그램이 무한 루프·잘못된 메모리 접근이 없는지 증명하는 커널 검사기. 통과 못 하면 로드 거절 |
| JIT | 통역사 | 바이트코드를 CPU 기계어로 바꿔 빠르게 실행 |
| Map | 공용 칠판 | 커널 프로그램과 사용자 공간 도구가 함께 읽고 쓰는 키-값 저장소. 카운트·히스토그램이 여기 쌓임 |
| Ring buffer | 컨베이어 벨트 | 이벤트 하나하나를 사용자 공간으로 흘려보내는 통로 |
| BTF | 커널 설계도 | 커널 자료구조의 형식 정보(`/sys/kernel/btf/vmlinux`). 있으면 헤더 없이 구조체 필드를 읽을 수 있음 |
| CO-RE | 한 번 빌드, 어디서나 실행 | BTF를 이용해 다른 커널 버전에서도 다시 컴파일하지 않고 실행하는 방식(libbpf-tools가 사용) |

핵심은 **커널을 고치지 않고, 커널 모듈도 올리지 않고, 재부팅도 없이** 커널 내부를 관측한다는 점입니다. 그리고 verifier가 있기 때문에 잘못 짠 프로그램이 커널을 멈추게 하지 못합니다.

## 2. 구조: 무엇이 어디에 있나

**그림 0-1. 물리 구조: 사용자 공간 도구와 커널 안 eBPF**

```mermaid
flowchart TB
    subgraph US["사용자 공간"]
        T1["bpftrace<br/>(한 줄 스크립트 → 바로 실행)"]
        T2["BCC 도구<br/>(Python + C, 실행 시 컴파일)"]
        T3["libbpf-tools · ebpf_exporter<br/>(미리 컴파일한 CO-RE 객체)"]
        BT["bpftool<br/>(로드된 프로그램·map 조회)"]
    end
    SYS["bpf() 시스템 호출"]
    subgraph K["리눅스 커널"]
        V["Verifier<br/>안전성 검사"]
        J["JIT 컴파일러"]
        P["eBPF 프로그램"]
        M[("Maps<br/>카운트·히스토그램")]
        R[("Ring buffer<br/>이벤트 흐름")]
        H1["tracepoint<br/>syscalls · sched · block · sock"]
        H2["kprobe / fentry<br/>커널 함수"]
        H3["uprobe<br/>사용자 함수"]
        H4["perf 이벤트<br/>CPU 샘플링 타이머"]
    end
    T1 & T2 & T3 --> SYS --> V --> J --> P
    H1 & H2 & H3 & H4 -- "이벤트 발생 시 실행" --> P
    P --> M & R
    M & R -- "읽기" --> T1 & T2 & T3
    BT -.-> SYS
```

**그림 0-2. 논리 구조: 훅 종류 → 프로그램 → 결과 형태**

```mermaid
flowchart LR
    TP["tracepoint<br/>커널이 약속한 지점, 안정적"] -->|"실행"| PROG["eBPF 프로그램"]
    KP["kprobe · fentry<br/>커널 함수, 버전마다 다를 수 있음"] -->|"실행"| PROG
    UP["uprobe<br/>사용자 프로그램 함수"] -->|"실행"| PROG
    PE["perf 이벤트<br/>99Hz 샘플링"] -->|"실행"| PROG
    PROG -->|"커널 안 집계"| AGG["map: 카운트 · 히스토그램"]
    PROG -->|"한 건씩"| EVT["ring buffer: 이벤트 흐름"]
    AGG -->|"주기적으로 읽음"| OUT["요약 표 · 지표"]
    EVT -->|"즉시 읽음"| LOG["한 줄 로그"]
```

| 도구 | 언제 쓰나 | 이 코스에서 |
| --- | --- | --- |
| **bpftrace** | "지금 이게 궁금하다"를 한 줄로 바로 확인. awk 같은 짧은 언어 | 01·03 강의 |
| **BCC 도구** | 검증된 기성 도구 모음(execsnoop, biolatency 등 100여 개). 실행할 때마다 C 코드를 컴파일하므로 커널 헤더 필요 | 02·03 강의 |
| **libbpf-tools** | BCC 도구의 CO-RE 재작성판. 시작이 빠르고 헤더 불필요(BTF 필요) | 02 강의 대안 |
| **bpftool** | 커널에 지금 올라간 프로그램·map·hook을 조회하고 내용 확인 | 이 강의 LAB |
| **ebpf_exporter** | 커널 지표를 Prometheus 형식으로 상시 내보냄 | 04 강의 |

## 3. 동작 흐름: 한 줄 명령이 결과를 내기까지

`bt -e 'tracepoint:syscalls:sys_enter_openat { @[comm] = count(); }'`를 실행하면:

**그림 0-3a. 동작 흐름: eBPF 프로그램 검사와 연결**

```mermaid
sequenceDiagram
    autonumber
    participant U as bpftrace (사용자 공간)
    participant K as bpf() 시스템 호출
    participant V as Verifier
    participant J as JIT
    U->>U: 스크립트를 eBPF 바이트코드로 변환 (LLVM)
    U->>K: map 생성 요청 (BPF_MAP_CREATE)
    U->>K: 프로그램 로드 요청 (BPF_PROG_LOAD)
    K->>V: 모든 경로 검사: 루프 상한, 메모리 범위, 허용된 helper만 호출
    V-->>K: 통과 (실패하면 로드 거절 + 오류 로그)
    K->>J: 기계어로 변환
    U->>K: tracepoint에 연결 (attach)
```

프로그램이 연결됐습니다. 이제 이벤트가 발생할 때마다 카운터가 바뀝니다.

**그림 0-3b. 동작 흐름: 이벤트 집계와 결과 출력**

```mermaid
sequenceDiagram
    autonumber
    participant U as bpftrace (사용자 공간)
    participant H as tracepoint sys_enter_openat
    participant M as Map @
    loop 아무 프로세스가 openat()을 부를 때마다
        H->>M: 프로그램 실행: @[comm] += 1
    end
    U->>M: Ctrl-C 시 map 전체 읽기
    U-->>U: 결과 출력 후 detach · 프로그램 해제
```

중요한 점 세 가지:

- **집계는 커널 안에서** 합니다(6단계). 이벤트가 초당 수십만 개여도 사용자 공간으로는 최종 카운트만 넘어오므로 가볍습니다.
- **verifier가 거절하면 아무것도 붙지 않습니다**(4~5단계). 커널을 멈추게 할 수 있는 프로그램은 애초에 로드되지 않습니다.
- **도구를 끄면 프로그램도 사라집니다**(마지막 단계). 흔적이 남지 않습니다(고정(pin)한 경우 제외).

## 4. 기능 한눈에

| hook 종류 | bpftrace 표기 | 예 | 안정성 |
| --- | --- | --- | --- |
| tracepoint | `tracepoint:<분류>:<이름>` | `tracepoint:syscalls:sys_enter_openat`, `tracepoint:block:block_rq_issue` | 높음 (커널 ABI로 관리) |
| kprobe / kretprobe | `kprobe:<함수>`, `kretprobe:<함수>` | `kprobe:vfs_read`, `kretprobe:tcp_v4_connect` | 낮음 (내부 함수 이름·인자 변경 가능) |
| fentry / fexit | `fentry:<함수>` (옛 이름 `kfunc:`) | `fentry:vfs_read` | kprobe보다 빠름, BTF 필요 |
| uprobe / uretprobe | `uprobe:<바이너리>:<함수>` | `uretprobe:/bin/bash:readline` | 앱 버전에 따라 다름 |
| USDT | `usdt:<바이너리>:<프로브>` | Java·Python·PostgreSQL의 정적 프로브 | 앱이 제공할 때만 |
| perf 샘플링 | `profile:hz:<빈도>`, `interval:s:<초>` | CPU 프로파일, 주기적 출력 | 높음 |
| 네트워크 | (bpftrace 대상 아님) | XDP, tc — 패킷 필터·로드 밸런서 | 이 코스 범위 밖 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　관측 지점과 실습 프로세스 → 이벤트가 발생한 프로세스와 횟수

1. **Skydive에 요청** “이 실습에서 ‘관측 지점과 실습 프로세스’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 0-1. 실행 조건 확인’입니다.
3. **결과 확인** **이벤트가 발생한 프로세스와 횟수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 커널을 5.15에서 6.8로 올렸더니 kprobe 스크립트 하나가 No probes found를 냅니다. tracepoint 스크립트는 정상입니다. 왜 그럴까요?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 4 / 기본 제외 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[환경 준비](../environment.md)를 마친 리눅스 머신에서 저장소 루트로 이동해 진행합니다.

```bash
source observability/ebpf/labs/env.sh   # 저장소 루트에서
```

### LAB 0-1. 실행 조건 확인

```bash
uname -r                              # 커널 버전: 5.15 이상
ls -l /sys/kernel/btf/vmlinux         # BTF: 있으면 헤더 없이도 구조체 필드 접근 가능
bash observability/ebpf/labs/check.sh # 전체 점검
```

예상 출력(`check.sh` 마지막 줄):

<!-- lab: expect -->
```text
...
[OK]   bpftrace로 BPF 프로그램 로드 성공
```

### LAB 0-2. 첫 프로그램

```bash
bt -e 'BEGIN { printf("hello eBPF\n"); exit(); }'
```

예상 출력:

<!-- lab: expect -->
```text
hello eBPF
```

첫 줄로 bpftrace 0.20 이하는 `Attaching 1 probe...`, 그보다 새 버전(Ubuntu 26.04 등)은 `Attached 1 probe`를 먼저 출력합니다. 둘 다 "probe 1개를 커널에 붙였다"는 뜻입니다.

이번에는 실제 커널 이벤트를 셉니다. 10초 동안 어떤 프로세스가 파일을 많이 여는지 봅니다.

```bash
bt -e 'tracepoint:syscalls:sys_enter_openat { @opens[comm] = count(); } interval:s:10 { exit(); }'
```

출력 예시(내용은 환경마다 다름):

```text
Attaching 2 probes...
@opens[systemd-journal]: 4
@opens[sshd]: 12
@opens[bash]: 31
```

`@opens`가 map입니다. 커널 안에서 프로세스 이름(`comm`)별로 카운트를 쌓았다가, 종료할 때 bpftrace가 한 번에 읽어 출력했습니다.

### LAB 0-3. 커널에 올라간 프로그램 직접 보기 (bpftool)

**터미널 A**에서 프로그램을 켜 둡니다.

<!-- lab: skip reason="다른 터미널" -->
```bash
source observability/ebpf/labs/env.sh
bt -e 'tracepoint:syscalls:sys_enter_openat { @opens[comm] = count(); }'
```

**터미널 B**에서 확인합니다.

<!-- lab: skip reason="다른 터미널" -->
```bash
sudo bpftool prog show | grep -A3 tracepoint      # 로드된 프로그램: type tracepoint, 이름, xlated/jited 크기
sudo bpftool map show                              # map: type hash 등, key/value 크기, max_entries
sudo bpftool perf show                             # 어떤 프로세스(bpftrace)가 어떤 tracepoint에 붙였나
```

`prog show`에 나온 `id`로 verifier를 통과한 바이트코드와 JIT 결과를 볼 수 있습니다.

<!-- lab: skip reason="다른 터미널" -->
```bash
ID=$(sudo bpftool prog show | awk -F: '/tracepoint/ {print $1; exit}')
sudo bpftool prog dump xlated id "$ID" | head -20  # verifier가 받아들인 바이트코드
MAP=$(sudo bpftool map show | awk -F: '/hash/ {print $1; exit}')
sudo bpftool map dump id "$MAP" | head             # @opens의 원본: key=프로세스 이름 바이트, value=카운트
```

터미널 A에서 Ctrl-C로 끈 뒤 터미널 B에서 `sudo bpftool prog show | grep -c tracepoint`를 다시 실행하면 **0**이 됩니다. 도구가 끝나면 프로그램도 사라집니다.

### LAB 0-4. tracepoint와 kprobe 비교

같은 "파일 읽기"를 두 가지 hook으로 관측합니다.

```bash
# tracepoint: 시스템 호출 read() 진입. 이름·인자가 커널 버전과 무관하게 유지됨
bt -l 'tracepoint:syscalls:sys_enter_read'
bt -lv 'tracepoint:syscalls:sys_enter_read'       # 인자 목록: fd, buf, count

# kprobe: 커널 내부 함수 vfs_read(). 커널 버전에 따라 없을 수도 있음
bt -l 'kprobe:vfs_read*'
```

| 비교 | tracepoint `sys_enter_read` | kprobe `vfs_read` |
| --- | --- | --- |
| 어디 | 시스템 호출 입구 | 파일시스템 공통 계층 함수 |
| 인자 확인 | `bt -lv`로 이름까지 나옴 | 커널 소스를 봐야 함(BTF 있으면 `bt -lv 'kprobe:vfs_read'`도 가능) |
| 다른 커널에서 | 그대로 동작 | 이름이 바뀌면 `No probes found` |
| 결론 | **먼저 tracepoint를 찾고**, 없을 때 kprobe | |

### LAB 0-5. verifier 검사 결과 보기

```bash
bt -v -e 'BEGIN { printf("ok\n"); exit(); }' 2>&1 | grep -i -E "verifier|processed" | head
```

출력 예시(bpftrace 0.20):

```text
The verifier log:
processed 59 insns (limit 1000000) max_states_per_insn 1 total_states 4 peak_states 4 mark_read 0
```

`-v`는 verifier 로그를 보여 줍니다(로그 형식은 bpftrace 버전마다 달라서, 새 버전에서는 이 grep에 아무것도 안 걸릴 수 있습니다. 그때는 `| head` 없이 전체를 보며 `processed`를 찾습니다). `processed 59 insns`는 verifier가 프로그램의 모든 실행 경로를 따라가며 검사한 명령 수이고, `limit 1000000`을 넘으면 로드가 거절됩니다. 로드가 실패할 때(`Error loading program`) 이 로그의 마지막 몇 줄이 거절 이유입니다. 예를 들어 이 저장소의 [tcpconnect.bt](../labs/bt/tcpconnect.bt)를 만들 때 bpftrace 0.20 + 커널 6.18 조합에서 `dereference of modified ctx ptr ... disallowed`로 거절되어, 필드를 지역 변수로 먼저 복사하는 방식으로 고쳤습니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| root(또는 `CAP_BPF`+`CAP_PERFMON`) 필요 | 일반 사용자는 `Operation not permitted`. 대부분 배포판이 `kernel.unprivileged_bpf_disabled=2` | `sudo`로 실행. 상시 수집기는 필요한 capability만 부여 |
| 커널 버전·설정 의존 | 오래된 커널(4.x)은 기능이 적고, `CONFIG_DEBUG_INFO_BTF`가 꺼져 있으면 CO-RE 도구 불가 | 5.15 이상 배포판 기본 커널 사용. `check.sh`로 먼저 확인 |
| kprobe는 안정 API가 아님 | 커널 업데이트 후 함수 이름이 바뀌거나 인라인되어 `No probes found` | tracepoint 우선. kprobe 스크립트는 커널 버전과 함께 기록 |
| 관측에도 비용이 있음 | 초당 수백만 번 발생하는 이벤트(스케줄러, 모든 syscall)에 `printf`를 걸면 CPU 사용과 이벤트 유실(`Lost N events`) | 이벤트마다 출력하지 말고 map으로 집계(`count()`, `hist()`). 운영 서버에서는 짧게 켜고 끄기 |
| verifier 제한 | 큰 루프·복잡한 분기는 거절. 스택 512바이트 제한 | bpftrace에서는 문자열·배열 크기를 줄이고, 복잡한 계산은 사용자 공간에서 |
| Secure Boot lockdown | `integrity`/`confidentiality` 모드에서 일부 helper(커널 메모리 쓰기 등) 차단 | 관측용 읽기 기능은 대부분 동작. 막히면 `/sys/kernel/security/lockdown` 확인 |
| 컨테이너 안 실행 | 권한·`/sys/kernel/btf`·tracefs·`/sys/fs/cgroup` 마운트가 없으면 실패 | `--privileged` 또는 필요한 capability와 마운트 지정(04 강의 Compose 참고) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `Operation not permitted` | `sudo`를 붙였나, `cat /sys/kernel/security/lockdown` |
| `No probes found` / `tracepoint not found` | `bt -l '<패턴>'`으로 이름 확인, tracefs 마운트(`ls /sys/kernel/tracing/events`) |
| `Error loading program` | `bt -v`로 verifier 로그의 마지막 줄 확인. 같은 필드를 여러 번 읽는다면 지역 변수(`$x = args.field`)로 먼저 복사 |
| `bpftool: command not found` | Ubuntu `linux-tools-$(uname -r)`, AL2023 `bpftool` 패키지 |
| 출력이 비어 있음 | 이벤트가 실제로 일어났나. 터미널 B에서 `load.sh`로 부하를 만들었나 |

## 확인 문제

1. bpftrace를 Ctrl-C로 끄면 커널 안의 eBPF 프로그램은 어떻게 되나요? LAB 0-3으로 확인한 방법을 말해 보세요.
2. 커널을 5.15에서 6.8로 올렸더니 kprobe 스크립트 하나가 `No probes found`를 냅니다. tracepoint 스크립트는 정상입니다. 왜 그럴까요?
3. 초당 50만 번 일어나는 이벤트를 관측할 때 `printf`보다 `count()`가 가벼운 이유를 동작 흐름 그림으로 설명해 보세요.

<details><summary>답 보기</summary>

1. bpftrace가 detach하고 파일 디스크립터를 닫으므로 프로그램과 map이 해제됩니다. `sudo bpftool prog show`에서 tracepoint 프로그램이 사라진 것으로 확인합니다.
2. kprobe는 커널 내부 함수에 붙기 때문에 함수 이름이 바뀌거나 인라인되면 붙을 곳이 없어집니다. tracepoint는 커널이 유지하는 고정 지점이라 버전이 바뀌어도 남아 있습니다.
3. `count()`는 커널 안의 map에서 숫자 하나만 올리고, 사용자 공간으로는 종료 시 한 번만 읽어 갑니다. `printf`는 이벤트마다 ring buffer로 데이터를 보내고 사용자 공간이 매번 처리해야 하므로 CPU를 더 쓰고 버퍼가 차면 이벤트가 유실됩니다.

</details>
