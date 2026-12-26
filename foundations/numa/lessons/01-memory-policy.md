# 01. 첫 접근과 메모리 정책 — 페이지가 놓이는 위치 확인하기

[← 00 토폴로지](00-topology.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [02 측정 →](02-measurement.md)

프로그램이 메모리를 요청한 순간에는 실제로 어느 노드의 RAM을 쓸지 정해지지 않을 수 있습니다. CPU를 하나로 고정한 뒤 각 페이지에 처음 값을 쓸 때 메모리가 어디에 배치되는지 살펴봅니다.

[Linux NUMA 메모리 정책](https://docs.kernel.org/admin-guide/mm/numa_memory_policy.html) · [numa_maps 매뉴얼](https://man7.org/linux/man-pages/man5/proc_pid_numa_maps.5.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 가상 메모리 매핑 | 주소 구간 확보 | 프로그램이 쓸 수 있도록 가상 주소의 범위를 정하는 작업 |
| 첫 접근 | 새 자리에서 첫 작업 | 프로그램이 해당 주소를 처음 읽거나 쓰는 시점. 이 실습에서는 처음 쓸 때 실제 메모리가 배정됩니다. |
| 강제 정책 | 지정 창고만 사용 | 지정한 노드에서만 메모리를 할당하도록 하는 규칙 |
| 선호 정책 | 가까운 창고 우선 | 지정한 노드를 먼저 고려하고 공간이 부족하면 다른 허용 노드를 이용 |
| 교차 배치 | 여러 창고에 순환 배치 | 페이지를 지정한 노드들에 분산 |

## 2. 구조

**물리 구조: 해당 없음** — [00의 노드 배치](00-topology.md)에서 메모리 정책만 바꿉니다.

**그림 1-1. 논리 구조: 물리 페이지의 노드 선택**

```mermaid
flowchart LR
    V["익명 가상 주소"] --> F["첫 쓰기"]
    F --> P["유효한 정책과 노드 허용 범위"]
    P --> M0["노드 0 페이지"]
    P --> M1["노드 1 페이지"]
```

## 3. 동작 흐름

**그림 1-2. 동작 흐름: 매핑부터 페이지 배치 확인까지**

```mermaid
sequenceDiagram
    participant A as C 예제
    participant K as Linux 커널
    participant M as 메모리 노드
    A->>K: 익명 매핑 만들기
    K-->>A: 가상 주소
    A->>K: 각 페이지의 첫 쓰기
    K->>M: 실효 정책으로 페이지 할당
    A->>K: numa_maps 읽기
    K-->>A: 매핑 정책과 노드별 페이지 수
```

시스템 기본 정책에서는 실행 CPU에 가까운 노드에서 페이지를 할당하려고 합니다. 멀티스레드 프로그램에서는 어떤 스레드가 데이터를 초기화하는지에 따라 첫 페이지 배치가 달라질 수 있습니다. 이 LAB은 읽기 전용 첫 접근이나 공유 파일 매핑의 세부 동작과 구분하기 위해 익명 매핑에 직접 씁니다.

## 4. 기능 한눈에

| 메모리 정책 | 예시 | 해석 |
| --- | --- | --- |
| 기본 로컬 우선 | `taskset -c "$CPU_LOCAL" 명령` | 첫 쓰기 CPU의 노드를 우선 고려. CPU 집합만 지정 |
| 강제 바인딩 | `numactl --membind="$LOCAL_NODE" 명령` | 할당 가능한 메모리를 지정 노드로 제한 |
| 우선 배치 | `numactl --preferred="$LOCAL_NODE" 명령` | 지정한 노드를 우선하며 폴백을 허용 |
| 교차 배치 | `numactl --interleave="$LOCAL_NODE,$REMOTE_NODE" 명령` | 두 노드에 페이지를 분산 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　메모리를 처음 쓰는 스레드 → 노드별 할당 페이지 수

1. **Skydive에 요청** “이 실습에서 ‘메모리를 처음 쓰는 스레드’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요.
3. **결과 확인** **노드별 할당 페이지 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** mmap 반환 직후 매핑한 크기만큼의 물리 페이지가 보여야 하는가?

실행기 계획 · 실행 후 직접 확인 1 / 기본 제외 1 · [Skydive 사용법](../../preparation.md#skydive)

</details>

범용 실습에서 8 MiB를 확보하고, 예제가 페이지마다 한 번 쓰기 전후를 출력하는지 확인합니다. `numa_maps`를 노출하는 Linux에서는 `N0=...`처럼 노드 번호별 페이지 수가 표시됩니다.

```bash
(
    set -euo pipefail
    source foundations/numa/labs/env.sh
    work=$(mktemp -d)
    trap 'rm -f -- "$work/numa-demo"; rmdir -- "$work"' EXIT
    numa_build "$work/numa-demo"
    "$work/numa-demo" 8
)
```

두 노드에서 [환경 안내](../environment.md#도구-설치와-확인)의 세 변수를 먼저 지정합니다. 네 번의 실행에서 CPU와 매핑 크기를 유지하고 메모리 정책만 바꿉니다.

<!-- lab: skip reason="허용된 실제 NUMA 노드 2개와 numactl 필요" -->
```bash
(
    set -euo pipefail
    : "${CPU_LOCAL:?CPU_LOCAL을 설정하세요}" "${LOCAL_NODE:?LOCAL_NODE를 설정하세요}" "${REMOTE_NODE:?REMOTE_NODE를 설정하세요}"
    source foundations/numa/labs/env.sh
    work=$(mktemp -d)
    trap 'rm -f -- "$work/numa-demo"; rmdir -- "$work"' EXIT
    numa_build "$work/numa-demo"

    printf '\n기본 정책\n'
    taskset -c "$CPU_LOCAL" "$work/numa-demo" 32
    printf '\n강제 바인딩\n'
    numactl --physcpubind="$CPU_LOCAL" --membind="$LOCAL_NODE" "$work/numa-demo" 32
    printf '\n선호 배치\n'
    numactl --physcpubind="$CPU_LOCAL" --preferred="$LOCAL_NODE" "$work/numa-demo" 32
    printf '\n교차 배치\n'
    numactl --physcpubind="$CPU_LOCAL" --interleave="$LOCAL_NODE,$REMOTE_NODE" "$work/numa-demo" 32
)
```

각 조건에서 정책 문자열, 노드별 페이지 수, `checksum=verified`를 기록합니다. 메모리가 충분하면 강제와 선호 정책이 같은 배치를 보일 수 있습니다. 두 정책의 폴백 차이는 명세로 설명하고 별도의 메모리 압박은 만들지 않습니다.

## 6. 제약사항과 주의점

| 관측 조건 | 해석 |
| --- | --- |
| `placement-before`에 노드별 페이지 수가 없음 | 아직 첫 쓰기를 하지 않은 매핑의 정상 상태일 수 있음 |
| `placement-after`에 나온 `N0=8192` | 노드 0에 현재 보고된 페이지 수. 출력을 바이트로 바꿀 때 페이지 크기도 확인 |
| 기존 애플리케이션에서 정책만 바뀜 | 일반적으로 새 할당이 정책을 따름. 기존 페이지 이동은 별도 기능이나 재할당이 관여 |
| `--membind` 노드에 메모리가 부족함 | 지정 노드의 가용량 부족으로 할당 실패 가능 |

## 7. 문제 해결

| 증상 | 확인 |
| --- | --- |
| `placement-after=unavailable` | `/proc/self/numa_maps`가 노출됐는지 확인 |
| `numactl` 오류 또는 지정 노드 밖의 페이지 | VM·컨테이너 설정, `Mems_allowed_list`와 상위 cgroup 제약을 확인 |
| 선호와 강제 배치 결과가 같음 | 우선 노드에서 모두 할당되었는지 페이지 수로 확인 |

## 확인 문제

1. `mmap` 반환 직후 매핑한 크기만큼의 물리 페이지가 보여야 하는가?
2. 노드 0의 CPU가 노드 1에 있는 데이터를 읽는 상황을 어떻게 만들 수 있는가?
3. 선호 정책과 강제 정책은 선택한 노드가 가득 찰 때 어떻게 다른가?

<details>
<summary>해설</summary>

1. 익명 매핑의 실제 페이지는 접근하면서 할당될 수 있다.
2. CPU는 노드 0에 속한 논리 CPU로 고정하고, 새 익명 페이지는 노드 1로 강제한다.
3. 선호는 다른 허용 노드로 폴백할 수 있다. 강제는 지정 범위 밖으로 폴백하지 않는다.

</details>
