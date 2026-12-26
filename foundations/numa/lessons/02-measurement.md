# 02. 로컬·원격 메모리 측정 — 같은 CPU로 비교하기

[← 01 메모리 정책](01-memory-policy.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [03 서비스 배치 →](03-service-placement.md)

같은 CPU로 같은 양의 데이터를 읽어도 RAM이 어느 노드에 있느냐에 따라 속도가 달라질 수 있습니다. 메모리 위치만 바꿔 읽기 대역폭을 비교하고 캐시가 결과에 미친 영향을 살펴봅니다.

[실험 방법](../../experiment-method.md) · [numactl 매뉴얼](https://man7.org/linux/man-pages/man8/numactl.8.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 로컬 접근 | 같은 구역에서 가져오기 | 작업이 실행되는 CPU와 같은 NUMA 노드의 메모리를 읽거나 쓰는 일 |
| 원격 접근 | 옆 구역에서 가져오기 | 작업이 실행되는 CPU와 다른 NUMA 노드의 메모리를 읽거나 쓰는 일 |
| 읽기 대역폭 | 초당 옮긴 양 | 이 예제에서 읽은 데이터 양을 경과 시간으로 나눈 값 |
| 작업 집합 | 실제로 펼쳐 놓은 자료 | 한 실행에서 읽는 데이터 범위 |

## 2. 구조

**그림 2-1. 물리 구조: 한 CPU에서 두 가지 메모리 경로**

```mermaid
flowchart LR
    CPU["고정한 논리 CPU · 노드 A"] --> L["로컬 RAM · 노드 A"]
    CPU --> Link["노드 간 연결"]
    Link --> R["원격 RAM · 노드 B"]
```

**그림 2-2. 논리 구조: 매핑, 검증, 측정**

```mermaid
flowchart LR
    P["페이지를 쓰고 위치 확인"] --> R["같은 데이터 전체를 4번 읽기"]
    R --> C["시간, MiB/s, 체크섬"]
```

## 3. 동작 흐름

**그림 2-3. 동작 흐름: 준비 구간과 측정 구간**

```mermaid
sequenceDiagram
    participant S as 실습 셸
    participant A as C 예제
    participant K as 커널
    S->>A: 같은 CPU와 지정 메모리 노드로 실행
    A->>K: 페이지별 첫 쓰기와 배치 확인
    A->>A: 시간 기록, 순차 읽기 4회, 시간 기록
    A-->>S: MiB/s와 체크섬
```

## 4. 기능 한눈에

| 통제 항목 | 고정 또는 기록 방법 |
| --- | --- |
| 실행 CPU | `--physcpubind="$CPU_LOCAL"` |
| 대상 메모리 노드 | `--membind="$node"`와 `placement-after` 확인 |
| 읽기 크기·반복 | 실행당 128 MiB 기본 권장, 데이터 순회 4회. 양쪽 모두 동일 |
| 캐시 크기·상황 | `lscpu -C`로 마지막 수준 캐시 크기 확인, 두 조건에서 다른 부하를 억제 |
| 순서 효과 | 로컬→원격과 원격→로컬을 번갈아 실행 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　작업 CPU와 메모리 노드의 거리 → 같은 크기에서의 지연과 대역폭

1. **Skydive에 요청** “이 실습에서 ‘작업 CPU와 메모리 노드의 거리’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요.
3. **결과 확인** **같은 크기에서의 지연과 대역폭**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** CPU와 메모리 노드를 동시에 바꾸면 어떤 해석이 어려워지는가?

실행기 계획 · 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../preparation.md#skydive)

</details>

먼저 대역폭 계산 자체를 확인합니다. 이 블록은 NUMA 노드가 노출되지 않는 WSL2에서도 실행합니다. 숫자는 순차 읽기 예제의 결과로 기록합니다.

```bash
source foundations/numa/labs/env.sh
lab_check
```

두 노드가 보이는 환경에서는 [세 변수를 먼저 설정](../environment.md#도구-설치와-확인)합니다. 아래는 각 조건을 다섯 번 실행하고 중앙값을 계산합니다. 예제의 읽기 크기는 마지막 수준 캐시보다 크고 노드 여유 메모리 안에 있는 값으로 잡습니다. `NUMA_MIB`는 8~256 범위에서 바꿀 수 있습니다. 캐시보다 큰 크기를 선택할 수 없다면 그 사실을 측정 조건에 적습니다.

<!-- lab: skip reason="같은 CPU가 접근 가능한 메모리 노드 2개와 numactl 필요" -->
```bash
(
    set -euo pipefail
    export LC_ALL=C
    : "${CPU_LOCAL:?CPU_LOCAL을 설정하세요}" "${LOCAL_NODE:?LOCAL_NODE를 설정하세요}" "${REMOTE_NODE:?REMOTE_NODE를 설정하세요}"
    test "$LOCAL_NODE" != "$REMOTE_NODE"
    source foundations/numa/labs/env.sh
    work=$(mktemp -d)
    trap 'rm -f -- "$work/numa-demo" "$work/sample" "$work/local" "$work/remote"; rmdir -- "$work"' EXIT
    numa_build "$work/numa-demo"

    run_case() {
        local label=$1 node=$2
        printf '\ntrial=%s case=%s cpu=%s memory-node=%s\n' "$trial" "$label" "$CPU_LOCAL" "$node"
        numactl --physcpubind="$CPU_LOCAL" --membind="$node" \
            "$work/numa-demo" "${NUMA_MIB:-128}" | tee "$work/sample"
        grep -Eq "^placement-after=.*[[:space:]]N$node=[1-9][0-9]*([[:space:]]|$)" "$work/sample"
        awk -F= '/^read_mib_per_s=/ {print $2}' "$work/sample" >> "$work/$label"
    }

    for trial in 1 2 3 4 5; do
        if ((trial % 2)); then
            run_case local "$LOCAL_NODE"
            run_case remote "$REMOTE_NODE"
        else
            run_case remote "$REMOTE_NODE"
            run_case local "$LOCAL_NODE"
        fi
    done

    for label in local remote; do
        printf '%s median (MiB/s): ' "$label"
        sort -n "$work/$label" | sed -n '3p'
    done
)
```

각 실행의 `placement-after`를 보고 목표 노드에 해당 매핑의 페이지가 모였는지 확인합니다. 터미널에서 원자료를 복사해 두 조건의 중앙값과 범위, 특이값을 기록합니다. 차이가 반복 변동과 비슷하면 그 측정에서 차이를 판별하기 어려웠다고 적습니다.

여러 스레드가 큰 데이터를 읽는 서비스는 노드마다 작업과 데이터를 나누거나 페이지를 교차 배치해 여러 메모리 컨트롤러를 활용하기도 합니다. 이때는 전체 대역폭과 개별 요청 지연을 각각 비교합니다. [Linux NUMA 메모리 정책](https://docs.kernel.org/admin-guide/mm/numa_memory_policy.html)

## 6. 제약사항과 주의점

| 관측 조건 | 해석 |
| --- | --- |
| 순차 읽기 | 하드웨어 프리페처와 캐시의 영향을 받는 처리량. 개별 메모리 접근의 지연 시간을 보여 주지 않음 |
| 비교 값의 차이가 작음 | 캐시 적중, 노드 간 경로, 프리페처, CPU 클럭 또는 동시 부하가 영향을 줄 수 있음 |
| 가상 NUMA | 게스트 정책과 페이지 관측은 가능. 물리 성능을 해석하려면 호스트 배치를 별도로 확인 |

## 7. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 페이지 검사가 실패 | 결과에서 원하는 노드의 페이지가 보고되는지, 노드와 CPU가 허용되는지 확인 |
| 수치가 실행마다 크게 변함 | CPU 주파수, 다른 프로세스, 측정 순서와 캐시 크기를 기록 |
| 체크섬 실패 | 읽은 데이터가 같은지 먼저 조사하고 해당 측정값을 비교에서 제외 |

## 확인 문제

1. CPU와 메모리 노드를 동시에 바꾸면 어떤 해석이 어려워지는가?
2. 이 예제의 MiB/s를 메모리 접근 지연 시간으로 해석하면 어떤 정보가 빠지는가?
3. 차이가 미미한 결과도 유효한가?

<details>
<summary>해설</summary>

1. CPU 위치 차이와 페이지 위치 차이를 구분하기 어렵다.
2. 캐시, 프리페치와 동시에 진행된 메모리 접근이 영향을 준다. 지연 시간은 별도 실험이 필요하다.
3. 배치가 확인되고 실험 조건이 통제되었다면, 주어진 조건에서 차이를 판별하지 못했다는 유효한 결과다.

</details>
