# Linux 모니터링 — 느린 주문을 한 대의 서버에서 따라가기

[전체 지도](../../STUDY_GUIDE.md) › [관측](../README.md) › Linux 모니터링

주문 내역을 여는 데 두 번 모두 120밀리초가 걸렸습니다. 첫 번째 요청에서 프로그램은 약 120밀리초 동안 계산했습니다. 두 번째에 CPU를 쓴 시간은 1밀리초도 되지 않았습니다. **두 번째 요청은 어디서 시간을 보냈을까요?**

[첫 조회 기록 두 줄 읽기](lessons/00-first-request.md) · [실습 준비](#실습-준비) · [용어 사전](glossary.md) · [실측 기록](labs/validation.md)

설치 없이 읽으려면 첫 글의 숫자를 비교한 뒤 [두 사건의 진단 문제](lessons/07-drill.md)를 풀어 보세요. 직접 실행할 때는 한 대의 Linux에서 주문 세 건을 조회합니다. 합계가 18,000원인지 먼저 확인한 뒤 계산, 메모리, 파일, 통신 순서로 관측 범위를 넓혀 갑니다.

## 학습 순서

한 번에 두 강씩 네 번, 읽기와 실습을 합해 약 3시간을 잡습니다. 각 강의는 독립적으로 시작할 수 있습니다.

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

## 실습 준비

**비용은 로컬 기준 0원**입니다. 개인용 Linux나 Windows의 WSL2 Ubuntu 터미널에서 진행합니다. Bash에서 실행하며 관리자 권한, Docker, 클라우드 계정이 필요 없습니다. 컴퓨터에 따라 없는 항목은 아래 대체 방법을 사용하세요.

| 준비물 | 용도와 대체 방법 |
| --- | --- |
| Bash, Python 3.9 이상, `awk`·`grep`·기본 명령 | 주문 실험은 Python 표준 라이브러리만 사용합니다. [실습 코드](labs/orders.py)는 직접 열어 볼 수 있습니다. |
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

### 실습이 사용하는 자원

- [환경 함수](labs/env.sh)가 명령을 불러옵니다. 주문 조회는 `127.0.0.1`의 자동 배정 포트만 쓰고 요청이 끝나면 닫습니다. 외부 서버로 요청을 보내지 않습니다.
- 01강은 한 프로세스에서 짧게 계산합니다. 02강은 8MiB 버퍼 하나, 03강은 `/tmp`에 256KiB 임시 파일 하나를 사용합니다. 인터프리터 실행 공간이 별도로 필요합니다. 운영 서버에서 실험할 필요가 없습니다.
- 실습이 끝나면 `lab_down`으로 종료 안내를 확인합니다. 명령마다 자원을 직접 정리하므로 상주 서버가 없습니다. 셸을 닫으면 불러온 함수도 사라집니다.

## 결과를 남기는 방법

시각과 환경을 적고, 각 강의에서 **직접 본 수치 한 개와 그 수치만으로는 모르는 사실 한 개**를 남깁니다. 마지막에는 [07강 기록표](lessons/07-drill.md)에 두 사건의 전후 값을 적고 답을 펼쳐 대조하세요.

| 다음에 궁금한 점 | 이어서 볼 곳 |
| --- | --- |
| 파일·프로세스·서비스는 Linux 내부에서 어떻게 동작하나요? | [POSIX·Linux 운영체제](../../foundations/posix-linux/README.md) → [systemd와 서비스 로그](../../foundations/posix-linux/lessons/06-systemd.md) |
| 한 대에서 본 수치를 모든 서버에서 계속 모으려면? | [온프레미스 모니터링 00](../onprem-monitoring/lessons/00-overview.md) → [Prometheus와 node_exporter](../onprem-monitoring/lessons/01-prometheus-node-exporter.md) |
| 짧게 끝난 프로세스나 대기 시간을 더 자세히 보려면? | [eBPF 환경 준비](../ebpf/environment.md) → [커널 관측 도구](../ebpf/lessons/02-bcc-tools.md) |
| 느린 요청이 어느 서비스에 머물렀는지 보려면? | [요청 경로](../../service-network/basics/00-request-path.md) → [분산 트레이스](../onprem-monitoring/lessons/06-traces-otel-tempo.md) |

[00 첫 조회부터 시작하기](lessons/00-first-request.md)
