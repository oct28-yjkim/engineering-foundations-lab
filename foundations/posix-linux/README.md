# POSIX·Linux 운영체제 — 셸에서 서비스 장애까지

<!-- reading:start -->

<a id="read"></a>

## Ubuntu 이름이 같은데 커널이 다른 이유는?

**Can two Ubuntu systems run different kernels?**

**해설 / Reading**　입문 / Intro

두 터미널 모두 Ubuntu 24.04라고 나옵니다. 한쪽이 컨테이너라면 배포판 이름은 그 안에 설치된 프로그램을, 커널은 바깥 호스트의 실행 환경을 설명합니다.

Both shells report Ubuntu 24.04. In a container, the distribution describes the installed tools. The running kernel comes from the host.

같은 이미지로 시작해도 호스트가 바뀌면 커널 기능이 달라질 수 있습니다. 장애 기록에는 배포판과 실행 중인 커널 버전을 함께 남기세요.

The same image can see different kernel features on another host. Record both the distribution and the running kernel version.

<a id="practice"></a>

**선택 과제 / Optional exercise**　기초 / Basic

서비스 시작 실패를 실행 파일과 권한 기록으로 구별한다.

Use the logs to tell a missing file from a permissions problem.

[과제 자료 / Exercise material](lessons/07-incident-lab.md) · [원리 더 읽기 / Further reading](lessons/00-interfaces.md)

<!-- reading:end -->

---

[전체 학습 지도](../../STUDY_GUIDE.md) · [운영체제](../operating-systems/README.md) · [다음 과정 NUMA](../numa/README.md)

리눅스에서 실행 중인 프로그램 하나를 골라 **어떤 프로세스가 어떤 파일을 열고, 어디서 자원을 쓰며, 어느 주소에서 요청을 받는지** 증거로 확인하는 8주 실습 과정입니다. 파일과 프로세스를 다루는 POSIX 인터페이스에서 시작하고, 같은 동작을 Linux 커널과 Ubuntu 서버에서 관찰합니다.

| 계층 | 여기서 배우는 것 |
| --- | --- |
| POSIX | `sh`의 인용·리다이렉션·종료 상태와 C 인터페이스 `open`·`read`·`dup`·`fork`·`exec`·`waitpid` |
| Linux | `/proc`·`/sys`, 시스템 호출 추적, 가상 메모리와 페이지, 소켓, cgroup v2 |
| Ubuntu 운영 | `apt`·`dpkg`, 부팅과 PID 1, systemd 유닛과 journal, 설정·권한·서비스 복구 |

POSIX.1-2024를 명세 참고 기준으로 삼습니다. C 예제는 공통으로 쓸 수 있는 인터페이스를 골라 `_POSIX_C_SOURCE=200809L`로 빌드합니다. POSIX 명세에서 읽은 보장과 현재 Linux·glibc에서 관찰한 동작은 실험 기록에 각각 적습니다. [POSIX 표준](https://pubs.opengroup.org/onlinepubs/9799919799/) · [Linux 매뉴얼](https://man7.org/linux/man-pages/)

## 시작하기

기본 환경은 **Ubuntu Server 24.04 LTS VM 1대**입니다. [환경 준비](environment.md)에서 VM을 만들고 [00 강의](lessons/00-interfaces.md)부터 시작합니다. Windows에서 미리 시작하려면 WSL2의 Ubuntu 24.04에서 일반 사용자 실습을 진행할 수 있습니다. 셸에 익숙하지 않아도 01에서 시작할 수 있고, C 코드는 제공된 예제로 읽고 실행합니다.

| 주 | 강의 | 직접 남길 증거 |
| --- | --- | --- |
| 1 | [00. OS 계층과 부팅](lessons/00-interfaces.md) | 배포판·커널·PID 1·루트 마운트 조사 기록 |
| 2 | [01. POSIX 셸과 권한](lessons/01-shell-permissions.md) | 공백 있는 경로의 정확한 전달, stdout/stderr, 디렉터리 탐색 권한 복구 |
| 3 | [02. 파일과 디스크립터](lessons/02-file-descriptors.md) | 하드 링크 inode·링크 수, 삭제 후 열린 파일 읽기, `dup` 공유 오프셋 |
| 4 | [03. 프로세스·파이프·시그널](lessons/03-processes.md) | 파이프의 실제 바이트, 종료 상태, SIGTERM 전후 관찰 |
| 5 | [04. 가상 메모리와 자원](lessons/04-memory-resources.md) | 메모리 접근 전후 RSS·minor fault, 자원 제한 읽기 |
| 6 | [05. 소켓과 로컬 HTTP](lessons/05-sockets.md) | 리스닝 주소·PID·정상 본문, 404와 TCP 연결 거부의 차이 |
| 7 | [06. systemd와 서비스 운영](lessons/06-systemd.md) | 실행 사용자·MainPID·journal·재시작 후 응답, VM의 cgroup 설정 |
| 8 | [07. 종합 장애 실습](lessons/07-incident-lab.md) | 설정 파일 누락과 읽기 권한 실패를 각각 진단하고 같은 응답으로 복구 |

주당 4~6시간을 제안합니다. 강의와 기본 실습에 2~3시간, 매뉴얼 읽기·재현·기록에 2~3시간을 배정합니다. VM 설치 직후에는 00을, 셸을 처음 쓰는 경우에는 01과 02를 먼저 반복하세요.

## 완료 기준

1. 프로그램의 파일 디스크립터·프로세스·리스닝 소켓을 대응시키고, POSIX 인터페이스와 관측에 쓴 Linux 기능을 설명합니다.
2. HTTP 정상 응답, 상태 코드, 프로세스, 리스닝 주소를 같은 실행에서 기록합니다.
3. 설정 파일 누락과 권한 부족을 분리합니다. 각 사건마다 경쟁 가설, 결정적 증거, 한 가지 조치, 조치 후 같은 검사 결과를 남깁니다. [사건 기록 양식](../templates/incident-report.md)

[용어 사전](glossary.md) · [실습 실행과 검증 기록](labs/README.md) · [기본 LAB 규격](../lab-contract.md)

## 다음 과정

- [Linux 모니터링](../../observability/linux-monitoring/README.md)에서 같은 주문이 늦어지는 두 상황을 재현하고 CPU 시간·메모리·입출력·소켓 기록을 비교합니다.
- [eBPF](../../observability/ebpf/README.md)에서 `strace`와 `/proc`로 익힌 관측을 커널 이벤트·지연 측정까지 확장합니다.
- [서비스 네트워킹](../../service-network/README.md)에서 TCP 리스너와 HTTP 응답 진단을 프록시와 메시 경로에 적용합니다.
- [OpenStack](../../provisioning/openstack/README.md)에서 개별 VM·네트워크·디스크가 인프라에서 제공되는 과정을 이어서 봅니다.
