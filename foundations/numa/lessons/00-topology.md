# 00. NUMA 토폴로지 — CPU 번호와 메모리 노드 읽기

[학습 순서](../README.md) · [용어 사전](../glossary.md) · [01 메모리 정책 →](01-memory-policy.md)

CPU 번호가 둘이면 물리 코어도 두 개일까요? 한 코어에 여러 번호가 붙을 수 있습니다. `lscpu`에서 각 번호가 어느 코어에 속하고 어느 메모리와 가까운지 확인합니다.

[lscpu 매뉴얼](https://man7.org/linux/man-pages/man1/lscpu.1.html) · [sched_setaffinity 매뉴얼](https://man7.org/linux/man-pages/man2/sched_setaffinity.2.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 논리 CPU | 실행 좌석 | Linux가 작업을 배정할 수 있는 실행 단위. 각 단위에 번호가 붙습니다. |
| 물리 코어 | 작업 장치 | 연산을 수행하는 실제 회로. SMT를 켜면 한 코어가 여러 논리 CPU로 보입니다. |
| 소켓 | CPU 장착 자리 | 메인보드에서 프로세서를 장착하는 자리 |
| NUMA 노드 | 가까운 작업 구역 | CPU와 메모리의 물리적 거리를 운영체제가 구분할 때 쓰는 단위 |
| CPU 친화도 | 앉을 수 있는 좌석 목록 | 한 스레드가 실제로 사용할 수 있는 논리 CPU 집합 |

## 2. 구조

**그림 0-1. 물리 구조: 두 노드의 CPU와 메모리**

```mermaid
flowchart LR
    C0["노드 0 CPU"] --> M0["노드 0 RAM"]
    C1["노드 1 CPU"] --> M1["노드 1 RAM"]
    C0 <-->|노드 간 연결| C1
```

**그림 0-2. 논리 구조: 실행 위치와 페이지 위치**

```mermaid
flowchart TB
    T["스레드"] --> CPU["허용된 논리 CPU"]
    T --> V["가상 주소"]
    V --> P["RAM의 물리 페이지"]
    CPU --> Loc["실행 CPU의 노드"]
    P --> Mem["페이지의 노드"]
```

그림은 설명용 예시입니다. 실제 서버에서는 소켓 한 개가 여러 노드로 나뉠 수 있으며, 하이퍼바이저가 게스트에 다른 토폴로지를 제공할 수 있습니다. 장비의 `lscpu`·`numactl` 결과를 기준으로 판단합니다.

## 3. 동작 흐름

**그림 0-3. 동작 흐름: 같은 CPU에서 로컬·원격 페이지 접근**

```mermaid
sequenceDiagram
    participant C as 노드 0 CPU
    participant L as 노드 0 RAM
    participant R as 노드 1 RAM
    C->>L: 로컬 노드 페이지 접근
    L-->>C: 데이터
    C->>R: 노드 간 연결을 통해 원격 페이지 접근
    R-->>C: 데이터
```

동일한 가상 주소 공간 안에서도 서로 다른 페이지가 서로 다른 노드에 놓일 수 있습니다. 캐시에 이미 들어 있는 데이터는 이 그림의 RAM 경로를 매번 거치지 않습니다.

## 4. 기능 한눈에

| 질문 | 명령·파일 |
| --- | --- |
| CPU 0이 어느 코어·소켓·노드에 속하는가? | `lscpu -e=CPU,CORE,SOCKET,NODE` |
| 노드별 CPU, 메모리 크기와 상대 거리는? | `numactl --hardware` |
| 이 프로세스가 사용할 수 있는 CPU·메모리는? | `/proc/self/status`의 `Cpus_allowed_list`·`Mems_allowed_list` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　논리 CPU 번호와 허용 범위 → 실제로 실행할 수 있는 CPU와 소속 노드

1. **Skydive에 요청** “이 실습에서 ‘논리 CPU 번호와 허용 범위’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요.
3. **결과 확인** **실제로 실행할 수 있는 CPU와 소속 노드**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 논리 CPU 0과 NUMA 노드 0은 각각 무엇을 식별하는가?

실행기 계획 · 실행 후 직접 확인 1 · [Skydive 사용법](../../preparation.md#skydive)

</details>

현재 셸의 허용 목록에서 첫 논리 CPU를 골라 짧게 실행한 새 프로세스 하나만 고정합니다.

```bash
(
    set -euo pipefail
    lscpu -e=CPU,CORE,SOCKET,NODE
    first_cpu=$(awk '/^Cpus_allowed_list:/ {split($2, cpus, /[-,]/); print cpus[1]}' "/proc/$BASHPID/status")
    pinned=$(taskset -c "$first_cpu" awk '/^Cpus_allowed_list:/ {print $2}' /proc/self/status)
    test "$pinned" = "$first_cpu"
    printf 'logical_cpu=%s observed_mask=%s\n' "$first_cpu" "$pinned"
    grep '^Mems_allowed_list:' "/proc/$BASHPID/status"
)
```

한 줄을 골라 `CPU → CORE → SOCKET → NODE` 순으로 설명합니다. CPU를 한 개로 제한한 결과와 메모리 노드 목록을 별도 열에 적습니다. 노드 번호가 표시되지 않으면 그 사실을 기록합니다.

## 6. 제약사항과 주의점

| 관측 조건 | 해석 |
| --- | --- |
| 논리 CPU가 12개 | 물리 코어 12개인지 `CPU·CORE·SOCKET` 조합으로 확인 |
| 노드 간 distance 값 | 서로의 접근 비용을 대략 비교하는 토폴로지 값. 단위 ns의 측정 결과와 구분 |
| CPU 친화도가 논리 CPU 하나 | 그 작업의 실행 위치를 제한. 다른 작업의 동시 사용 여부는 별도 자원 배치에 좌우 |

## 7. 문제 해결

| 증상 | 확인 |
| --- | --- |
| `taskset`이 `Invalid argument`를 출력 | 선택한 CPU가 현재 허용 목록에 포함되는지 확인 |
| WSL2 또는 VM에서 `NODE`가 `-` | 게스트에 노출된 토폴로지를 기록하고 [환경 안내](../environment.md)의 기본 경로로 진행 |

## 확인 문제

1. 논리 CPU 0과 NUMA 노드 0은 각각 무엇을 식별하는가?
2. 어떤 스레드가 노드 0의 CPU에 고정됐으면 모든 메모리가 노드 0에 있는가?
3. `numactl`의 토폴로지 거리 20을 20ns로 해석할 수 있는가?

<details>
<summary>해설</summary>

1. 실행 가능한 CPU 하나와 메모리의 근접성을 나타내는 노드를 각각 식별한다.
2. 페이지 위치는 할당 정책, 첫 접근, 상위 제약과 기존 페이지 배치에도 좌우된다.
3. 거리는 상대적인 값이다. 실제 지연 시간은 별도 실험으로 측정한다.

</details>
