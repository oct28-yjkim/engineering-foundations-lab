# 03. 모니터링 시나리오 — 증상에서 원인 프로세스까지

[← 02 BCC·libbpf-tools](02-bcc-tools.md) · [코스 개요](../README.md) · [다음: 04 Prometheus 상시 수집 →](04-prometheus-exporter.md)

[Brendan Gregg — Linux Performance Analysis in 60,000 ms](https://netflixtechblog.com/linux-performance-analysis-in-60-000-milliseconds-accc10403c55) · [BCC 도구 튜토리얼](https://github.com/iovisor/bcc/blob/master/docs/tutorial.md)

앱이 느려졌다는 사실만으로는 파일을 기다렸는지, CPU를 배정받지 못했는지 알기 어렵습니다. 증상이 다른 앱 5개를 실행하고 eBPF로 지연이 발생한 지점과 관련 프로세스를 찾습니다.

이 강의를 마치면:

- 증상을 "프로세스·파일·네트워크·디스크·CPU" 중 어느 영역 문제인지 먼저 나눕니다.
- 영역별로 요약 도구 → 상세 도구 → 직접 쓴 bpftrace 순서로 좁혀 들어갑니다.
- 원인을 고친 뒤 같은 도구로 증상이 사라졌는지 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 증상 | 환자가 말하는 "배가 아파요" | 사용자가 겪거나 로그와 지표에서 확인한 문제 |
| 영역 나누기 | 내과·외과 분류 | 프로세스 실행, 파일, 네트워크, 디스크, CPU 대기 중 시간이 걸린 곳을 구분하는 일 |
| 요약 도구 | 혈액 검사 | `syscount`, `biolatency`, `runqlat`처럼 전체 분포를 먼저 보는 도구 |
| 상세 도구 | MRI | `execsnoop`, `opensnoop`, `biosnoop`처럼 이벤트 하나하나를 보는 도구 |
| 기준선(baseline) | 평소 건강 검진 결과 | 문제가 없을 때의 같은 측정값. 비교 대상이 없으면 이상인지 판단할 수 없음 |

## 2. 구조: 영역별로 어떤 도구를 붙이나

**그림 3-1. 논리 구조: 영역별로 붙이는 도구**

```mermaid
flowchart LR
    APP["앱 프로세스"] -->|"fork/exec"| P["프로세스<br/>execsnoop · exitsnoop<br/>bt: sched_process_exec"]
    APP -->|"open/read/write"| F["파일·VFS<br/>opensnoop · filetop<br/>bt: opens.bt · readlat.bt"]
    APP -->|"connect/send"| N["TCP/IP<br/>tcpconnect · tcplife · tcpretrans<br/>bt: tcpconnect.bt"]
    F --> B["블록 I/O<br/>biolatency · biosnoop · biotop<br/>bt: biolat.bt"]
    APP -->|"CPU 대기"| S["스케줄러<br/>runqlat · profile · offcputime<br/>bt: profile:hz:99"]
    SYS["syscount<br/>(어느 영역에 시스템 호출이 몰리나)"] -.-> P & F & N & S
```

**그림 3-2. 물리 구조: 도구가 붙는 커널 계층**

```mermaid
flowchart TB
    subgraph US["사용자 공간"]
        APP["앱 프로세스"]
    end
    subgraph KERN["커널"]
        SC["시스템 호출 진입<br/>syscount · execsnoop · opensnoop"]
        VFS["VFS · 파일 시스템<br/>filetop · readlat.bt"]
        TCP["TCP/IP 스택<br/>tcpconnect · tcplife · tcpretrans"]
        BLK["블록 계층<br/>biolatency · biosnoop"]
        SCHED["스케줄러<br/>runqlat · offcputime"]
    end
    subgraph HW["하드웨어"]
        DISK[("디스크")]
        NIC["NIC"]
        CPU["CPU<br/>profile 99Hz"]
    end
    APP -->|"syscall"| SC
    SC -->|"파일"| VFS
    SC -->|"소켓"| TCP
    VFS -->|"I/O 요청"| BLK
    BLK -->|"읽기·쓰기"| DISK
    TCP -->|"패킷"| NIC
    SCHED -.->|"실행 배정"| CPU
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class APP,SC,VFS,TCP,BLK,SCHED,NIC,CPU proc
    class DISK store
```

## 3. 동작 흐름: 진단 순서

**그림 3-3. 동작 흐름: 진단 순서**

```mermaid
sequenceDiagram
    autonumber
    participant 나 as 엔지니어
    participant 기존 as 기존 도구 (top, iostat, ss, 로그)
    participant 요약 as eBPF 요약 도구
    participant 상세 as eBPF 상세 도구
    나->>기존: 증상 확인, 어느 자원이 이상한가
    기존-->>나: "CPU 높음, 그런데 범인 없음" 같은 빈칸
    나->>요약: syscount / *lat 로 분포·순위 확인
    요약-->>나: 영역과 후보 프로세스
    나->>상세: 해당 영역 snoop 도구, 필요하면 bpftrace로 직접 측정
    상세-->>나: 원인 이벤트(파일 경로, 대상 포트, 프로세스)
    나->>나: 조치 후 같은 도구로 재측정, 기준선과 비교
```

## 4. 기능 한눈에: 증상별 첫 도구

| 증상 | 기존 도구의 빈칸 | 첫 eBPF 도구 | 다음 단계 |
| --- | --- | --- | --- |
| CPU는 높은데 `top`에 범인이 없다 | 짧게 사는 프로세스는 표본 사이에 끝남 | `execsnoop` | 부모 프로세스별 exec 집계 |
| 설정이 적용되지 않는다 | 앱 로그가 "기본값 사용"만 남김 | `opensnoop -x` | 실제로 찾은 경로 확인 |
| 응답이 느리고 가끔 오류 | 로그에 대상 주소가 없음 | `tcpconnect`, `tcplife` | 연결 대상·결과·지속 시간 |
| 디스크 쓰기가 느리다 | `iostat` 평균은 정상 | `biolatency` | 요청 종류(`rwbs`)·프로세스별 집계 |
| 주기 작업이 들쭉날쭉 늦다 | CPU 사용률만으로는 대기 시간을 모름 | `runqlat` | `profile`로 CPU 점유 프로세스 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　지연이 발생한 시간 범위 → 정상 구간과 다른 커널 이벤트

1. **Skydive에 요청** “이 실습에서 ‘지연이 발생한 시간 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요.
3. **결과 확인** **정상 구간과 다른 커널 이벤트**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 시나리오 4에서 iostat의 처리량은 작은데 다른 앱이 느려진 이유는?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 17 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source observability/ebpf/labs/env.sh   # 저장소 루트에서
```

각 시나리오는 `bash observability/ebpf/labs/scenarios.sh <이름> [초] &`로 문제 앱을 뒤에서 실행해 두고, 같은 터미널에서 원인을 찾습니다. 앱 출력은 `/tmp/ebpf-app.log`에 쌓입니다(다른 터미널에서 `&` 없이 실행해도 됩니다). 계속 도는 도구(`opensnoop`, `.bt` 스크립트)는 앞에 `EBPF_TIMEOUT=<초>`를 붙여 그 시간 뒤 Ctrl-C처럼 멈추게 했습니다. 문제 앱은 bash 사본에 `health-check`, `myapp` 같은 이름을 붙여 실행하므로 eBPF 도구에 그 이름으로 보입니다. **답을 보기 전에 먼저 스스로 찾아보세요.** [scenarios.sh](../labs/scenarios.sh)를 열면 원인이 적혀 있으니 끝난 뒤에 확인합니다.

### 시나리오 1. CPU는 높은데 `top`에 범인이 없다

문제 앱 실행:

```bash
bash observability/ebpf/labs/scenarios.sh shortlived 20 > /tmp/ebpf-app.log 2>&1 &
```

**기존 도구로 먼저:** `top -d 1`을 10초 봅니다. `%Cpu(s)`의 `us`·`sy`는 올랐는데 상위 프로세스 목록에는 뚜렷한 범인이 없습니다. (q로 종료)

**eBPF로:**

```bash
bcc execsnoop -T | head -30
```

`true`, `id`가 초당 수백 번 실행되는 것이 보입니다. 누가 띄우는지 부모별로 셉니다.

```bash
bt -e 'tracepoint:sched:sched_process_exec { @[curtask->real_parent->comm] = count(); } interval:s:5 { exit(); }'
```

출력 예시:

```text
@[bash]: 3
@[health-check]: 1043
```

**결론:** `health-check`가 5초에 1천 번 넘게 프로세스를 띄웁니다. 프로세스 하나하나는 수 ms만 살아서 `top` 표본 간격(1~3초) 사이에 사라졌습니다. 조치는 루프 안의 외부 명령을 셸 내장 기능으로 바꾸거나 실행 주기를 늘리는 것입니다.

### 시나리오 2. 설정 파일이 적용되지 않는다

문제 앱 실행:

```bash
bash observability/ebpf/labs/scenarios.sh missingconf 20 > /tmp/ebpf-app.log 2>&1 &
sleep 1; tail -1 /tmp/ebpf-app.log; cat /etc/myapp/config.yaml
```

예상 출력:

<!-- lab: expect -->
```text
[myapp] 설정 없음, 기본값으로 실행합니다
port: 8080
```

앱은 기본값으로 실행한다고만 말하는데, `/etc/myapp/config.yaml`은 분명히 있습니다.

**eBPF로:**

```bash
EBPF_TIMEOUT=5 bcc opensnoop -x -n myapp
```

출력 예시:

```text
PID    COMM              FD ERR PATH
10359  myapp             -1   2 /etc/myapp/conf.yaml
```

**결론:** 앱은 `config.yaml`이 아니라 `conf.yaml`을 찾고 있었습니다(`ERR 2` = ENOENT). 로그에 경로가 없어도 커널은 앱이 실제로 요청한 경로를 압니다. 권한 문제였다면 `ERR 13`(EACCES)이 찍힙니다. 같은 일을 bpftrace로 하면:

```bash
EBPF_TIMEOUT=5 bt observability/ebpf/labs/bt/opens.bt | grep -E "myapp|실패|@errors"
```

### 시나리오 3. 응답이 느리고 가끔 "cache unavailable"

문제 앱 실행:

```bash
bash observability/ebpf/labs/scenarios.sh refused 20 > /tmp/ebpf-app.log 2>&1 &
```

**eBPF로:**

```bash
EBPF_TIMEOUT=5 bt observability/ebpf/labs/bt/tcpconnect.bt
```

출력 예시:

```text
PID     COMM             DEST                                    DPORT
10320   api-server       127.0.0.1                                6379
10322   api-server       127.0.0.1                                6379
```

`bcc tcpconnect -t`나 `bcc tcplife`로도 확인합니다. `tcplife`에서 이 연결은 `MS` 0.0x, `TX_KB`·`RX_KB` 0으로 끝납니다. 연결이 즉시 거부되었다는 뜻입니다.

```bash
ss -ltn | grep 6379 || echo "6379 포트에서 듣는 프로세스 없음"
```

**결론:** `api-server`가 요청마다 존재하지 않는 Redis(6379)에 연결을 시도합니다. 거부(RST)는 빠르지만, 원격 서버였다면 SYN 재전송 타임아웃(수 초)만큼 응답이 늦어집니다. 대상이 원격이고 응답이 없을 때는 `bcc tcpretrans`에 같은 주소가 반복해서 나타납니다.

### 시나리오 4. 디스크 쓰기가 느리다

**기준선 먼저:** 부하 없이 5초 측정해 둡니다.

```bash
bcc biolatency -D 5 1
```

문제 앱 실행:

```bash
bash observability/ebpf/labs/scenarios.sh syncwrite 25 > /tmp/ebpf-app.log 2>&1 &
```

**eBPF로:** 같은 명령을 다시 실행해 기준선과 비교합니다.

```bash
bcc biolatency -D 5 1
```

I/O 건수가 크게 늘고 꼬리(`1024 -> 2047` µs 이상)가 생깁니다. 어떤 프로세스가 어떤 종류의 요청을 내는지 셉니다.

```bash
bt -e 'tracepoint:block:block_rq_issue { @[comm, args.rwbs] = count(); } interval:s:5 { exit(); }'
```

출력 예시:

```text
@[dd, WSM]: 1322
@[kworker/3:1H, FF]: 5160
@[kworker/2:1H, FF]: 6669
```

`rwbs`는 요청 종류입니다. `W` 쓰기, `S` 동기(sync), `F` 캐시 플러시(FF = 앞뒤 플러시), `M` 메타데이터. `dd`의 동기 쓰기 1건마다 커널 작업자(`kworker`)가 디스크 캐시 플러시를 여러 번 보내고 있습니다. `dd`를 누가 띄웠는지는:

```bash
EBPF_TIMEOUT=10 bcc execsnoop -n dd | head -3   # PPID 열 확인
EBPF_TIMEOUT=10 bt -e 'tracepoint:sched:sched_process_exec /comm == "dd"/ { printf("부모: %s\n", curtask->real_parent->comm); exit(); }'   # 부모 이름 → log-writer
```

**결론:** `log-writer`가 4KB마다 `O_SYNC`로 써서 매번 디스크 캐시 플러시를 강제합니다. 처리량(MB/s)은 작아서 `iostat`의 `%util`·평균으로는 잘 안 드러나지만, 같은 디스크를 쓰는 다른 앱의 지연이 늘어납니다. 조치는 버퍼링 후 주기적 `fsync`로 바꾸는 것입니다.

### 시나리오 5. 주기 작업이 들쭉날쭉 늦다

**기준선:** `bcc runqlat 5 1` (부하 없음)

문제 앱 실행:

```bash
bash observability/ebpf/labs/scenarios.sh noisy 25 > /tmp/ebpf-app.log 2>&1 &
sleep 3; grep -m1 '지연' /tmp/ebpf-app.log
```

`[web-app] tick 지연 22ms`처럼 10ms 주기 작업이 두세 배 늦어집니다.

**eBPF로:**

```bash
bcc runqlat 5 1
```

기준선과 달리 ms 단위(`1024 -> 2047`, `2048 -> 4095` µs) 대기가 생깁니다. "실행할 준비가 됐는데 CPU를 못 받은 시간"이 늘었다는 뜻입니다. 누가 CPU를 쓰고 있는지 샘플링합니다.

```bash
bt -e 'profile:hz:99 { @[comm] = count(); } interval:s:5 { exit(); }'
```

출력 예시(4 vCPU):

```text
@[web-app]: 18
@[batch-job]: 1540
```

**결론:** 5초 × 99Hz × 4 CPU ≈ 1,980 표본 중 `batch-job`이 1,540개(약 78%)를 차지합니다. CPU 개수보다 많은 스레드가 계속 돌아 `web-app`이 깨어나도 바로 CPU를 받지 못합니다. 조치는 배치 작업의 스레드 수 제한, `nice`, 또는 cgroup(`systemd-run -p CPUQuota=200%`)으로 CPU 상한을 두는 것입니다. 조치 후 `runqlat`이 기준선으로 돌아오는지 확인합니다.

### 마무리: 한꺼번에 보기

다섯 시나리오를 모두 켜 두고(`for s in shortlived missingconf refused syncwrite noisy; do bash observability/ebpf/labs/scenarios.sh $s 120 & done`) 아무 정보 없이 원인을 하나씩 찾아봅니다. `bcc syscount -P -d 5`로 시스템 호출이 몰린 프로세스부터 보는 것이 출발점입니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 기준선이 없으면 판단 불가 | `biolatency`의 2ms 꼬리가 원래 있던 것인지 모름 | 문제없을 때 같은 명령으로 측정해 저장. 04 강의처럼 상시 수집 |
| `comm`은 실행 파일 이름 | 스크립트 언어 앱은 모두 `python3`, `node`, `bash`로 보임 | `pid`와 `execsnoop`의 인자, `/proc/<pid>/cmdline`으로 구분 |
| 컨테이너·cgroup 구분 | 같은 이름의 프로세스가 여러 컨테이너에 있을 때 구분이 어려움 | bpftrace `cgroup` 내장 변수, `cgroupid()`로 필터 |
| 커널 작업자에게 책임이 넘어감 | 디스크 플러시·쓰기 되돌림(writeback)은 `kworker` 이름으로 보임 | 요청 종류(`rwbs`)와 시간 상관관계로 원래 프로세스 추적 |
| 운영 서버 오버헤드 | snoop 도구를 오래 켜 두면 이벤트가 많을 때 CPU 사용 | 요약 도구로 범위를 좁힌 뒤 짧게(수십 초) 상세 도구 실행 |
| 시나리오는 단순화된 재현 | 실제 장애는 원인이 여러 개 겹침 | 한 원인을 고친 뒤 다시 측정해 남은 원인 확인 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `scenarios.sh` 실행 후 도구에 아무것도 안 보임 | `-n` 이름 필터 철자, 시나리오가 아직 실행 중인지(`pgrep -l myapp`) |
| `biolatency`에 차이가 거의 없음 | VM 디스크가 호스트 캐시를 쓰면 지연이 작게 보임. `rwbs`·건수 차이로 판단 |
| `runqlat` 꼬리가 안 생김 | vCPU가 많으면 `noisy`의 스레드(CPU×2)로도 여유가 있을 수 있음. 실행 시간을 늘리고 `profile`로 점유율 확인 |
| 시나리오가 끝나지 않음 | Ctrl-C 후 `pkill -f ebpf-scenario` |

## 확인 문제

1. 시나리오 1에서 `top` 대신 `execsnoop`이 범인을 찾을 수 있었던 이유를 "표본(sampling)과 이벤트(event)"라는 말로 설명해 보세요.
2. 시나리오 4에서 `iostat`의 처리량은 작은데 다른 앱이 느려진 이유는?
3. 시나리오 5에서 CPU 사용률 대신 `runqlat`을 보는 것이 응답 지연 판단에 더 직접적인 이유는?

<details><summary>답 보기</summary>

1. `top`은 일정 간격으로 프로세스 목록을 찍는 표본 방식이라 그 사이에 태어나고 죽은 프로세스는 보이지 않습니다. `execsnoop`은 exec가 일어날 때마다 커널 hook이 실행되는 이벤트 방식이라 하나도 놓치지 않습니다.
2. 4KB 동기 쓰기마다 디스크 캐시 플러시가 발생해, 데이터 양은 작아도 디스크가 플러시를 처리하느라 다른 요청을 늦게 처리합니다. 평균 처리량 지표에는 이 "요청당 비용"이 드러나지 않습니다.
3. CPU 사용률이 100%여도 대기 시간이 짧을 수 있고, 80%여도 순간적으로 몰리면 길 수 있습니다. 앱이 체감하는 지연은 "준비됐는데 CPU를 기다린 시간"이고, `runqlat`이 그 값을 직접 잽니다.

</details>
