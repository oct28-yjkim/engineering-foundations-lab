# eBPF — 커널 안에서 직접 보는 리눅스 모니터링

<!-- reading:start -->

<a id="read"></a>

## 파일을 계속 여는 프로세스를 어떤 관찰로 찾을까?

**How can we tell which process opened the files?**

**해설 / Reading**　기초 / Basic

열려 있는 파일의 현재 목록만 보면 짧게 열었다가 닫은 파일은 빠집니다. 한 시점의 상태와 일정 시간 동안 일어난 사건의 차이입니다.

A snapshot of open files misses short-lived opens. Current state and a history of events answer different questions.

열기 시도를 세었다면 실패도 포함될 수 있습니다. 성공 횟수가 필요하면 반환 결과와 관찰 구간을 함께 확인하세요.

An open attempt may fail. To count successful opens, check return values and the observation window.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

프로세스별 이벤트 수와 시각을 대조하고 관찰에서 빠진 범위를 밝힌다.

Compare event counts by process and note what the trace misses.

[과제 자료 / Exercise material](lessons/03-monitoring-scenarios.md) · [원리 더 읽기 / Further reading](lessons/00-overview.md)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [관측](../README.md) › eBPF

> **처음이라면 [환경 준비](environment.md) → [00 개요와 첫 프로그램](lessons/00-overview.md) 순서로 시작하세요.**

프로세스·파일 디스크립터·시스템 호출부터 실습하려면 [POSIX·Linux 운영체제](../../foundations/posix-linux/README.md)를 먼저 읽으세요.

eBPF는 **리눅스 커널을 고치거나 재부팅하지 않고, 커널 안에서 작은 프로그램을 안전하게 실행**하는 기술입니다. 이 코스에서는 eBPF로 "어떤 프로세스가 무슨 파일을 열었나", "어디로 TCP 연결을 시도했나", "디스크 I/O가 몇 마이크로초 걸렸나"를 직접 측정합니다. 각 강의는 "쉬운 용어 → 구조 → 동작 흐름 → 기능 → 복사해서 실행하는 LAB → 제약사항 → 문제 해결 → 확인 문제" 순서입니다.

모든 LAB은 **bash**로 작성했고 **Ubuntu 22.04/24.04와 Amazon Linux 2023**에서 같은 명령으로 실행합니다. 두 배포판의 패키지 이름·도구 경로 차이는 [`labs/env.sh`](labs/env.sh)의 `bt`·`bcc` 함수가 흡수합니다.

## 시작하기

`top`에서 본 CPU 사용률과 응답 시간이 왜 다를 수 있는지 궁금하다면 [Linux CPU 실습](../linux-monitoring/lessons/01-cpu.md)부터 해 보세요. 실행 대기까지 구별할 단서가 필요할 때 이 과정의 `runqlat`으로 이어집니다.

| 순서 | 문서 | 내용 |
| --- | --- | --- |
| ① | [환경 준비](environment.md) | Ubuntu·Amazon Linux 2023 설치 차이, Windows는 Hyper-V VM·EC2·WSL2 중 선택 |
| ② | [00 개요와 첫 프로그램](lessons/00-overview.md) | eBPF가 커널에서 실행되는 경로, 첫 bpftrace 실행, bpftool로 로드된 프로그램 보기 |
| ③ | [01 bpftrace 기본 사용법](lessons/01-bpftrace-basics.md) | probe·필터·맵·히스토그램, 원라이너 12개와 스크립트 파일 |

## 강의

| 강의 | 주제 | 한 줄 설명 | 예상 시간 |
| --- | --- | --- | --- |
| [00](lessons/00-overview.md) | 개요·첫 프로그램 | 프로그램이 검증기 → JIT → hook → map을 거쳐 결과를 내는 과정 | 2시간 |
| [01](lessons/01-bpftrace-basics.md) | bpftrace 기본 | 한 줄 명령으로 커널 이벤트를 세고, 시간을 재고, 분포를 그리기 | 4시간 |
| [02](lessons/02-bcc-tools.md) | BCC·libbpf-tools | 이미 만들어진 도구 모음: execsnoop, opensnoop, tcpconnect, tcplife, biolatency, runqlat | 3시간 |
| [03](lessons/03-monitoring-scenarios.md) | 모니터링 시나리오 | 증상(“CPU가 높다”, “설정 파일을 못 찾는다”, “디스크가 느리다”)에서 원인 프로세스까지 좁히기 | 4시간 |
| [04](lessons/04-prometheus-exporter.md) | Prometheus 상시 수집 | ebpf_exporter로 커널 지표를 Prometheus에 넣고 PromQL로 p99 계산, 오버헤드 측정 | 3시간 |

## LAB 자료

| 파일 | 역할 |
| --- | --- |
| [labs/setup.sh](labs/setup.sh) | 배포판을 감지해 bpftrace·BCC·bpftool·커널 헤더·부하 도구 설치 |
| [labs/check.sh](labs/check.sh) | 커널 버전·BTF·CONFIG_BPF·헤더·권한·tracefs 점검 후 실제 로드 시험 |
| [labs/env.sh](labs/env.sh) | `bt`(bpftrace 버전 차이 흡수), `bcc`(도구 이름·경로 차이 흡수), `with_load`(부하와 함께 N초 관측), `with_scenario`, `lab_up`·`lab_check`·`lab_down` |
| [labs/load.sh](labs/load.sh) | 관측 대상 부하: `exec` · `files` · `net` · `disk` · `cpu` · `all` |
| [labs/scenarios.sh](labs/scenarios.sh) | 03 강의용 원인을 숨긴 문제 앱 5종: `shortlived` · `missingconf` · `refused` · `syncwrite` · `noisy` |
| [labs/bt/](labs/bt/opens.bt) | bpftrace 스크립트: [opens](labs/bt/opens.bt) · [execs](labs/bt/execs.bt) · [syscount](labs/bt/syscount.bt) · [tcpconnect](labs/bt/tcpconnect.bt) · [biolat](labs/bt/biolat.bt) · [readlat](labs/bt/readlat.bt) |
| [labs/prometheus/](labs/prometheus/compose.yaml) | ebpf_exporter + Prometheus Compose와 scrape 설정 |
| [labs/validation.md](labs/validation.md) | 실제로 실행해 본 범위와 직접 확인할 항목 |

강의 LAB을 처음부터 끝까지 한 번에 실행해 예상 출력과 비교하려면 저장소 루트에서 `python3 scripts/lab_run.py observability/ebpf`를 실행합니다. 환경만 확인하려면 `--mode smoke`(`lab_up` → `lab_check` → `lab_down`)를 붙입니다. 형식은 [LAB 표준](../../foundations/lab-standard.md)을 따릅니다.

## 버전과 범위

- 기준: 커널 **5.15 이상**, BTF(`/sys/kernel/btf/vmlinux`) 있음. Ubuntu 22.04(5.15)·24.04(6.8)와 Amazon Linux 2023(6.1/6.12) 기본 커널이 해당합니다.
- 다루는 것: 트레이싱·관측(tracepoint, kprobe, uprobe, perf 이벤트), bpftrace, BCC/libbpf-tools, bpftool, ebpf_exporter.
- 다루지 않는 것: XDP·tc 패킷 처리, 직접 C로 libbpf 프로그램 작성, Cilium·Falco·Tetragon 같은 eBPF 기반 제품. 네트워크 데이터 경로의 eBPF는 [서비스 네트워킹](../../service-network/README.md)의 Cilium 경로와 연결됩니다.
- 데이터센터 전체를 상시 감시하는 지표·로그·알림 체계는 [온프레미스 모니터링](../onprem-monitoring/README.md)에서 다룹니다. 그쪽 알림으로 "어느 서버"까지 좁힌 뒤 이 코스의 도구로 "어느 프로세스·syscall"까지 내려가는 순서가 자연스럽습니다. [04 강의](lessons/04-prometheus-exporter.md)의 ebpf_exporter는 그 Prometheus에 그대로 붙일 수 있습니다.
- Windows에서는 eBPF LAB을 직접 실행할 수 없습니다. [환경 준비](environment.md)에서 Linux VM 또는 EC2를 준비합니다.

## 근거 자료

- [ebpf.io — What is eBPF?](https://ebpf.io/what-is-ebpf/): 구조·verifier·JIT·map·hook 개념의 기준 설명
- [Linux 커널 BPF 문서](https://docs.kernel.org/bpf/): 프로그램 타입, map, verifier 공식 문서
- [bpftrace 원라이너 튜토리얼](https://github.com/bpftrace/bpftrace/blob/master/docs/tutorial_one_liners.md) · [bpftrace 언어 문서](https://github.com/bpftrace/bpftrace/blob/master/docs/language.md)
- [BCC 저장소](https://github.com/iovisor/bcc) · [BCC 설치 문서](https://github.com/iovisor/bcc/blob/master/INSTALL.md) · [BCC 도구 튜토리얼](https://github.com/iovisor/bcc/blob/master/docs/tutorial.md) · [libbpf-tools](https://github.com/iovisor/bcc/tree/master/libbpf-tools)
- [bpftool](https://github.com/libbpf/bpftool) · [cloudflare/ebpf_exporter](https://github.com/cloudflare/ebpf_exporter)
- [Brendan Gregg — Linux eBPF Tracing Tools](https://www.brendangregg.com/ebpf.html): 도구 지도와 성능 분석 방법
