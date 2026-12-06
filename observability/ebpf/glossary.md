# eBPF 용어 사전

[코스 개요](README.md)

강의 첫머리 "쉬운 말로 먼저" 표의 용어를 강의 순서로 모았습니다. 영문이 `—`인 칸은 원래 이름이 영문(제품·설정 이름)인 용어입니다.

## 00. eBPF 한눈에 보기와 첫 프로그램

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| eBPF 프로그램 | eBPF program | 커널 안에서 실행되는 제한된 바이트코드 프로그램 | [00](lessons/00-overview.md) |
| Hook | — | 프로그램을 붙일 수 있는 커널 지점. 시스템 호출 진입·종료, 함수 호출, 타이머, 네트워크 패킷 도착 등 | [00](lessons/00-overview.md) |
| Tracepoint | — | 커널 개발자가 일부러 만든 고정 관측 지점. 커널 버전이 바뀌어도 이름·인자가 잘 안 바뀜 | [00](lessons/00-overview.md) |
| kprobe / kretprobe | — | 거의 모든 커널 함수의 시작·끝에 동적으로 붙는 지점. 강력하지만 커널 버전마다 함수가 바뀔 수 있음 | [00](lessons/00-overview.md) |
| uprobe | — | 사용자 프로그램(bash, libc, 내 앱)의 함수에 붙는 지점 | [00](lessons/00-overview.md) |
| Verifier | — | 로드 전에 프로그램이 무한 루프·잘못된 메모리 접근이 없는지 증명하는 커널 검사기. 통과 못 하면 로드 거절 | [00](lessons/00-overview.md) |
| JIT | — | 바이트코드를 CPU 기계어로 바꿔 빠르게 실행 | [00](lessons/00-overview.md) |
| Map | — | 커널 프로그램과 사용자 공간 도구가 함께 읽고 쓰는 키-값 저장소. 카운트·히스토그램이 여기 쌓임 | [00](lessons/00-overview.md) |
| Ring buffer | — | 이벤트 하나하나를 사용자 공간으로 흘려보내는 통로 | [00](lessons/00-overview.md) |
| BTF | — | 커널 자료구조의 형식 정보(`/sys/kernel/btf/vmlinux`). 있으면 헤더 없이 구조체 필드를 읽을 수 있음 | [00](lessons/00-overview.md) |
| CO-RE | — | BTF를 이용해 다른 커널 버전에서도 다시 컴파일하지 않고 실행하는 방식(libbpf-tools가 사용) | [00](lessons/00-overview.md) |

## 01. bpftrace 기본 사용법 — 한 줄로 세고, 재고, 분포 보기

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Probe | — | `tracepoint:syscalls:sys_enter_openat`처럼 `종류:대상:이름` | [01](lessons/01-bpftrace-basics.md) |
| Filter (predicate) | — | `/comm == "curl"/`처럼 `/ /` 사이 조건. 참일 때만 동작 실행 | [01](lessons/01-bpftrace-basics.md) |
| Action | — | `{ }` 안의 코드. 출력·집계·변수 저장 | [01](lessons/01-bpftrace-basics.md) |
| 내장 변수 | builtin variables | `pid`, `tid`, `comm`(프로세스 이름), `uid`, `nsecs`(나노초 시각), `elapsed`, `cpu`, `kstack`, `ustack`, `retval`, `args` | [01](lessons/01-bpftrace-basics.md) |
| 지역 변수 `$` | scratch variables | `$x = ...`. 한 번의 이벤트 처리 동안만 유효 | [01](lessons/01-bpftrace-basics.md) |
| 집계 함수 | aggregation functions | `count()` 횟수, `sum(x)`, `avg(x)`, `min(x)`, `max(x)`, `hist(x)` 2의 거듭제곱 구간, `lhist(x, 최소, 최대, 간격)` 일정 간격 | [01](lessons/01-bpftrace-basics.md) |
| `BEGIN` / `END` | — | 프로그램 시작·종료 때 한 번 실행. 머리글 출력, 정리 | [01](lessons/01-bpftrace-basics.md) |
| `interval:s:N` | — | N초마다 실행. 주기적 출력에 사용 | [01](lessons/01-bpftrace-basics.md) |

## 02. BCC·libbpf-tools — 이미 만들어진 eBPF 도구 모음

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| BCC | — | Python 프론트엔드 + C로 쓴 eBPF 코드. **실행할 때마다** 커널 헤더로 C를 컴파일 | [02](lessons/02-bcc-tools.md) |
| libbpf-tools | — | 같은 도구를 C + libbpf로 다시 쓴 것. 미리 컴파일, BTF로 커널 차이를 맞춤(CO-RE). 헤더 불필요, 시작 빠름 | [02](lessons/02-bcc-tools.md) |
| `-bpfcc` 접미사 | -bpfcc suffix | Ubuntu가 붙이는 이름. `execsnoop-bpfcc` | [02](lessons/02-bcc-tools.md) |
| `/usr/share/bcc/tools/` | — | Amazon Linux·Fedora 계열의 BCC 도구 경로 | [02](lessons/02-bcc-tools.md) |
| snoop 류 | snoop tools | 이벤트를 하나씩 출력 (`execsnoop`, `opensnoop`) | [02](lessons/02-bcc-tools.md) |
| lat·dist 류 | latency · distribution tools | 지연 분포를 히스토그램으로 요약 (`biolatency`, `runqlat`) | [02](lessons/02-bcc-tools.md) |
| top 류 | top tools | 주기적으로 상위 항목 출력 (`biotop`, `tcptop`) | [02](lessons/02-bcc-tools.md) |

## 03. 모니터링 시나리오 — 증상에서 원인 프로세스까지

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 증상 | symptom | 사용자·로그·지표에서 보이는 현상 (느림, 오류, CPU 높음) | [03](lessons/03-monitoring-scenarios.md) |
| 영역 나누기 | subsystem breakdown | 프로세스 생성 / 파일 / 네트워크 / 디스크 / CPU 스케줄링 중 어디서 시간이 쓰이나 | [03](lessons/03-monitoring-scenarios.md) |
| 요약 도구 | summary tools | `syscount`, `biolatency`, `runqlat`처럼 전체 분포를 먼저 보는 도구 | [03](lessons/03-monitoring-scenarios.md) |
| 상세 도구 | per-event tools | `execsnoop`, `opensnoop`, `biosnoop`처럼 이벤트 하나하나를 보는 도구 | [03](lessons/03-monitoring-scenarios.md) |
| 기준선 | baseline | 문제가 없을 때의 같은 측정값. 비교 대상이 없으면 이상인지 판단할 수 없음 | [03](lessons/03-monitoring-scenarios.md) |

## 04. Prometheus로 상시 수집 — ebpf_exporter

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| Exporter | — | 측정값을 `/metrics` HTTP 주소에 Prometheus 형식으로 내놓는 프로그램 | [04](lessons/04-prometheus-exporter.md) |
| ebpf_exporter | — | eBPF map의 카운터·히스토그램을 읽어 Prometheus 지표로 변환. 기본 포트 `9435` | [04](lessons/04-prometheus-exporter.md) |
| 설정 | config | `examples/biolatency.yaml` + `biolatency.bpf.o` 한 쌍. 어떤 map을 어떤 지표 이름·라벨로 바꿀지 정의 | [04](lessons/04-prometheus-exporter.md) |
| Decoder | — | map 키(숫자)를 사람이 읽는 라벨로 바꿈. 예: 장치 번호 → `vda`, 커널 주소 → 함수 이름 | [04](lessons/04-prometheus-exporter.md) |
| Counter | — | 계속 증가하는 값. `rate()`로 초당 값으로 바꿔 봄 | [04](lessons/04-prometheus-exporter.md) |
| Histogram | — | `_bucket{le="..."}` 구간별 누적 개수. `histogram_quantile()`로 p50·p99 계산 | [04](lessons/04-prometheus-exporter.md) |
| Scrape | — | Prometheus가 주기적으로 `/metrics`를 가져가는 것 | [04](lessons/04-prometheus-exporter.md) |
