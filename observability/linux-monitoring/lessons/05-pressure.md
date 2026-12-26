# 05. 서버에 여유가 있는데 왜 우리 앱만 멈출까요?

← [04 TCP와 응답 시간](04-network.md) · [Linux 모니터링](../README.md) · [06 로그와 시계열](06-timeline.md) →

서버 전체 CPU 사용률은 25%인데 주문 앱은 자꾸 멈춥니다. 앱이 속한 그룹에 100ms마다 CPU 시간 50ms만 배정했다면 어떨까요? 한 작업이 그 시간을 먼저 써 버리면 서버의 다른 CPU가 쉬고 있어도 다음 주기까지 기다릴 수 있습니다.

[용어 사전](../glossary.md) · [커널의 cgroup v2 설명](https://docs.kernel.org/admin-guide/cgroup-v2.html) · [커널의 PSI 설명](https://docs.kernel.org/accounting/psi.html)

이 강의를 마치면 다음 두 가지를 할 수 있습니다.

- 호스트 전체와 내가 속한 자원 그룹의 측정 범위를 구분합니다.
- 두 번의 기록에서 CPU 제한 횟수와 자원 대기 시간의 증가분을 구합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 제어 그룹(cgroup) | 부서별 예산 | 프로세스를 묶어 자원 사용량을 집계하거나 제한하는 커널 기능 |
| CPU 제한(throttling) | 이번 회차 예산 소진 | 배정받은 실행 시간을 다 써서 다음 배정까지 실행이 제한되는 현상 |
| 자원 압박(PSI) | 일하고 싶지만 멈춰 있는 시간 | 측정 대상 작업이 CPU나 메모리, 입출력을 기다리느라 진행하지 못한 시간의 비율 |
| OOM | 공간 부족으로 작업 중단 | 메모리를 더 확보하기 어려운 상황. 커널이 프로세스를 종료할 수 있음 |

## 2. 구조

**그림 05-1. 물리 구조: 서버 전체와 그룹별 관찰 위치**

```mermaid
flowchart TB
    subgraph L["Linux"]
    H["호스트 통계<br/>/proc/pressure"]
    subgraph G["주문 그룹"]
    P["주문 프로세스"] -->|"CPU 사용"| C["그룹별 집계<br/>cpu.stat"]
    P -->|"메모리 사용"| M["그룹별 집계<br/>memory.events"]
    end
    P -.->|"대기 시간 반영"| H
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class P proc
    class C,M,H store
```

**그림 05-2. 논리 구조: 제한 설정과 실제 영향의 차이**

```mermaid
flowchart LR
    A["cpu.max"] -->|"배정량 계산"| B["가능한 실행량"]
    C["cpu.stat 두 표본"] -->|"제한 증가 확인"| D["실제로 제한됐나"]
    B -->|"시각 대조"| E["요청 지연과 비교"]
    D -->|"압박과 대조"| E
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class B,D,E proc
    class A,C store
```

## 3. 동작 흐름

**그림 05-3. 동작 흐름: 설정은 한 번, 누적량은 두 번**

```mermaid
sequenceDiagram
    autonumber
    participant B as Bash
    participant G as 그룹 통계
    participant P as 압박 통계
    B->>G: 경로와 제한 설정 확인
    B->>G: 첫 누적값 읽기
    B->>P: 첫 total 읽기
    Note over B: 같은 범위를 유지하고 대기
    B->>G: 두 번째 누적값 읽기
    B->>P: 두 번째 total 읽기
```

그룹 경로를 먼저 맞춥니다. `cpu.max`가 `50000 100000`이면 단위는 마이크로초(µs)이고 한 주기당 평균 CPU 0.5개 분량입니다. `max 100000`이면 이 그룹 자체의 할당량 제한은 없습니다. 상위 그룹에서 제한할 수 있으니 이 한 줄로 모든 제한을 배제하지는 않습니다.

## 4. 기능 한눈에

| 질문 | 도구 또는 명령 | 읽을 값 |
| --- | --- | --- |
| CPU가 실제로 제한됐나요? | `cpu.stat` | `nr_periods`와 `nr_throttled`의 같은 구간 증가분 |
| 메모리 한도는요? | `memory.current`와 `memory.max` | 현재 사용량과 상한(바이트), `max`는 이 단계의 상한 없음 |
| 메모리 사건이 있었나요? | `memory.events` | `high`·`max`·`oom`·`oom_kill` 누적 횟수. 기본적으로 하위 그룹 포함 |
| 얼마나 멈췄나요? | `cpu.pressure` 또는 `/proc/pressure/cpu` | `some`은 하나 이상 지체된 시간. `avg10` 등은 백분율, `total`은 누적 µs |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　앱과 호스트의 자원 한도 → 사용량과 실행이 제한된 시간

1. **Skydive에 요청** “이 실습에서 ‘앱과 호스트의 자원 한도’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 5-1. 내 셸이 속한 범위 찾기’입니다.
3. **결과 확인** **사용량과 실행이 제한된 시간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 200000 100000은 CPU 몇 개 분량인가요?

실행기 계획 · 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 5-1. 내 셸이 속한 범위 찾기

권한을 바꾸거나 새 제한을 걸지 않습니다. 일반적인 cgroup v2 마운트에서만 현재 Bash 그룹을 확인합니다. 다른 환경에서는 경로를 추측하지 않고 다음 표로 넘어갑니다.

```bash
group=$(awk -F: '$1 == "0" {print $3}' /proc/$$/cgroup)
base=/sys/fs/cgroup
dir=""
if [[ -r "$base/cgroup.controllers" && "$group" == /* && "$group" != *..* ]] &&
   [[ -r "$base$group/cgroup.procs" ]] && grep -qx "$$" "$base$group/cgroup.procs"; then
    dir="$base$group"
    for name in cpu.max memory.max memory.current; do
        if [[ -r "$dir/$name" ]]; then echo "$name $(<"$dir/$name")"; fi
    done
else
    echo '현재 셸의 v2 경로 확인 불가. 아래 연습 기록을 사용하세요.'
fi
```

그룹이 같다는 확인 없이 이 결과를 주문 서비스에 적용할 수 없습니다. 운영 실습에서는 대상 PID의 `/proc/PID/cgroup`과 마운트 범위부터 확인합니다. [systemd와 서비스 운영](../../../foundations/posix-linux/lessons/06-systemd.md)에서 실제 서비스의 실행 주체를 찾아볼 수 있습니다.

### LAB 5-2. 한 번 읽은 값에서 멈추지 않기

같은 터미널에서 이어갑니다. 지원하지 않는 항목은 출력에서 빠집니다. 호스트 통계와 그룹 통계의 파일 이름을 먼저 구분하세요.

```bash
for round in 1 2; do
    date -u +%FT%TZ
    for f in /proc/pressure/{cpu,memory,io}; do
        if [[ -r "$f" ]]; then echo "$f"; cat "$f"; fi
    done
    if [[ -n "$dir" ]]; then
        for name in cpu.stat cpu.pressure memory.events; do
            if [[ -r "$dir/$name" ]]; then echo "$name"; cat "$dir/$name"; fi
        done
    fi
    if [[ "$round" == 1 ]]; then sleep 1; fi
done
```

시각만 두 줄 보일 수도 있습니다. **측정 불가**로 적고 다음 가상 기록을 읽습니다. 같은 그룹에서 정확히 10초 간격으로 관찰했다고 가정합니다.

| 비교 항목 | 시작 | 끝 |
| --- | --- | --- |
| nr_periods | 500 | 600 |
| nr_throttled | 10 | 40 |
| cpu.pressure의 some total(µs) | 1,000,000 | 1,500,000 |
| oom_kill | 2 | 2 |

제한 횟수는 30회 늘었고 주기 수는 100 늘었습니다. **주기 수 대비 30%**입니다. 한편 적어도 한 작업이 CPU를 기다린 시간은 500,000µs, 즉 0.5초이므로 관찰한 10초의 **5%**입니다. 두 비율의 분모가 다릅니다. CPU 경쟁도 대기를 만들 수 있어 0.5초 전부를 제한 탓으로 돌릴 수 없습니다. `oom_kill`은 2로 그대로여서 이 구간에 새 종료 사건이 잡히지 않았습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| v1·혼합 마운트·WSL2 | 파일 구성이 다를 수 있음 | 없는 파일은 미관측으로 표시 |
| 그룹의 재생성 | 이전 누적값과 비교 불가 | 그룹 수명과 카운터 감소 확인 |
| 1초 대기 | 출력 시간도 경과함 | 정밀 계산에는 실제 경과 시간 사용 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `cpu.max`가 보이지 않음 | 루트 그룹이거나 컨트롤러가 없음 | `cat /proc/$$/cgroup` 확인 |
| PSI 파일이 없음 | 커널 설정이나 마운트 범위 문제 | `ls /proc/pressure` 확인 후 표 사용 |
| `nr_periods` 증가량 0 | 나눌 분모 없음 | 비율을 비워 두고 더 긴 구간 비교 |

## 확인 문제

1. `200000 100000`은 CPU 몇 개 분량인가요?
2. `oom_kill=2`면 지금 두 건이 발생했나요?
3. 호스트의 `some`이 5%면 주문 하나가 5% 기다렸나요?

<details markdown="1">
<summary>답과 해설</summary>

1. 평균 두 개 분량입니다. 특정 코어 두 개를 전용으로 준다는 뜻은 아닙니다.
2. 누적량입니다. 예시 구간의 증가분은 0입니다.
3. 호스트 내 일부 작업이 지체된 시간입니다. 개별 요청에는 별도 기록이 필요합니다.

</details>

기록 사이에 빈 구간이 생길 때의 계산법을 살펴봅니다. [06 로그와 시계열](06-timeline.md) →
