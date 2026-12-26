# 01. CPU가 한가한데도 계산이 밀릴까요?

← [00 첫 요청](00-first-request.md) · [Linux 모니터링](../README.md) · [02 메모리와 스왑](02-memory.md) →

CPU가 8개인 서버에서 한 작업이 1초 내내 CPU 하나를 쓰고 나머지는 쉬었다고 가정합니다. 서버 전체로는 12.5%입니다. 주문 하나의 합계를 그 작업만 계산한다면 다른 일곱 개가 쉬어도 답은 빨리 오지 않습니다. 먼저 서버 전체를 보고, 그다음 한 프로세스를 보겠습니다.

[용어 사전](../glossary.md) · [vmstat](https://man7.org/linux/man-pages/man8/vmstat.8.html) · [ps](https://man7.org/linux/man-pages/man1/ps.1.html) · [부하 평균](https://man7.org/linux/man-pages/man5/proc_loadavg.5.html)

이 강의를 마치면 다음 두 가지를 할 수 있습니다.

- 부하 평균, 실행 가능한 작업 수, CPU 사용 시간의 차이를 설명합니다.
- 같은 입력에서 프로세스의 CPU 시간이 늘었는지 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 프로세스와 PID | 일하는 사람과 사번 | 실행 중인 프로그램과 그 번호. 끝나면 번호를 다시 쓸 수 있음 |
| 실행 큐(run queue) | 계산대 앞 줄 | CPU를 배정받아 실행할 준비가 된 작업들을 관리하는 대기열 |
| 부하 평균(load average) | 일이 얼마나 쌓였나 | 실행 중이거나 실행 가능한 작업과 중단 불가 대기 상태의 작업을 반영한 지수 가중 평균 |
| 상태(state) | 일하는 중·기다리는 중 | `R` 실행 중 또는 실행 가능, `S` 깨울 수 있는 수면, `D` 중단 불가 대기 |

## 2. 구조

**그림 01-1. 물리 구조: 커널이 집계하고 터미널이 읽는 값**

```mermaid
flowchart TB
    subgraph L["Linux"]
    P["프로세스"] -->|"실행 요청"| K["커널 스케줄러"]
    K -->|"배정"| C["논리 CPU 여러 개"]
    K -->|"통계 제공"| F["/proc"]
    F -->|"조회 결과"| V["vmstat · ps · top"]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class P,V proc
    class F store
    class K,C ctrl
```

**그림 01-2. 논리 구조: 부하가 올랐을 때의 두 갈래**

```mermaid
flowchart LR
    L["부하 평균 상승"] -->|"r과 CPU 확인"| R["실행 수요"]
    L -->|"b와 상태 D 확인"| D["막힌 작업"]
    R -->|"PID별 시간 비교"| P["계산 또는 차례 대기"]
    D -->|"장치와 대조"| I["입출력 대기 후보"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class R,D,P,I proc
    class L ctrl
```

## 3. 동작 흐름

**그림 01-3. 동작 흐름: 순간값과 구간값이 섞이는 순간**

```mermaid
sequenceDiagram
    autonumber
    participant V as vmstat
    participant K as 커널
    V->>K: 첫 통계 읽기
    K-->>V: 현재 작업 수와 부팅 후 누적 시간
    Note over V: 1초 대기
    V->>K: 다시 읽기
    K-->>V: 새 작업 수와 누적 시간
    Note over V: 시간 차이로 구간 비율 계산
```

`vmstat 1 3`의 첫 줄에서 CPU 비율은 부팅 이후 평균입니다. 뒤 두 줄의 비율은 각각 직전 1초를 반영합니다. 같은 줄의 작업 수와 메모리는 읽는 순간의 값입니다. 그래서 잠깐 바빴다가 쉰 작업은 `r`에 안 잡힐 수도 있습니다.

## 4. 기능 한눈에

| 질문 | 도구 또는 명령 | 읽을 값 |
| --- | --- | --- |
| 전체가 바쁜가요? | `vmstat 1 3` | `us` 사용자, `sy` 커널, `id` 유휴, `wa` I/O 대기, `st` 가상 CPU를 빼앗긴 시간 비율 |
| 줄이 길어졌나요? | `nproc`, `vmstat` | `r` 실행 중·실행 가능 수와 `b` I/O 완료 대기 수 |
| 누가 일하나요? | `ps -p PID -o pid,stat,pcpu,comm` | `%CPU`는 프로세스가 시작된 이래의 평균 |
| 최근 1초는요? | `top -b -d 1 -n 2 -p PID` | 두 번째 화면의 해당 PID 행. `pidstat -u -p PID 1 3`도 가능 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　코어별 작업 배치 → 전체 평균과 실행 대기 시간

1. **Skydive에 요청** “이 실습에서 ‘코어별 작업 배치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 1-1. 터미널도 프로세스입니다’입니다.
3. **결과 확인** **전체 평균과 실행 대기 시간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 논리 CPU 4개에서 하나가 1초 내내 일하면 전체 비율은요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 1-1. 터미널도 프로세스입니다

Bash에서 `$$`는 지금 셸의 PID입니다. 아래 명령은 다른 사용자의 작업 목록을 출력하지 않습니다. `ps`가 동작하는 동안 셸은 대개 그 결과를 기다립니다.

```bash
nproc
cat /proc/loadavg
LC_ALL=C vmstat 1 3
ps -p $$ -o pid,stat,pcpu,comm
LC_ALL=C top -b -d 1 -n 2 -p $$
```

`STAT`이 `Ss+`라면 첫 글자 `S`부터 읽습니다. `top` 위쪽의 CPU 행은 시스템 전체이고 맨 아래의 Bash 행만 지정한 프로세스입니다. `r`이 CPU 수보다 계속 크고 `id`가 거의 없다면 실행 경쟁을 의심합니다. `id`가 큰데 `b`가 늘면 [디스크](03-storage.md) 쪽 증거도 찾습니다.

### LAB 1-2. 같은 합계를 여러 번 계산하면

A는 한 번 답하기 전에 약 120ms 동안 같은 합계를 반복 계산합니다. 시간을 잴 때는 방금 본 셸과 실제로 계산하는 Python을 구분하세요.

```bash
source observability/linux-monitoring/labs/env.sh
orders_lab normal
orders_lab A
```

<!-- lab: expect -->
```text
normal
A
```

실행 기록의 한 예에서 A는 응답 120.117ms, CPU 120.108ms였습니다. 이 단일 스레드가 응답 구간의 대부분을 실행에 쓴 셈입니다. 여기서 알 수 있는 것은 **요청 하나가 계산에 쓴 시간**입니다. 서버 전체에 실행 대기가 있었는지는 `r`과 다른 프로세스의 기록을 더 봐야 합니다.

직접 계산해 보세요. CPU 8개 중 하나가 120ms 일했다면 1초 전체 용량 8,000ms의 **1.5%**입니다. 1초 평균에서 작은 변화로 보여도 요청 하나에는 길 수 있습니다.

### LAB 1-3. 방금 시작한 프로세스 따라가기

120ms 만에 끝나는 계산은 직접 PID를 찾아 입력할 때쯤 이미 사라집니다. 이번에는 같은 합계를 20ms 동안 반복 계산하고 80ms 쉬는 일을 30번만 시킵니다. 한 CPU를 기준으로 대략 몇 퍼센트를 쓸까요?

```bash
python3 -c '
import time
for _ in range(30):
    end = time.monotonic() + 0.020
    while time.monotonic() < end:
        sum((3000, 5000, 10000))
    time.sleep(0.080)
' &
worker=$!
if command -v pidstat >/dev/null; then
    LC_ALL=C pidstat -u -p "$worker" 1 2
else
    LC_ALL=C top -b -d 1 -n 3 -p "$worker"
fi
observed=$?
wait "$worker" && test "$observed" -eq 0
```

`&`로 뒤에서 실행한 명령의 PID가 `$!`입니다. `wait`는 그 프로세스가 끝날 때까지 기다립니다. 계산은 한 주기 100ms 중 20ms이므로 CPU 하나 기준으로 약 20%를 예상합니다. `pidstat`의 `%CPU` 또는 `top` 두 번째·세 번째 화면에서 `python3` 행을 읽어 보세요. 시작 비용, 실행 경쟁, 도구의 CPU 정규화 방식에 따라 값은 달라집니다. 한 줄의 상태가 `S`여도 구간 전체의 사용률이 0일 필요는 없습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 1·5·15분 평균 | 짧은 일은 희석됨 | 요청 구간의 시간과 함께 보기 |
| 컨테이너 | `nproc`와 호스트 통계의 범위 차이 | [05강](05-pressure.md)에서 할당량 확인 |
| 가상 머신의 `wa` | 개별 요청의 대기 시간이 아님 | [커널 설명](https://man7.org/linux/man-pages/man5/proc_stat.5.html)과 장치 통계 대조 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `top`이 한 번에 끝나지 않음 | 대화형으로 실행함 | `q`로 끝내고 `-b -n 2` 사용 |
| 부하 평균이 높고 CPU는 한가함 | 직전 부하의 영향 또는 D 상태 | `vmstat 1 3`의 `b`와 `ps` 상태 대조 |
| A가 `ps`에 없음 | 짧은 프로세스가 이미 종료 | 실습 출력의 `cpu_ms` 확인 |

## 확인 문제

1. 논리 CPU 4개에서 하나가 1초 내내 일하면 전체 비율은요?
2. 부하 평균 3은 CPU 300%인가요?
3. `vmstat` 첫 줄에서 `r`도 부팅 후 평균인가요?

<details markdown="1">
<summary>답과 해설</summary>

1. 나머지가 쉬면 25%입니다.
2. 작업 수를 반영한 값입니다. 중단 불가 대기도 들어갑니다.
3. 그 순간의 작업 수입니다. CPU 비율과 집계 방식이 다릅니다.

</details>

CPU가 충분해 보인다면 메모리를 살펴봅니다. [02 메모리와 스왑](02-memory.md) →
