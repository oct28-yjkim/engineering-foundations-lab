# 01. bpftrace 기본 사용법 — 한 줄로 세고, 재고, 분포 보기

[← 00 개요](00-overview.md) · [코스 개요](../README.md) · [다음: 02 BCC·libbpf-tools →](02-bcc-tools.md)

[bpftrace 원라이너 튜토리얼](https://github.com/bpftrace/bpftrace/blob/master/docs/tutorial_one_liners.md) · [언어 문서](https://github.com/bpftrace/bpftrace/blob/master/docs/language.md) · [표준 라이브러리](https://github.com/bpftrace/bpftrace/blob/master/docs/stdlib.md)

어느 프로그램이 파일을 가장 자주 열까요? bpftrace에 파일 열기 요청을 관찰할 지점과 집계 조건을 지정하면 프로그램별 호출 횟수를 셀 수 있습니다.

이 강의를 마치면:

- probe 이름을 찾고(`-l`), 인자를 확인하고(`-lv`), 원하는 이벤트만 걸러 냅니다.
- map과 집계 함수(`count`, `sum`, `avg`, `hist`, `lhist`)로 결과를 요약합니다.
- 시작·끝 이벤트의 시간 차이로 지연 시간 분포를 직접 만듭니다.
- 원라이너를 스크립트 파일(`.bt`)로 옮겨 재사용합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Probe | 센서를 붙일 위치 | 관찰할 지점. 예를 들어 `tracepoint:syscalls:sys_enter_openat`는 파일 열기 요청이 들어온 시점입니다. |
| Filter (predicate) | 조건부 스위치 | 어떤 경우에만 기록할지 정하는 조건. `/comm == "curl"/`은 프로그램 이름이 curl인 경우만 고릅니다. |
| Action | 센서가 할 일 | 조건에 맞을 때 실행할 코드. `{ }` 안에 횟수를 세거나 결과를 출력하는 명령을 씁니다. |
| 내장 변수 | 자동으로 채워지는 칸 | `pid`, `tid`, `comm`(프로세스 이름), `uid`, `nsecs`(나노초 시각), `elapsed`, `cpu`, `kstack`, `ustack`, `retval`, `args` |
| Map `@` | 칠판 | `@name[key] = ...`. 커널 안에 저장되고 종료 시 자동 출력 |
| 지역 변수 `$` | 메모지 | `$x = ...`. 한 번의 이벤트 처리 동안만 유효 |
| 집계 함수 | 칠판 정리법 | `count()` 횟수, `sum(x)`, `avg(x)`, `min(x)`, `max(x)`, `hist(x)` 2의 거듭제곱 구간, `lhist(x, 최소, 최대, 간격)` 일정 간격 |
| `BEGIN` / `END` | 시작 종 / 종료 종 | 프로그램 시작·종료 때 한 번 실행. 머리글 출력, 정리 |
| `interval:s:N` | 알람 시계 | N초마다 실행. 주기적 출력에 사용 |

문법 뼈대는 한 줄입니다.

```text
probe /filter/ { action }
```

## 2. 구조: bpftrace 안에서 일어나는 일

**그림 1-1. 논리 구조: bpftrace 스크립트가 커널 map이 되는 단계**

```mermaid
flowchart LR
    S["스크립트<br/>probe /filter/ { action }"] --> P["파서·의미 분석<br/>probe 존재·인자 타입 확인 (BTF·tracefs)"]
    P --> C["LLVM 코드 생성<br/>eBPF 바이트코드"]
    C --> L["bpf() 로드<br/>verifier · JIT"]
    L --> A["attach<br/>tracepoint · kprobe · uprobe · perf"]
    A --> K[("커널 map<br/>@이름")]
    A --> RB[("ring buffer<br/>printf 출력")]
    K -- "종료·print() 시 읽기" --> O["터미널 출력"]
    RB -- "실시간" --> O
```

**그림 1-2. 물리 구조: bpftrace 프로세스와 커널 자원**

```mermaid
flowchart TB
    TERM["터미널 (sudo)"]
    subgraph HOST["리눅스 호스트"]
        subgraph US["사용자 공간"]
            BT["bpftrace 프로세스<br/>내장 LLVM"]
        end
        BTF[("/sys/kernel/btf/vmlinux<br/>타입 정보")]
        TRF[("/sys/kernel/tracing<br/>tracepoint 목록·형식")]
        subgraph KERN["커널"]
            PROG["eBPF 프로그램 (JIT 기계어)"]
            MAP[("@map")]
            RB[("ring buffer")]
        end
    end
    TERM -->|"bpftrace -e"| BT
    BT -->|"읽기"| BTF
    BT -->|"읽기"| TRF
    BT -->|"bpf() 로드·attach"| PROG
    PROG -->|"갱신"| MAP
    PROG -->|"printf"| RB
    BT -->|"종료 시 읽기"| MAP
    BT -->|"poll"| RB
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class BT,PROG proc
    class BTF,TRF,MAP,RB store
    class TERM ext
```

| 출력 방식 | 언제 | 비용 |
| --- | --- | --- |
| `printf()` | 이벤트 하나하나를 봐야 할 때 (누가 무엇을 열었나) | 이벤트마다 사용자 공간으로 전달 → 빈번한 이벤트에는 무거움 |
| map + `count()`/`hist()` | 많이 일어나는 이벤트를 요약할 때 | 커널 안에서 집계 → 가벼움 |
| `interval` + `print()` + `clear()` | 시간에 따른 변화를 볼 때 | 주기마다 map 한 번 읽기 |

## 3. 동작 흐름: 지연 시간을 재는 패턴

"`clock_nanosleep()`이 얼마나 걸렸나"를 재는 것은 **시작 시각 저장 → 끝에서 차이 계산 → 히스토그램**의 3단계입니다. 디스크·네트워크·락 지연도 모두 같은 패턴입니다.

**그림 1-3. 동작 흐름: 지연 시간을 재는 패턴**

```mermaid
sequenceDiagram
    autonumber
    participant P as 프로세스 (sleep)
    participant E as sys_enter_clock_nanosleep
    participant X as sys_exit_clock_nanosleep
    participant M as Map
    P->>E: 시스템 호출 진입
    E->>M: @start[tid] = nsecs  (스레드 ID별로 시작 시각 저장)
    Note over P: 커널에서 대기
    P->>X: 시스템 호출 종료
    X->>M: @start[tid] 있나? (필터)
    X->>M: @ms = hist((nsecs - @start[tid]) / 1000000)
    X->>M: delete(@start[tid])  (다음 측정을 위해 지움)
```

키를 `tid`로 잡는 이유: 같은 순간에 여러 스레드가 같은 시스템 호출에 들어갈 수 있으므로, 스레드마다 따로 시작 시각을 기억해야 합니다.

## 4. 기능 한눈에

| 하고 싶은 일 | 원라이너 핵심 |
| --- | --- |
| probe 찾기 | `bt -l 'tracepoint:syscalls:sys_enter_open*'` |
| probe 인자 보기 | `bt -lv tracepoint:syscalls:sys_enter_openat` |
| 이벤트마다 출력 | `{ printf("%s %s\n", comm, str(args.filename)); }` |
| 프로세스별 횟수 | `{ @[comm] = count(); }` |
| 값의 분포 | `{ @bytes = hist(args.ret); }` |
| 특정 프로세스만 | `/comm == "curl"/`, `/pid == 1234/` |
| 시간 차이 | `@s[tid] = nsecs;` … `(nsecs - @s[tid])` |
| 주기 출력 | `interval:s:1 { print(@); clear(@); }` |
| CPU 샘플링 | `profile:hz:99 { @[kstack] = count(); }` |
| 실행 시간 제한 | `interval:s:10 { exit(); }` 또는 `timeout 10 ...` |
| 특정 명령만 추적 | `bt -c 'ls /tmp' -e '... /pid == cpid/ { ... }'` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　관측 조건과 집계 키 → 조건에 해당하는 이벤트 수

1. **Skydive에 요청** “이 실습에서 ‘관측 조건과 집계 키’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요. 첫 실습은 ‘LAB 1-1. probe 찾기와 인자 확인’입니다.
3. **결과 확인** **조건에 해당하는 이벤트 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 1-6에서 delete(@start&#91;tid&#93;)를 빼면 어떤 문제가 생길까요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 11 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source observability/ebpf/labs/env.sh   # 저장소 루트에서
```

부하가 필요한 원라이너는 앞에 `with_load <종류> <초>`를 붙였습니다. [load.sh](../labs/load.sh) 부하를 같은 터미널에서 함께 돌리고, 부하가 끝나면 도구를 Ctrl-C로 끈 것처럼 멈춰 결과를 출력합니다. 두 터미널로 직접 해 보려면 `with_load ...` 부분을 빼고 실행한 뒤 다른 터미널에서 `bash observability/ebpf/labs/load.sh <종류> <초>`를 돌리고 Ctrl-C로 끕니다.

### LAB 1-1. probe 찾기와 인자 확인

```bash
bt -l 'tracepoint:syscalls:sys_enter_open*'
bt -lv tracepoint:syscalls:sys_enter_openat
bt -l 'tracepoint:sched:*' | head
bt -l 'tracepoint:block:*' | head
bt -l 'tracepoint:sock:*'
```

예상 출력(`-lv`):

<!-- lab: expect -->
```text
tracepoint:syscalls:sys_enter_openat
    int __syscall_nr
    int dfd
    const char * filename
    int flags
    umode_t mode
```

여기 나온 이름이 그대로 `args.filename`, `args.flags`가 됩니다.

### LAB 1-2. 이벤트마다 출력: 누가 어떤 파일을 여나

```bash
with_load files 5 bt -e 'tracepoint:syscalls:sys_enter_openat /comm == "cat"/ { printf("%-6d %-16s %s\n", pid, comm, str(args.filename)); }'
```

`/comm == "cat"/` 필터로 부하의 `cat`만 남겼습니다. 필터를 빼면 시스템 전체의 파일 열기가 쏟아집니다.

출력 예시:

```text
2710   cat              /etc/hostname
2710   cat              /etc/does-not-exist
```

`str()`은 커널 밖(사용자 메모리)의 문자열 포인터를 읽어 문자열로 바꿉니다.

### LAB 1-3. 실행되는 명령 전체 보기

```bash
with_load exec 5 bt -e 'tracepoint:syscalls:sys_enter_execve { printf("%-6d %-10s ", pid, comm); join(args.argv); }'
```

출력 예시: `4823   bash       /bin/date`, `4828   bash       /bin/true`처럼 부모 프로세스 이름(`comm`, exec 직전이라 아직 bash)과 실행 인자 전체.

### LAB 1-4. 집계: 프로세스별 시스템 호출 횟수

```bash
with_load all 5 bt -e 'tracepoint:raw_syscalls:sys_enter { @[comm] = count(); }'
```

끝에 횟수 오름차순으로 출력되어 `dd`, `bash`, `curl`이 아래쪽(많은 쪽)에 옵니다.

출력 예시:

```text
@[curl]: 3201
@[bash]: 7251
@[dd]: 141676
```

### LAB 1-5. 분포: 쓰기 크기와 평균

```bash
with_load disk 5 bt -e 'tracepoint:syscalls:sys_exit_write /comm == "dd"/ { @avg = avg(args.ret); @max = max(args.ret); @n = count(); }'
```

`load.sh`의 `dd bs=4k`이므로 `@avg: 4096`, `@max: 4096`입니다(fio가 설치돼 있으면 fio가 디스크 부하를 내므로 `dd` 줄이 없을 수 있습니다). 필터 `/comm == "dd"/`가 다른 프로세스의 쓰기를 걸러 냈습니다.

```bash
with_load disk 5 bt -e 'tracepoint:syscalls:sys_exit_read /comm == "dd"/ { @bytes = hist(args.ret); }'
```

`hist()`는 `[2K, 4K)`, `[4K, 8K)`처럼 2의 거듭제곱 구간별 횟수를 막대로 그립니다. 읽기 끝(`0` 바이트, 파일 끝)도 `[0]` 구간에 보입니다.

### LAB 1-6. 시간 재기: 지연 히스토그램

3절의 흐름을 그대로 씁니다.

```bash
with_load exec 5 bt -e 'tracepoint:syscalls:sys_enter_clock_nanosleep { @start[tid] = nsecs; }
       tracepoint:syscalls:sys_exit_clock_nanosleep /@start[tid]/ {
         @ms[comm] = hist((nsecs - @start[tid]) / 1000000); delete(@start[tid]); }
       END { clear(@start); }'
```

부하(`exec`) 안에서 `sleep 0.2`를 반복합니다.

출력 예시:

```text
@ms[sleep]:
[128, 256)            26 |@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@@|
```

`sleep 0.2`가 200ms이므로 `[128, 256)` 구간에 모입니다. `END { clear(@start); }`가 없으면 아직 끝나지 않은 측정의 시작 시각이 결과에 섞여 출력됩니다.

### LAB 1-7. 주기 출력: 초당 시스템 호출 수

```bash
with_load all 5 bt -e 'tracepoint:raw_syscalls:sys_enter { @ = count(); } interval:s:1 { print(@); clear(@); }'
```

부하가 도는 동안 숫자가 수천 → 수만으로 뛰었다가 돌아오는 것을 확인합니다.

### LAB 1-8. CPU 샘플링: 지금 CPU를 쓰는 것은 누구인가

```bash
with_load cpu 5 bt -e 'profile:hz:99 { @[comm] = count(); }'
with_load disk 5 bt -e 'profile:hz:99 /comm == "dd"/ { @[kstack(5)] = count(); }'
```

첫 줄은 CPU 부하(`cpu`), 둘째 줄은 디스크 부하(`disk`)와 함께 실행합니다.

`profile:hz:99`는 CPU마다 1초에 99번 "지금 무엇을 실행 중인가"를 찍습니다. 찍힌 횟수가 CPU 사용 비율입니다. 둘째 줄은 `dd`가 CPU를 쓸 때 커널 스택 상위 5개 함수(`ext4_map_blocks`, `iomap_iter` 등)를 보여 줍니다. 99Hz처럼 100이 아닌 값을 쓰는 이유는 다른 주기 작업과 박자가 맞아 결과가 치우치는 것을 피하기 위해서입니다.

### LAB 1-9. 사용자 프로그램 관측(uprobe): bash에 입력된 명령

<!-- lab: skip reason="다른 터미널" -->
```bash
bt -e 'uretprobe:/bin/bash:readline { printf("%-6d %s\n", pid, str(retval)); }'
```

다른 터미널에서 대화형 bash에 아무 명령이나 입력합니다. 커널이 아니라 **bash 프로세스 안의 `readline()` 함수 반환값**을 읽은 것입니다. (배포판에 따라 bash가 readline을 공유 라이브러리로 쓰면 `uretprobe:/usr/lib/x86_64-linux-gnu/libreadline.so.8:readline`처럼 라이브러리 경로를 지정합니다.)

### LAB 1-10. 스크립트 파일로 옮기기

긴 프로그램은 `.bt` 파일로 둡니다. 저장소에 준비된 스크립트를 실행해 봅니다.

```bash
with_load files 5 bt observability/ebpf/labs/bt/opens.bt      # 파일 열기 + 결과(fd/오류), 끝에 실패 요약
with_load exec 5 bt observability/ebpf/labs/bt/execs.bt       # exec + 부모 프로세스
with_load all 6 bt observability/ebpf/labs/bt/syscount.bt     # 5초마다 시스템 호출 상위 10개
```

[opens.bt](../labs/bt/opens.bt)를 열어 보면 진입(`sys_enter_openat`)에서 경로를 저장하고 종료(`sys_exit_openat`)에서 결과와 함께 출력합니다. LAB 1-6과 같은 "시작 저장 → 끝에서 사용" 패턴입니다. 출력 예시(끝부분):

```text
실패한 열기 (프로세스, 오류 번호):
@errors[cat, -2]: 23
@errors[curl, -2]: 40
```

`-2`는 `ENOENT`(파일 없음)입니다. 오류 번호 뜻은 `errno -l`(moreutils) 또는 `man 3 errno`로 확인합니다.

### LAB 1-11. 한 명령만 추적하기

```bash
bt -c '/bin/ls /etc' -e 'tracepoint:syscalls:sys_enter_openat /pid == cpid/ { printf("%s\n", str(args.filename)); }'
```

`-c`로 실행한 명령의 PID가 `cpid`에 들어갑니다. `ls`가 공유 라이브러리와 `/etc`를 여는 순서가 그대로 보입니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 버전마다 문법 차이 | 0.19 미만은 `args->filename`, 이후는 `args.filename`. `kfunc:`는 새 버전에서 `fentry:` | `env.sh`의 `bt`가 자동 변환. 스크립트에 bpftrace 버전을 기록 |
| `printf`는 빈번한 이벤트에 무거움 | 출력이 밀리면 `Lost N events` | 집계(map)로 바꾸거나 필터로 범위를 줄임 |
| `str()` 길이 제한 | 기본 64바이트, 긴 경로가 잘림 | `BPFTRACE_MAX_STRLEN` 환경 변수(최대값은 버전별 상이) |
| `comm`은 15자까지 | 긴 프로세스 이름이 잘림 | 정확히 구분하려면 `pid`를 함께 출력 |
| exec 직후 `comm` | `sys_enter_execve` 시점의 `comm`은 아직 부모 이름 | 새 프로그램 이름은 `tracepoint:sched:sched_process_exec`에서 확인 ([execs.bt](../labs/bt/execs.bt)) |
| 사용자 스택(`ustack`)이 깨짐 | 프레임 포인터 없이 빌드된 바이너리는 스택이 1~2줄만 나옴 | 언어 런타임별 방법(예: Java `-XX:+PreserveFramePointer`) 필요 |
| map 크기 한도 | 키가 너무 많으면(예: 모든 파일 경로) 기본 4096개에서 추가 실패 | 키를 줄이거나 `BPFTRACE_MAP_KEYS_MAX`로 늘림 |
| 종료하지 않은 측정 | `@start[tid]`가 남아 결과에 섞임 | `END { clear(@start); }` |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `Unknown identifier: 'args'`류, `->` 관련 오류 | bpftrace 버전(`bpftrace --version`). `bt` 함수로 실행했나 |
| `Error loading program` | `bt -v ...`로 verifier 로그 마지막 줄. 같은 `args` 필드를 여러 번 읽으면 `$x = args.x`로 먼저 복사 |
| 결과가 비어 있음 | 필터 조건 오타(`comm == "dd "`), 이벤트가 실제로 발생했는지 필터 없이 먼저 실행 |
| `Lost N events` | `printf` 대신 `count()`·`hist()`, 필터 추가 |
| uprobe가 `No probes found` | `nm -D /bin/bash` 출력에서 readline 검색, 또는 `ldd /bin/bash`로 함수가 어느 파일에 있는지 확인 |

## 확인 문제

1. 특정 프로세스(`nginx`)의 `read()` 반환 크기 분포를 보는 원라이너를 써 보세요.
2. LAB 1-6에서 `delete(@start[tid])`를 빼면 어떤 문제가 생길까요?
3. 초당 수십만 번 일어나는 `raw_syscalls:sys_enter`에 `printf`를 걸지 않고 `count()`를 쓰는 이유는?
4. `sys_enter_openat`에서 실패 여부를 알 수 없는 이유와, [opens.bt](../labs/bt/opens.bt)가 이를 해결한 방법은?

<details><summary>답 보기</summary>

1. `bt -e 'tracepoint:syscalls:sys_exit_read /comm == "nginx"/ { @bytes = hist(args.ret); }'`
2. 같은 스레드의 오래된 시작 시각이 map에 남습니다. 필터 `/@start[tid]/`가 다음 종료 이벤트에서 엉뚱한 시작 시각과 짝을 지을 수 있고, map이 계속 커집니다.
3. `count()`는 커널 안에서 숫자만 올리므로 사용자 공간 전달이 없고, `printf`는 이벤트마다 ring buffer로 보내 CPU를 쓰고 유실이 생깁니다.
4. 진입 시점에는 아직 결과(반환값)가 없습니다. opens.bt는 진입에서 경로를 `@path[tid]`에 저장하고, 종료(`sys_exit_openat`)의 `args.ret`과 함께 출력합니다.

</details>
