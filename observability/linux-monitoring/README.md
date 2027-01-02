# Linux 모니터링 — 느린 주문을 한 대의 서버에서 따라가기

[면접에서 지표 해석하기 / Senior Linux interview practice](../../job-interview/systems/linux/README.md)

<!-- reading:start -->

<a id="read"></a>

## CPU가 한가한데 왜 주문은 느릴까?

**Why is the order slow when the CPU is idle?**

**해설 / Reading**　입문 / Intro

주문 처리에 1초가 걸렸지만 계산은 40밀리초뿐입니다. 남은 960밀리초를 전부 CPU 문제라고 보면 더 빠른 장비를 사도 원인을 놓칩니다.

An order takes one second but uses only 40 ms of CPU time. A faster processor may barely affect the other 960 ms.

단일 스레드라면 실행 대기, 디스크, 네트워크 중 어디에서 시간을 썼는지 같은 요청의 시각으로 맞춰 보세요.

For a single thread, line up scheduling, disk and network events for that request. Identify the wait before tuning.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

요청 한 건을 계산 시간과 기다린 시간으로 나눠 원인 가설을 고친다.

Split one request into processing and waiting time. Revise your diagnosis.

[과제 자료 / Exercise material](lessons/07-drill.md) · [원리 더 읽기 / Further reading](lessons/00-first-request.md)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [관측](../README.md) › Linux 모니터링

주문 내역을 여는 데 두 번 모두 120밀리초가 걸렸습니다. 첫 번째 요청에서 프로그램은 약 120밀리초 동안 계산했습니다. 두 번째에 CPU를 쓴 시간은 1밀리초도 되지 않았습니다. **두 번째 요청은 어디서 시간을 보냈을까요?**

[첫 조회 기록 두 줄 읽기](lessons/00-first-request.md) · [Brendan Gregg의 Systems Performance 심화](#systems-performance) · [실습 준비](#실습-준비) · [용어 사전](glossary.md) · [실측 기록](labs/validation.md)

설치 없이 읽으려면 첫 글의 숫자를 비교한 뒤 [두 사건의 진단 문제](lessons/07-drill.md)를 풀어 보세요. 직접 실행할 때는 한 대의 Linux에서 주문 세 건을 조회합니다. 합계가 18,000원인지 먼저 확인한 뒤 계산, 메모리, 파일, 통신 순서로 관측 범위를 넓혀 갑니다.

## 학습 순서

기초 8강은 약 3시간, 심화 8강은 약 3시간입니다. 처음이라면 한 번에 두 강씩 읽어 보세요. 이미 CPU·메모리·디스크 지표를 읽을 수 있다면 [08강의 USE 방법](lessons/08-use.md)부터 시작할 수 있습니다.

| 회차 | 질문 | 직접 확인할 것 | 예상 시간 |
| --- | --- | --- | --- |
| 1 | [00. 주문은 세 건인데 왜 답이 늦을까요?](lessons/00-first-request.md) | 시각과 입력을 적고 정상 응답의 중앙값 구하기 | 15분 |
| 1 | [01. CPU가 한가한데도 계산이 밀릴까요?](lessons/01-cpu.md) | `vmstat`·`top`·`pidstat`로 호스트와 한 PID 비교 | 25분 |
| 2 | [02. 빈 메모리가 적으면 위험할까요?](lessons/02-memory.md) | 8MiB를 사용하는 동안 RSS와 가용량 읽기 | 20분 |
| 2 | [03. 공간이 남았는데 왜 저장이 늦을까요?](lessons/03-storage.md) | `df`·`iostat`와 같은 크기의 쓰기 두 번 비교 | 25분 |
| 3 | [04. 연결은 됐는데 왜 답이 안 올까요?](lessons/04-network.md) | `ss`의 두 행과 연결·응답 시간 대조 | 20분 |
| 3 | [05. 서버에 여유가 있는데 왜 우리 앱만 멈출까요?](lessons/05-pressure.md) | cgroup 제한 횟수와 PSI 대기 시간 계산 | 25분 |
| 4 | [06. 그래프가 끊긴 1분에 주문도 멈췄을까요?](lessons/06-timeline.md) | 주문 로그와 수집 실패를 구별하고 PromQL로 연결 | 25분 |
| 4 | [07. 똑같이 느린 두 주문을 어떻게 구별할까요?](lessons/07-drill.md) | 요청 15번으로 두 가설과 회복을 검증하고 세 문장으로 보고 | 25분 |

<a id="systems-performance"></a>

## Brendan Gregg의 Systems Performance 심화

**주문 100건 중 한 건이 120ms나 걸렸는데 p99는 왜 0.109ms일까요?** [13강의 측정 결과](lessons/13-benchmark.md)에서 가장 느린 요청을 찾아보세요. 어떤 도구로 관측할지, 무엇을 분모로 삼을지에 따라 같은 사건을 놓칠 수 있습니다.

[Brendan Gregg](https://www.brendangregg.com/)는 Linux 커널과 클라우드에서 성능 문제를 분석해 온 시스템 성능 엔지니어이자 저자입니다. 그가 제안한 [USE 방법](https://www.brendangregg.com/usemethod.html)으로 자원마다 사용률·포화·오류를 확인하고, [CPU 플레임 그래프](https://www.brendangregg.com/FlameGraphs/cpuflamegraphs.html)로 계산이 집중된 경로를 읽습니다.

함께 읽을 책은 **Brendan Gregg, *Systems Performance: Enterprise and the Cloud*, 2nd Edition**(Addison-Wesley, 2020)입니다. [저자의 책 소개와 정오표](https://www.brendangregg.com/systems-performance-2nd-edition-book.html)와 [출판사의 상세 목차](https://www.informit.com/store/systems-performance-9780136821649)를 기준으로 16개 장을 아래 실습에 연결했습니다. 주문 예제와 연습 기록은 이 과정에서 만든 자료입니다. 책이 없어도 실습할 수 있습니다.

| 책에서 읽을 주제 | 심화 강의 | 직접 남길 결과 |
| --- | --- | --- |
| 1~2장 · 성능 문제 정의와 분석 방법 | [08. USE 방법으로 CPU 병목 찾기](lessons/08-use.md) | 자원별 사용률·포화·오류와 미확인 항목 |
| 3~5장 · 운영체제, 관측 도구, 애플리케이션 | [09. 스레드가 실행한 시간과 기다린 시간](lessons/09-thread.md) | 같은 요청의 경과 시간과 CPU 시간 |
| 6장·13장 · CPU와 perf | [10. CPU 프로파일과 플레임 그래프](lessons/10-profile.md) | 호출 횟수, 자체 표본과 하위 함수 포함 표본의 차이 |
| 7~9장 · 메모리, 파일시스템, 디스크 | [11. 같은 파일을 두 번 읽기](lessons/11-cache.md) | 같은 매핑을 두 번 읽은 뒤 페이지 폴트 증가량 |
| 10~11장 · 네트워크와 클라우드 | [12. 가상 서버의 지연 구분하기](lessons/12-cloud.md) | TCP 왕복 시간, 가상 CPU와 서비스 한도의 관측 범위 |
| 12장 · 벤치마크 설계 | [13. 100회 조회에서 p99와 최댓값 비교](lessons/13-benchmark.md) | 지연 0·1·2건과 해제 후 분포, p99 요청 번호 |
| 14~15장 · Ftrace와 BPF | [14. 깨어난 뒤 실행되기까지](lessons/14-scheduler.md) | 스레드별 조건 대기와 실행 대기 |
| 16장 · 사례 분석 | [15. CPU 한도 변경을 승인할 근거](lessons/15-investigation.md) | 변경 전·후·원복을 비교한 제안서 |

**경로를 하나만 고른다면** 서버가 한가한데 주문이 늦을 때는 [08](lessons/08-use.md) → [12](lessons/12-cloud.md) → [15](lessons/15-investigation.md), 느린 함수나 대기 지점을 찾을 때는 [09](lessons/09-thread.md) → [10](lessons/10-profile.md) → [14](lessons/14-scheduler.md) 순서로 읽어 보세요.

## 실습 준비

**비용은 로컬 기준 0원**입니다. 개인용 Linux나 Windows의 WSL2 Ubuntu 터미널에서 진행합니다. Bash에서 실행하며 관리자 권한, Docker, 클라우드 계정이 필요 없습니다. 컴퓨터에 따라 없는 항목은 아래 대체 방법을 사용하세요.

| 준비물 | 용도와 대체 방법 |
| --- | --- |
| Bash, Python 3.9 이상, `awk`·`grep`·`sed`·기본 명령 | [주문 조회](labs/orders.py)와 [심화 실습](labs/systems.py)은 Python 표준 라이브러리를 사용합니다. |
| Ubuntu의 `procps`와 `iproute2` | `ps`·`top`·`uptime`·`free`·`vmstat` 및 `ss`를 제공합니다. Amazon Linux 2023의 대응 패키지는 `procps-ng`와 `iproute`입니다. |
| 선택 도구 `sysstat` | `pidstat`가 없으면 `top`으로 관찰합니다. `iostat`가 없으면 03강의 장치 기록을 사용합니다. |
| 선택 기능 cgroup v2와 PSI | 설정을 바꿀 필요가 없습니다. 파일이 없는 WSL2 등에서는 05강의 두 시점 기록으로 계산합니다. |

[교재 내려받기와 폴더 이동](../../foundations/preparation.md#강의에-나온-파일은-어디에-있나요)을 따라 저장소 루트로 이동합니다. 이미 받은 교재에는 `observability/linux-monitoring` 폴더가 있는지 먼저 확인하세요. 다음 블록은 그 폴더가 보이는 **저장소 루트**에서 실행합니다.

```bash
source observability/linux-monitoring/labs/env.sh
lab_up
lab_check
```

`OK: Linux 도구 준비 완료`와 `orders=3 total=18000 ok=3/3`이 보이면 준비됐습니다. 새 창을 열면 `source`부터 다시 실행하세요. `FAIL`이 나오면 메시지에 적힌 도구와 위 표를 대조합니다. 정상 확인이 실패하면 부하를 추가하기 전에 원인부터 살펴보세요.

### 심화 실습 시작하기

같은 터미널에서 아래 두 명령을 실행하세요. 첫 명령은 교육용 기록을 계산하고 두 번째는 내 컴퓨터의 주문 응답을 직접 잽니다.

```bash
systems_lab use
systems_lab bench
```

- **직접 측정**하는 항목은 09강의 요청별 시간, 10강의 Python 호출 횟수, 11강의 파일 읽기, 13강의 응답 분포입니다. 11강은 `/tmp`에 344,064바이트의 임시 파일을 만들고 닫습니다.
- **제공된 자료로 분석**하는 항목은 08·12·15강의 [가상 서버 통계](labs/windows.csv), 10강의 예제 CPU 표본, 14강의 [스케줄러 사건](labs/events.csv)입니다. 실제 클라우드나 커널 추적 권한이 필요 없습니다. [검증 기록](labs/validation.md)에서 실행 범위를 확인하세요.

### 실습이 사용하는 자원

- [환경 함수](labs/env.sh)가 명령을 불러옵니다. 주문 조회는 `127.0.0.1`의 자동 배정 포트만 쓰고 요청이 끝나면 닫습니다. 외부 서버로 요청을 보내지 않습니다.
- 01강은 한 프로세스에서 짧게 계산합니다. 02강은 8MiB 버퍼 하나, 03강은 `/tmp`에 256KiB 임시 파일 하나를 사용합니다. 인터프리터 실행 공간이 별도로 필요합니다. 운영 서버에서 실험할 필요가 없습니다.
- 실습이 끝나면 `lab_down`으로 종료 안내를 확인합니다. 명령마다 자원을 직접 정리하므로 상주 서버가 없습니다. 셸을 닫으면 불러온 함수도 사라집니다.

## 결과를 남기는 방법

시각과 환경을 적고, 각 강의에서 **직접 본 수치 한 개와 그 수치만으로는 모르는 사실 한 개**를 남깁니다. 기초를 마치면 [07강 기록표](lessons/07-drill.md)에 두 사건의 전후 값을 적습니다. 심화를 마치면 [15강 제안서](lessons/15-investigation.md)에 성능 목표와 비교 조건, 판단 근거와 다음 실험을 씁니다.

| 다음에 궁금한 점 | 이어서 볼 곳 |
| --- | --- |
| 파일·프로세스·서비스는 Linux 내부에서 어떻게 동작하나요? | [POSIX·Linux 운영체제](../../foundations/posix-linux/README.md) → [systemd와 서비스 로그](../../foundations/posix-linux/lessons/06-systemd.md) |
| 한 주문이 여러 서버를 거치면 어디서 지연을 찾을까요? | [분산 시스템 성능 분석 16강](../distributed-performance/README.md) → [병렬 주문 실습](../distributed-performance/lessons/00-orders.md) |
| 한 대에서 본 수치를 모든 서버에서 계속 모으려면? | [온프레미스 모니터링 00](../onprem-monitoring/lessons/00-overview.md) → [Prometheus와 node_exporter](../onprem-monitoring/lessons/01-prometheus-node-exporter.md) |
| 짧게 끝난 프로세스나 대기 시간을 더 자세히 보려면? | [eBPF 환경 준비](../ebpf/environment.md) → [커널 관측 도구](../ebpf/lessons/02-bcc-tools.md) |
| 느린 요청이 어느 서비스에 머물렀는지 보려면? | [요청 경로](../../service-network/basics/00-request-path.md) → [분산 트레이스](../onprem-monitoring/lessons/06-traces-otel-tempo.md) |

[00 첫 조회부터 시작하기](lessons/00-first-request.md)
