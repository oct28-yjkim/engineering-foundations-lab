# 02. CPU 하나만 바쁜 새벽 — 두 작업이 같은 곳에서 기다릴 때

[← 01 커널 빌드](01-kernel.md) · [12주 학습 순서](../README.md) · [용어 사전](../glossary.md) · [03 메모리 배치 →](03-memory.md)

백업 파일 두 개를 동시에 검증하도록 바꿨습니다. 하나씩 처리할 때와 끝나는 시간이 비슷합니다. CPU가 여덟 개라는데 시스템 사용률은 15% 안팎입니다. 왜 하나 더 시작해도 빨라지지 않을까요?

두 작업이 모두 같은 논리 CPU에서만 실행될 수 있다면 한 작업이 계산할 때 다른 작업은 기다립니다. CPU 하나를 종일 써도 여덟 개의 평균은 12.5%입니다. 오늘은 이 상황을 일부러 만든 다음, 두 번째 작업의 실행 위치만 바꿉니다. 이어서 네트워크 카드가 보낸 알림까지 같은 곳에 몰리는지 살펴봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| CPU 친화도 | 앉을 수 있는 자리 | 운영체제가 한 스레드를 실행할 때 선택할 수 있는 논리 CPU의 목록 |
| CPU 격리 | 다른 손님에게 내주지 않는 자리 | 다른 작업이나 커널 활동이 특정 CPU에서 실행되는 것을 정책별로 제한 |
| IRQ | 장치의 호출 벨 | 장치 쪽 사건을 CPU에 알리는 인터럽트를 구분하는 번호 |
| 경과 시간 | 시계로 잰 시작부터 끝까지 | 실행 중 대기까지 포함한 실제 시간 |
| CPU초 | 각 작업이 쓴 시간의 합 | CPU 두 개를 동시에 1초씩 쓰면 합계 2 CPU초 |

## 2. 구조

**그림 2-1. 물리 구조: 두 연산과 NIC가 사용할 수 있는 CPU**

```mermaid
flowchart LR
    N["네트워크 카드"] -->|IRQ| A["논리 CPU 0"]
    J["검증 작업 1"] --> A
    K["검증 작업 2"] -->|조건 A| A
    K -->|조건 B| B["논리 CPU 1"]
```

첫 실험에서는 NIC 트래픽을 일으키지 않습니다. 같은 코드가 같은 데이터를 처리하므로 작업의 위치에 집중할 수 있습니다. 그림의 CPU 번호는 예시입니다.

**그림 2-2. 논리 구조: 작업의 허용 범위와 장치 알림의 전달 범위**

```mermaid
flowchart TB
    S["프로세스에 요청한 CPU"] --> X["상위 그룹과 온라인 CPU의 제약"]
    X --> P["실제 허용 CPU 목록"]
    R["IRQ에 요청한 CPU"] --> D["인터럽트 컨트롤러와 드라이버"]
    D --> E["실효 IRQ 대상과 CPU별 증가량"]
```

`taskset`으로 내 작업을 CPU 하나에 고정해도 다른 프로세스와 장치 알림은 그 CPU를 사용할 수 있습니다. [Linux CPU 친화도](https://man7.org/linux/man-pages/man2/sched_setaffinity.2.html)와 [cgroup v2 cpuset](https://docs.kernel.org/admin-guide/cgroup-v2.html#cpuset)을 구분해야 하는 이유입니다.

## 3. 동작 흐름

**그림 2-3. 동작 흐름: 두 작업이 모두 끝날 때까지 걸린 시간**

```mermaid
sequenceDiagram
    participant P as 측정 프로그램
    participant A as 검증 작업 1
    participant B as 검증 작업 2
    P->>A: CPU 선택
    P->>B: 같은 CPU 또는 다른 CPU 선택
    A->>A: 실제 허용 목록 확인
    B->>B: 실제 허용 목록 확인
    Note over A,B: 양쪽 준비가 끝나면 계산 시작
    A-->>P: 시작과 종료 시각과 CPU 시간과 해시
    B-->>P: 시작과 종료 시각과 CPU 시간과 해시
    P->>P: 해시 대조와 두 작업의 전체 경과 시간 계산
```

한 작업이 먼저 끝나도 다른 작업의 종료까지 기다립니다. 두 작업의 경과 시간을 합치면 동시에 실행된 구간이 중복됩니다. 그래서 가장 이른 시작부터 가장 늦은 종료까지의 간격을 구합니다. CPU 시간은 각 작업이 실제 사용한 시간을 더합니다.

## 4. 기능 한눈에

| 질문 | 확인 방법 |
| --- | --- |
| 서로 다른 물리 코어인가 | `lscpu -e=CPU,CORE,SOCKET,NODE`에서 소켓과 코어 번호를 함께 확인 |
| 이 셸에서 두 CPU를 고를 수 있나 | `taskset -pc $$`, `/proc/$$/status` |
| CPU 집합이 실제 격리됐나 | `cpuset.cpus.effective`와 `cpuset.cpus.partition`의 값 및 상위 설정 |
| 장치 알림이 어디로 갔나 | `/proc/irq/<번호>/effective_affinity_list`와 `/proc/interrupts`의 전후 차이 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　스레드별 작업 분포 → 전체 평균에 가려진 CPU별 부하

1. **Skydive에 요청** “이 실습에서 ‘스레드별 작업 분포’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 절차에서 필요한 도구와 터미널을 확인하세요. 전용 실습 환경에서 한 단계씩 직접 수행하고 단계별 상태를 적으세요. 첫 실습은 ‘LAB 2-1. 같은 512 MiB의 데이터를 두 방식으로 검증하기’입니다.
3. **결과 확인** **전체 평균에 가려진 CPU별 부하**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** 평균 사용률이 낮아도 백업이 느릴 수 있는 이유는 무엇일까요?

실행기 계획 · 기본 제외 4 · [Skydive 사용법](../../preparation.md#skydive)

</details>

### LAB 2-1. 같은 512 MiB의 데이터를 두 방식으로 검증하기

[실습 환경](../environment.md)의 일반 Ubuntu 또는 WSL2로 돌아옵니다. 첫 주에 만든 작은 QEMU 게스트는 이 실험에 쓰지 않습니다. 저장소 루트에서 실행하세요.

<!-- lab: skip reason="학습자가 서로 다른 코어의 논리 CPU 두 개를 고르는 단계" -->
```bash
lscpu -e=CPU,CORE,SOCKET,NODE
taskset -pc $$
grep '^Cpus_allowed_list:' /proc/$$/status
```

허용된 두 번호를 고릅니다. 가능하면 같은 노드 안의 서로 다른 물리 코어를 선택하세요. 아래 `0 1`은 예입니다. [두 작업 실험 코드](../labs/build/cpu_pair.py)는 각 작업이 1 MiB 버퍼를 256번 해시하도록 합니다. 디스크를 읽지 않으므로 느린 저장 장치 때문에 생기는 대기를 분리할 수 있습니다.

<!-- lab: skip reason="허용된 논리 CPU 두 개를 정한 뒤 짧은 CPU 부하 실험" -->
```bash
python3 foundations/acceleration/labs/build/cpu_pair.py 0 1
```

`shared`에서는 두 작업을 첫 CPU에 놓고 `split`에서는 두 번째 작업만 다른 CPU로 보냅니다. 한 번씩 예열한 뒤 실행 순서를 교대로 바꿔 각 조건을 6회 측정합니다. 자식 프로세스가 끝나면 친화도 설정도 함께 사라집니다.

Ubuntu가 설치된 WSL2에서 논리 CPU 0과 1을 사용해 얻은 [측정 원자료](../labs/build/cpu-pair-wsl.txt)입니다. CPU가 하나만 허용된 환경이면 이 자료의 각 조건에서 6개 시간을 정렬해 가운데 두 값의 평균을 직접 계산해 보세요.

| 조건 | 경과 시간 중앙값 | 경과 시간 범위 | CPU 시간 합계의 중앙값 |
| --- | ---: | ---: | ---: |
| 한 CPU에 두 작업 | 0.249660초 | 0.249267~0.250547초 | 0.249505 CPU초 |
| 두 CPU에 한 작업씩 | 0.125797초 | 0.125139~0.127806초 | 0.251361 CPU초 |

이 환경에서 두 작업이 모두 끝나기까지 걸린 시간은 약 49.6% 줄었습니다. 계산에 사용한 CPU 시간의 합계는 두 조건 모두 약 0.25 CPU초였습니다. 두 작업을 겹쳐서 실행할 자리가 생긴 효과입니다. 실제 백업에서는 디스크나 네트워크가 먼저 한계에 도달할 수 있습니다.

프로그램은 반올림 전 측정값으로 중앙값을 구합니다. 화면에 여섯 자리까지 표시된 값을 다시 계산하면 마지막 자리가 다를 수 있습니다.

### LAB 2-2. 격리와 IRQ 배치를 따로 확인하기

우선 cgroup v2 호스트에서 현재 셸이 속한 그룹을 읽어 봅니다. 파티션 상태가 `member`면 상위 파티션에 속합니다. `isolated`가 유효하게 설정된 파티션에서는 스케줄러의 부하 분산이 제한됩니다. 별도 격리를 구성할 때는 관리 작업용 CPU를 남기고, [서비스별 CPU 제한 실습](../../numa/lessons/03-service-placement.md) 결과와 대조합니다. [커널 CPU 격리 문서](https://docs.kernel.org/admin-guide/cpu-isolation.html)

<!-- lab: skip reason="cgroup v2와 장치 인터럽트 노출 여부를 직접 판독" -->
```bash
(
    group=$(awk -F: '$1 == "0" {print $3}' /proc/self/cgroup)
    for name in cpuset.cpus.effective cpuset.cpus.partition; do
        p="/sys/fs/cgroup$group/$name"
        if [[ -r $p ]]; then printf '%s ' "$name"; cat "$p"; fi
    done
    head -n 1 /proc/interrupts
    grep -E 'eth|ens|enp|virtio|mlx' /proc/interrupts || true
)
```

그다음 [장치 추적 실습](00-hardware.md)에서 기록한 PCI 주소와 IRQ 번호를 대조하세요. **전용 데이터 NIC의 조정 가능한 IRQ**가 있고, 관리 연결과 분리된 장비이며 다른 서비스가 이 IRQ를 관리하지 않을 때에만 아래 변경 실습을 진행합니다. 조건이 맞지 않으면 읽기 결과만 제출하세요.

예시 세 값을 대상 장비에 맞게 바꿉니다. 두 번의 10초 구간에 [NIC 실습](04-nic.md)에서 준비한 동일한 수신 부하를 계속 유지합니다. 부하가 없다면 배치 설정까지만 확인할 수 있습니다.

<!-- lab: skip reason="관리망에서 분리한 전용 NIC의 IRQ 한 개를 일시 변경 후 복구" -->
```bash
(
    set -euo pipefail
    dev=ens5
    irq=56
    cpu=2
    test -e "/sys/class/net/$dev/device/msi_irqs/$irq"
    test -d "/sys/devices/system/cpu/cpu$cpu"
    if systemctl is-active --quiet irqbalance; then
        echo 'irqbalance가 실행 중입니다. 읽기 실습만 진행하세요.'
        exit 1
    fi
    path="/proc/irq/$irq"
    original=$(cat "$path/smp_affinity_list")
    printf 'IRQ=%s original=%s\n' "$irq" "$original"
    sample_irq() {
        cat "$path/effective_affinity_list"
        grep -E "^[[:space:]]*$irq:" /proc/interrupts
        sleep 10
        grep -E "^[[:space:]]*$irq:" /proc/interrupts
    }
    restore_irq() {
        printf '%s\n' "$original" | sudo tee "$path/smp_affinity_list" >/dev/null
        grep -Fx "$original" "$path/smp_affinity_list"
    }
    sample_irq
    sudo -v
    trap restore_irq EXIT
    printf '%s\n' "$cpu" | sudo tee "$path/smp_affinity_list" >/dev/null
    sample_irq
)
```

두 시점의 CPU별 누적 횟수를 빼서 어느 열이 증가했는지 비교합니다. 쓰기가 허용돼도 실제 인터럽트가 목표 CPU에 도달했는지는 별개입니다. 마지막 줄이 원래 목록과 같은지 확인하고, 중간에 전원이 끊기거나 복구가 실패하면 콘솔에서 기록한 IRQ와 원본 목록을 대조해 복원합니다. [Linux IRQ 친화도](https://docs.kernel.org/core-api/irq/irq-affinity.html)

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 논리 CPU 2개 | 물리 실행 자원을 공유할 수 있음 | 코어와 소켓, 가상화 여부 기록 |
| 그룹의 CPU 시간 한도 | 허용 CPU가 2개여도 동시에 쓸 수 있는 CPU 시간이 제한됨 | 현재 그룹의 `cpu.max`, `cpu.stat` 확인 |
| 장치가 관리하는 IRQ | 수동으로 대상을 바꿀 수 없는 경우가 있음 | 변경을 중단하고 원래 상태와 실제 증가량 기록 |

## 7. 문제 해결

| 증상 | 원인 후보 | 확인과 복구 |
| --- | --- | --- |
| CPU 선택 오류 | 상위 그룹이 허용한 목록 밖의 번호 | `taskset -pc $$`로 두 번호를 다시 선택 |
| 나눠 실행해도 시간이 비슷함 | CPU 시간 제한 또는 물리 코어 공유 | `lscpu -e`와 `cpu.stat`의 제한 시간 증가량 확인 |
| IRQ 열이 전혀 증가하지 않음 | 다른 수신 큐를 사용하거나 게스트가 IRQ를 숨김 | `ethtool -S`에서 증가하는 큐를 찾고 대상 IRQ를 재확인 |

## 확인 문제

1. 평균 사용률이 낮아도 백업이 느릴 수 있는 이유는 무엇일까요?
2. 경과 시간이 반으로 줄면 CPU 비용도 반으로 줄었을까요?
3. IRQ의 실효 대상이 CPU 2로 표시되면 부하까지 CPU 2로 이동했다고 볼 수 있을까요?

<details>
<summary>해설 보기</summary>

1. 허용된 CPU 하나에만 작업이 집중될 수 있습니다.
2. 두 CPU가 동시에 일하면 경과 시간만 줄고 CPU초의 합은 비슷할 수 있습니다.
3. 해당 장치에 실제 트래픽을 보내고 CPU별 인터럽트 증가량을 확인해야 합니다.

</details>

CPU를 옮긴 뒤 다음 의문이 남습니다. 이미 만들어 둔 버퍼도 새 CPU 가까이로 옮겨졌을까요? [다음 주에는](03-memory.md) 버퍼의 실제 위치를 읽어 확인합니다.
