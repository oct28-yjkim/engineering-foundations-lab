# eBPF LAB 검증 기록

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 검증 기록 읽기</summary>

**읽기 목표** 과거에 검증한 범위와 현재 환경에서 다시 확인할 범위를 구분합니다.

1. **Skydive에 요청** “이 기록에서 실행 환경과 확인한 결과가 함께 적힌 부분을 짚어 줘.”
2. **기록 대조** 기록 한 건을 골라 버전, 입력, 관찰값을 적고 내 실습 조건과 나란히 놓으세요.
3. **결과 확인** 같은 조건에서 직접 재현한 항목에만 오늘의 관찰값을 적으세요. 기록이 없는 항목은 미확인으로 두세요.

[Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

[코스 개요](../README.md) · [환경 준비](../environment.md)

강의를 작성하면서 **실제로 실행한 것**과 **직접 확인해야 할 것**을 구분해 둡니다.

## 실행 환경 (2026-12-06)

| 항목 | 값 |
| --- | --- |
| OS | Ubuntu 24.04.5 LTS (클라우드 VM) |
| 커널 | 6.18 (BTF 있음, `CONFIG_KPROBES` 없음, fentry 없음, 커널 헤더 패키지 없음) |
| bpftrace | 0.20.2 (Ubuntu 패키지) |
| BCC | bpfcc-tools 0.29.1, libbpf-tools 0.29.1 (Ubuntu 패키지) |
| Docker | 29.9, Compose v5.7 |

## 실제 실행해 결과를 확인한 것

| 대상 | 결과 |
| --- | --- |
| [check.sh](check.sh) | 모든 점검 항목 출력, 마지막 로드 시험 `[OK]` |
| [env.sh](env.sh) `bt` | 0.20에서 그대로 실행. 0.17로 가정한 시험에서 `args.` → `args->` 변환(인자·`.bt` 파일 모두) 확인 |
| [env.sh](env.sh) `bcc` | libbpf-tools 버전을 먼저 고르고, 없을 때 BCC 파이썬으로 넘어가는 것 확인 |
| bpftrace 스크립트 | [opens.bt](bt/opens.bt), [execs.bt](bt/execs.bt), [syscount.bt](bt/syscount.bt), [tcpconnect.bt](bt/tcpconnect.bt), [biolat.bt](bt/biolat.bt) 부하와 함께 실행, 예상 출력 확인 |
| 01 강의 원라이너 | LAB 1-2 ~ 1-9, 1-11 실행 (uprobe `readline`은 대화형 bash 입력으로 확인) |
| libbpf-tools | `execsnoop -T`, `opensnoop -x`, `exitsnoop`, `syscount -P/-d`, `biolatency -D`, `runqlat`, `tcplife`, `execsnoop -n` |
| [scenarios.sh](scenarios.sh) | 5개 시나리오 모두 실행, 03 강의의 도구로 원인 이벤트가 보이는 것 확인 |
| [prometheus.yml](prometheus/prometheus.yml) · [alerts.yml](prometheus/alerts.yml) | `promtool check config` 통과 (규칙 2개) |
| [compose.yaml](prometheus/compose.yaml) | `docker compose config` 통과, 이미지 태그(`ebpf_exporter:v2.5.1`, `prometheus:v3.5.0`) 레지스트리 존재 확인 |
| 셸 스크립트 | `shellcheck -S warning` 경고 없음 |

## 이 환경에서 실행하지 못한 것 (직접 확인 필요)

| 대상 | 이유 | 확인 방법 |
| --- | --- | --- |
| BCC 파이썬 도구(`*-bpfcc`) | 커널 헤더 패키지가 없는 커널 → `Failed to compile BPF module` (환경 준비 문제 해결 표에 그대로 반영) | 배포판 기본 커널 VM·EC2에서 `bcc execsnoop -T` |
| kprobe 기반: [readlat.bt](bt/readlat.bt), BCC/libbpf `tcpconnect` | 커널에 `CONFIG_KPROBES` 없음 | 배포판 기본 커널에서 실행 |
| `bpftool` 명령(00 강의 LAB 0-3) | 이 커널용 `linux-tools` 패키지 없음 | Ubuntu `linux-tools-$(uname -r)`, AL2023 `bpftool` 설치 후 |
| ebpf_exporter 실행(04 강의 LAB 4-1 ~ 4-5) | 세션 네트워크 정책으로 ghcr 이미지 레이어 다운로드 차단 | Compose 기동 후 `curl localhost:9435/metrics` |
| Amazon Linux 2023 전체 | AL2023 머신 없음. 패키지 이름은 AWS 보안 공지([bcc-tools 0.26](https://alas.aws.amazon.com/AL2023/ALAS-2024-626.html), [bpftrace 0.17](https://alas.aws.amazon.com/AL2023/ALAS-2024-627.html))로 확인 | EC2 AL2023에서 `setup.sh` → `check.sh` → 01 강의 |
| AL2023 libbpf-tools 실행 파일 이름 | 배포판별 이름 규칙 미확인. `bcc` 함수는 `/usr/sbin/<도구>`와 `bpf-<도구>`를 모두 찾음 | `rpm -ql libbpf-tools` |
| WSL2 | Windows 환경 없음 | `check.sh` 결과로 판단 |

## LAB 표준 러너 검증 (2026-12-06)

`python3 scripts/lab_run.py observability/ebpf`로 강의 00~04의 bash 블록을 순서대로 실행하고 `<!-- lab: expect -->` 출력과 대조했습니다. 두 터미널이 필요하던 블록은 `with_load`(부하를 같은 셸 뒤에서 돌림)와 `EBPF_TIMEOUT`(N초 뒤 Ctrl-C처럼 멈춤)으로 바꿨습니다.

| 환경 | 결과 |
| --- | --- |
| 클라우드 컨테이너(Ubuntu 24.04, 커널 6.18, bpftrace 0.20.2, libbpf-tools 0.29.1) | 00·01·03·04 통과. 02의 `tcpconnect`(kprobe 없음)와 03의 `ss`(미설치) 두 블록만 환경 탓 실패 |
| GitHub Actions ubuntu-latest(Ubuntu 26.04) | 아래 차이를 고친 뒤 full 실행(결과는 PR #41 CI) |

Ubuntu 26.04 러너에서 처음 발견한 차이와 대응:

| 차이 | 대응 |
| --- | --- |
| BCC 파이썬 도구(`*-bpfcc`)가 커널 헤더가 있어도 모두 `Failed to compile BPF module` | `bcc` 함수가 libbpf-tools를 먼저 쓰도록 변경, `setup.sh`에 `libbpf-tools` 추가 |
| libbpf-tools 0.35는 실행 파일 이름이 `<도구>-libbpf` (24.04의 0.29는 `/usr/sbin/<도구>`) | `_core_tool`이 두 이름 규칙을 모두 찾음 |
| 새 bpftrace는 필터 줄 끝의 `//` 주석에서 `syntax error, unexpected }` | [tcpconnect.bt](bt/tcpconnect.bt) 주석을 줄 위로 이동 |
| 첫 줄이 `Attaching 1 probe...`(0.20) → `Attached 1 probe` | 예상 출력에서 그 줄을 빼고 본문에 두 문구를 설명 |
| `bpftrace -v`의 verifier 로그 형식 변경 | LAB 0-5 출력을 "출력 예시"로 |
| `ps -C dd`로 부모를 찾는 줄이 dd가 사이에 끝나면 빈 PID로 실패 | `sched_process_exec` tracepoint에서 `curtask->real_parent->comm`을 찍는 원라이너로 교체 |

## 작성 중 발견한 사항

- bpftrace 0.20 + 커널 6.18 조합에서 `tracepoint:sock:inet_sock_set_state`의 `args` 필드를 직접 여러 번 읽는 코드가 verifier에서 `dereference of modified ctx ptr`로 거절되었습니다. [tcpconnect.bt](bt/tcpconnect.bt)는 필드를 지역 변수로 먼저 복사하도록 작성했고, 00·01 강의 문제 해결 표에 반영했습니다.
- bpftrace 0.20은 삼항 연산자(`? :`)의 결과로 `ntop()` 값을 받을 수 없어(`Ternary return type unsupported inet`) `if/else`로 작성했습니다.
