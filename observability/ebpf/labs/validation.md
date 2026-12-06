# eBPF LAB 검증 기록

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
| [env.sh](env.sh) `bcc` | 커널 헤더가 없어 libbpf-tools 버전으로 자동 전환 확인 |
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

## 작성 중 발견한 사항

- bpftrace 0.20 + 커널 6.18 조합에서 `tracepoint:sock:inet_sock_set_state`의 `args` 필드를 직접 여러 번 읽는 코드가 verifier에서 `dereference of modified ctx ptr`로 거절되었습니다. [tcpconnect.bt](bt/tcpconnect.bt)는 필드를 지역 변수로 먼저 복사하도록 작성했고, 00·01 강의 문제 해결 표에 반영했습니다.
- bpftrace 0.20은 삼항 연산자(`? :`)의 결과로 `ntop()` 값을 받을 수 없어(`Ternary return type unsupported inet`) `if/else`로 작성했습니다.
