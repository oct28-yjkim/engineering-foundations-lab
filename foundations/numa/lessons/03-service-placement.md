# 03. 서비스 배치와 복구 — 제한과 실제 사용을 함께 보기

[← 02 측정](02-measurement.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [Kubernetes 고성능 사례](../kubernetes.md)

서비스가 실행되는 CPU와 데이터가 저장된 RAM이 서로 다른 노드에 있습니다. 설정에서 허용한 범위와 실제 위치를 대조하고, 메모리 노드만 바꾼 뒤 다시 측정합니다.

[systemd 자원 제어](https://www.freedesktop.org/software/systemd/man/latest/systemd.resource-control.html) · [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| cpuset | 허용 구역 목록 | 같은 그룹의 프로세스가 사용할 수 있는 CPU와 메모리 노드를 정하는 기능 |
| 실효 허용 범위 | 최종 승인된 구역 | 상위 그룹의 제한과 현재 사용 가능한 자원을 반영해 실제로 쓸 수 있는 범위 |
| 노드별 메모리 통계 | 구역별 사용 장부 | cgroup에서 메모리 종류별로 각 NUMA 노드에 계상한 사용량 |
| 자동 NUMA 균형 | 실행 중 배치 조정 | 접근 패턴을 따라 스레드나 페이지 위치를 조정하는 커널 기능 |

## 2. 구조

**물리 구조: 해당 없음** — [00의 두 노드](00-topology.md)에 서비스 계층의 제한을 추가합니다.

**그림 3-1. 논리 구조: 서비스 요청, 실효 제약, 관측**

```mermaid
flowchart TB
    U["systemd 서비스의 배치 요청"] --> G["부모 cgroup 제약과 결합"]
    G --> C["실효 CPU 허용 목록"]
    G --> M["실효 메모리 노드 허용 목록"]
    M --> P["첫 쓰기 후 실제 페이지"]
```

## 3. 동작 흐름

**그림 3-2. 동작 흐름: 배치가 어긋난 서비스를 찾고 복구**

```mermaid
sequenceDiagram
    participant O as 운영자
    participant S as systemd
    participant P as 프로세스
    O->>S: 같은 CPU, 원격 RAM으로 실행
    S->>P: cgroup 제한 적용
    P-->>O: 실효 허용 목록, 실제 페이지, 처리량
    O->>S: CPU를 유지하고 RAM 노드 변경
    P-->>O: 새 페이지 위치와 처리량 기록
```

## 4. 기능 한눈에

| 층 | 질문 | 관측 |
| --- | --- | --- |
| 서비스 설정 | 어떤 범위를 요청했나? | `AllowedCPUs=`, `AllowedMemoryNodes=` |
| 스케줄러·할당 제한 | 어떤 범위가 실제 적용됐나? | `Cpus_allowed_list`, `Mems_allowed_list` |
| 프로세스 | 작업 데이터는 어디에 있었나? | `/proc/<pid>/numa_maps` |
| 서비스 전체 | 여러 프로세스의 사용량은? | cgroup v2의 `memory.numa_stat` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　서비스와 메모리의 배치 정책 → 적용한 범위와 원복 뒤 성능

1. **Skydive에 요청** “이 실습에서 ‘서비스와 메모리의 배치 정책’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 아래 절차에서 필요한 도구와 터미널을 확인하세요. 전용 실습 환경에서 한 단계씩 직접 수행하고 단계별 상태를 적으세요.
3. **결과 확인** **적용한 범위와 원복 뒤 성능**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 실행하지 않은 항목은 미확인으로 남기세요.

**마무리 질문** Mems&#95;allowed&#95;list와 numa&#95;maps는 같은 정보를 보여 주는가?

실행기 계획 · 기본 제외 2 · [Skydive 사용법](../../preparation.md#skydive)

</details>

[노드 변수](../environment.md#도구-설치와-확인)를 설정한 전용 Ubuntu Server에서 실행합니다. `findmnt`의 결과가 `cgroup2`이고 CPU·메모리 노드 제약을 지원해야 합니다. `sudo`는 임시 서비스를 만드는 데 사용하며, 예제는 일반 사용자로 실행됩니다.

<!-- lab: skip reason="다중 NUMA 노드, cgroup v2 cpuset, 시스템 서비스 생성 권한 필요" -->
```bash
(
    set -euo pipefail
    : "${CPU_LOCAL:?CPU_LOCAL을 설정하세요}" "${LOCAL_NODE:?LOCAL_NODE를 설정하세요}" "${REMOTE_NODE:?REMOTE_NODE를 설정하세요}"
    test "$LOCAL_NODE" != "$REMOTE_NODE"
    test "$(findmnt -n -o FSTYPE /sys/fs/cgroup)" = cgroup2
    source foundations/numa/labs/env.sh
    work=$(mktemp -d)
    trap 'rm -f -- "$work/numa-demo"; rmdir -- "$work"' EXIT
    numa_build "$work/numa-demo"

    printf 'automatic NUMA balancing: '
    cat /proc/sys/kernel/numa_balancing
    for node in "$REMOTE_NODE" "$LOCAL_NODE"; do
        printf '\nrequested cpu=%s memory-node=%s\n' "$CPU_LOCAL" "$node"
        sudo systemd-run --wait --pipe --collect --quiet \
            -p "User=$(id -un)" \
            -p "AllowedCPUs=$CPU_LOCAL" -p "AllowedMemoryNodes=$node" \
            -p RuntimeMaxSec=20s \
            -- /bin/bash -c '
                grep -E "^(Cpus_allowed_list|Mems_allowed_list):" /proc/self/status
                exec "$1" 64
            ' bash "$work/numa-demo"
    done
)
```

첫 실행의 사용자 증상을 `원격 메모리 접근 가능성`과 `CPU 경쟁 가능성`으로 나눠 설명합니다. `Mems_allowed_list`와 `placement-after`를 근거로 첫 번째 가설을 확인합니다. CPU가 일정했는지, 로컬로 바꾼 뒤 페이지가 옮겨졌는지와 데이터 검산이 같은지 적으세요. 이 LAB에서 각 조건은 새 프로세스로 실행합니다. 이미 실행 중인 서비스의 메모리를 제자리에서 이동하는 절차는 별도로 평가합니다.

운영에서 이미 실행 중인 수집 대상 유닛이 있다면 이름을 설정하고 아래 읽기 전용 명령으로 서비스 전체의 메모리 사용을 확인합니다. `anon`과 `file` 줄은 노드별 바이트 수입니다. 프로세스 하나의 `numa_maps`는 개별 매핑의 페이지 수를 보여 줍니다.

<!-- lab: skip reason="별도로 실행 중인 관측 대상 systemd 유닛 필요" -->
```bash
(
    set -euo pipefail
    : "${NUMA_UNIT:?실행 중인 systemd 유닛 이름으로 NUMA_UNIT을 설정하세요}"
    systemctl show "$NUMA_UNIT" -p EffectiveCPUs -p EffectiveMemoryNodes -p ControlGroup
    group=$(systemctl show "$NUMA_UNIT" -p ControlGroup --value)
    test -n "$group"
    grep -E '^(anon|file) ' "/sys/fs/cgroup$group/memory.numa_stat"
)
```

## 6. 제약사항과 주의점

| 관측 조건 | 해석 |
| --- | --- |
| 허용한 노드가 2개 | 해당 노드의 사용을 허용한 상태. 페이지 분포는 따로 확인 |
| 서비스 측정과 페이지 배치가 모두 정상 | CPU 경쟁, 캐시, I/O, 장치 배치 등 다른 가설을 검토 |
| 자동 NUMA 균형 설정이 활성 | 배치가 시간에 따라 달라질 수 있으므로 어느 시점의 페이지를 읽었는지 기록 |

## 7. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 원하는 CPU나 노드가 실효 목록에 없음 | 상위 cgroup의 `cpuset.cpus.effective`·`cpuset.mems.effective` 및 실제 토폴로지 |
| `memory.numa_stat` 파일이 없음 | unified cgroup과 메모리 컨트롤러 활성 여부 |
| 로컬 배치로 바꿨는데 개선이 미미 | 작업 집합, 재실행 상태, 기준선 분산, CPU 경쟁 등 다른 가설 확인 |

## 확인 문제

1. `Mems_allowed_list`와 `numa_maps`는 같은 정보를 보여 주는가?
2. 서비스가 원격 페이지를 읽었다는 판단은 어떤 증거 두 개를 연결해야 하는가?
3. Kubernetes에서 워커 머신 전체의 여유 CPU가 충분한데도 파드를 거부할 수 있는 이유는 무엇인가?

<details>
<summary>해설</summary>

1. 전자는 허용 노드 목록, 후자는 실제 매핑의 노드별 페이지 위치다.
2. 실제 실행 CPU의 노드와 데이터가 놓인 물리 페이지의 노드를 연결한다.
3. 한 NUMA 노드의 CPU·메모리·장치를 모두 요구하는 경우, 합계가 충분해도 한 노드에서 조건을 충족하지 못할 수 있다. [Kubernetes 사례](../kubernetes.md)

</details>

배치 결과가 예상과 일치해도 전송이 느리다면 다음에 확인할 것은 서버의 커널과 장치입니다. [인프라 하드웨어 가속 첫 주](../../acceleration/lessons/00-hardware.md)에서 두 서버의 차이를 기록하고 부팅 이미지를 만듭니다.
