# 00. OS 계층과 부팅 — Linux와 Ubuntu를 구분하기

[학습 순서](../README.md) · [용어 사전](../glossary.md) · [01 셸과 권한 →](01-shell-permissions.md)

한 서버에서 Ubuntu 버전과 Linux 버전이 다르게 나옵니다. Ubuntu는 운영체제에 필요한 도구를 모은 배포판이고, Linux는 그 안에서 CPU와 메모리 같은 자원을 관리하는 커널입니다.

[Ubuntu 설치 문서](https://ubuntu.com/server/docs/tutorial/basic-installation/) · [syscall(2)](https://man7.org/linux/man-pages/man2/syscall.2.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| POSIX | 연결 규격 | 여러 운영체제에서 같은 방식으로 쓸 수 있도록 셸과 명령, C 함수의 동작을 정한 표준 |
| Linux 커널 | 자원 관리자 | 프로그램을 실행하고 메모리와 장치, 파일에 대한 접근을 관리하는 운영체제의 핵심 부분 |
| Ubuntu | 작업 환경 | Linux 커널에 기본 프로그램과 설치 도구, 패키지 저장소를 더한 배포판 |
| PID 1 | 첫 관리자 | 해당 PID 네임스페이스의 첫 프로세스. 기본 Ubuntu Server에서는 systemd |

## 2. 구조

**그림 0-1. 물리 구조: 개발 PC와 Ubuntu VM**

```mermaid
flowchart LR
    Host["개발 PC"] --> Hypervisor["하이퍼바이저"]
    Hypervisor --> VM["Ubuntu VM"]
    VM --> Disk["가상 디스크"]
```

**그림 0-2. 논리 구조: 명세, 프로그램과 실행 계층**

```mermaid
flowchart TB
    Standard["POSIX 명세"] -. 인터페이스 정의 .-> Library["셸 도구와 libc"]
    App["프로그램"] --> Library
    Library --> Kernel["Linux 커널"]
    Kernel --> Device["가상 장치"]
```

## 3. 동작 흐름

**그림 0-3. 동작 흐름: UEFI 부팅 후 사용자 프로그램 실행**

```mermaid
sequenceDiagram
    participant U as UEFI
    participant B as 부트로더
    participant K as Linux 커널
    participant I as systemd
    U->>B: 부팅 항목 선택
    B->>K: 커널과 initramfs 로드
    K->>I: 초기화 후 게스트의 PID 1 실행
    I->>I: 시스템 유닛 시작
```

초기 루트 환경에서 실제 루트 파일시스템을 찾는 과정은 설치 구성에 따라 달라집니다. 사용자가 로그인한 뒤 실행한 명령부터는 셸이 프로그램을 고르고, 프로그램은 필요할 때 라이브러리와 커널 인터페이스를 사용합니다.

## 4. 기능 한눈에

| 질문 | 명령 | 확인할 필드 |
| --- | --- | --- |
| 어느 배포판인가? | `cat /etc/os-release` | `ID`, `VERSION_ID` |
| 어느 커널이 실행 중인가? | `uname -sr` | 커널 이름과 릴리스 |
| 누가 PID 1인가? | `ps -p 1 -o pid,comm` | PID와 명령 이름 |
| 루트는 어디에 마운트됐나? | `findmnt /` | 소스, 대상, 파일시스템 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　커널과 배포판의 버전 출처 → 실행 중인 커널과 설치된 사용자 환경

1. **Skydive에 요청** “이 실습에서 ‘커널과 배포판의 버전 출처’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요.
3. **결과 확인** **실행 중인 커널과 설치된 사용자 환경**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** uname -r과 VERSION&#95;ID는 각각 어떤 층의 버전을 보여 주는가?

실행기 계획 · 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../preparation.md#skydive)

</details>

저장소 루트의 Bash에서 강의 명령을 실행합니다. 도구 준비는 [환경 안내](../environment.md)를 따릅니다.

```bash
(
    set -e
    . /etc/os-release
    printf 'userland=%s %s\n' "$ID" "$VERSION_ID"
    printf 'kernel=%s\n' "$(uname -sr)"
    ps -p 1 -o pid,comm
    getconf _POSIX_VERSION
    findmnt -n -o SOURCE,TARGET,FSTYPE /
    test "$(uname -s)" = Linux
    test "$(findmnt -n -o TARGET /)" = /
)
```

결과를 사용자 영역, 커널, 초기화, 마운트 네 줄로 기록합니다. `getconf _POSIX_VERSION`은 구현이 노출한 수치입니다. 강의에 인용한 문서 판본과 함께 적고, 해당 수치만으로 개별 기능의 이식성이나 공식 인증 여부를 판정하지 않습니다.

기본 VM에서는 아래 명령으로 현재 부팅의 시작 기록을 살펴봅니다. journal 출력이 비었다면 해당 계정의 로그 권한부터 확인합니다.

<!-- lab: skip reason="Ubuntu Server VM의 현재 부팅 기록 수동 관측" -->
```bash
systemd-analyze time
journalctl -b --no-pager -n 12
findmnt -n -o SOURCE,FSTYPE /boot/efi
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 같은 Ubuntu 버전에서 커널 릴리스가 다를 수 있음 | point release, HWE, WSL 커널 정책 | `os-release`와 `uname`을 함께 기록 |
| 부팅 시간과 마운트 유형의 값이 환경마다 다름 | 하이퍼바이저, 설치 선택과 파일시스템 차이 | 동일 VM 기준선과 비교 |

## 7. 문제 해결

| 증상 | 확인 | 다음 행동 |
| --- | --- | --- |
| `uname`에 `microsoft`가 표시됨 | 커널 문자열과 배포판을 함께 확인 | 부팅 단계는 Ubuntu Server VM에서 다시 관찰 |
| `systemd-analyze`가 버스 연결 실패 | `ps -p 1` 및 현재 로그인 세션 확인 | VM 콘솔로 일반 사용자 로그인 |

## 확인 문제

1. `uname -r`과 `VERSION_ID`는 각각 어떤 층의 버전을 보여 주는가?
2. POSIX의 `open()`과 Linux의 `/proc`을 같은 방식으로 이식할 수 있는가?
3. 부팅 시간을 두 환경에서 비교하려면 무엇을 기록해야 하는가?

<details>
<summary>해설</summary>

1. 현재 커널과 배포판 사용자 영역의 버전이다.
2. `open()`은 POSIX가 정의한 C 인터페이스다. `/proc`의 구조는 Linux 문서와 실제 환경에서 확인한다.
3. OS·커널·가상화·자원·측정 위치와 각 부팅 기록을 함께 남긴다.

</details>
