# 04. 가상 메모리와 자원 — 주소, 물리 페이지, 제한

[← 03 프로세스](03-processes.md) · [학습 순서](../README.md) · [용어 사전](../glossary.md) · [05 소켓 →](05-sockets.md)

프로그램이 확보한 주소 공간이 커져도 실제 RAM 사용량은 그대로일 수 있습니다. 메모리를 요청할 때와 각 페이지에 처음 값을 쓸 때 사용량을 따로 측정합니다.

[mmap(2)](https://man7.org/linux/man-pages/man2/mmap.2.html) · [proc_pid_statm(5)](https://man7.org/linux/man-pages/man5/proc_pid_statm.5.html) · [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 가상 주소 | 프로그램의 주소표 | 프로그램이 자신의 메모리 위치를 지정할 때 쓰는 주소 |
| 매핑 | 주소 사용 계약 | 프로그램의 주소 범위를 메모리나 파일의 일부와 연결하는 일 |
| RSS | 현재 펼쳐 둔 쪽 수 | 프로세스의 메모리 중 현재 RAM에 올라와 있는 부분의 크기 |
| minor fault | 가까운 곳에서 해결 | 저장 장치에서 읽는 작업 없이 해결된 페이지 폴트 |
| cgroup | 묶음 계량기 | 여러 프로세스에 적용할 수 있는 Linux 자원 계층 |

## 2. 구조

**그림 4-1. 물리 구조: 단일 게스트와 가상 메모리 접근**

```mermaid
flowchart LR
    VM["Ubuntu VM"] --> CPU["가상 CPU"]
    CPU --> RAM["게스트 RAM"]
```

**그림 4-2. 논리 구조: 가상 구간과 페이지**

```mermaid
flowchart LR
    V["프로세스 가상 주소"] --> Table["페이지 테이블"]
    Table --> R["접근 가능한 페이지"]
    Table -. 접근 시 설정 .-> Missing["아직 설정되지 않은 페이지"]
```

## 3. 동작 흐름

**그림 4-3. 동작 흐름: 매핑 후 첫 쓰기**

```mermaid
sequenceDiagram
    participant P as 프로세스
    participant K as Linux 커널
    P->>K: 익명 매핑 요청
    K-->>P: 가상 주소 구간
    P->>K: 매핑의 페이지에 첫 쓰기
    K-->>P: 주소 변환 설정 뒤 실행 재개
    P->>K: 매핑 닫기
```

## 4. 기능 한눈에

| 질문 | 명령·인터페이스 | 단위 |
| --- | --- | --- |
| 페이지 크기와 상주 메모리는? | `getconf PAGESIZE`, `/proc/self/statm` | 바이트, 페이지 |
| 페이지 폴트가 얼마나 늘었나? | `getrusage` | 프로세스 누적 사건 수 |
| 프로세스 FD 상한은? | `ulimit -n`, `/proc/self/limits` | 열린 FD 수 |
| 여러 작업의 메모리 상한은? | cgroup v2의 `memory.max` | 바이트 또는 `max` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　메모리 할당과 실제 접근 → 가상 크기와 상주 메모리의 변화

1. **Skydive에 요청** “이 실습에서 ‘메모리 할당과 실제 접근’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습용 호스트와 필요한 권한을 확인하세요. 첫 측정값을 기록한 뒤 본문에서 지정한 조건만 바꾸어 비교하세요.
3. **결과 확인** **가상 크기와 상주 메모리의 변화**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** 16 MiB를 매핑하면 바로 16 MiB가 상주해야 하는가?

실행기 계획 · 실행 후 직접 확인 1 · [Skydive 사용법](../../preparation.md#skydive)

</details>

16 MiB 구간을 매핑한 뒤 한 페이지당 한 바이트씩 씁니다. `mapped`와 `touched`의 RSS·minor fault 차이를 기록합니다. 이어서 별도 서브셸과 그 자식에만 FD 제한을 적용합니다.

```bash
(
    set -e
    python3 foundations/posix-linux/labs/fixtures/memory-demo.py
    before=$(ulimit -Sn)
    (
        ulimit -Sn 64
        awk '/^Max open files/ { print "child-soft-no-file=" $4; exit ($4 != 64) }' /proc/self/limits
    )
    test "$(ulimit -Sn)" = "$before"
    printf 'parent-soft-no-file=%s\n' "$before"
)
```

단일 VM에서 세 번 반복하고 각 실행의 증가량을 비교합니다. 익명 메모리 첫 쓰기에서 증가를 기대하지만, `statm`의 RSS는 빠른 추정치입니다. 더 자세한 집계가 필요하면 `/proc/<pid>/smaps_rollup`을 확인합니다.

같은 상주 페이지라도 어느 CPU에 가까운 메모리에 놓였는지에 따라 접근 비용이 달라질 수 있습니다. 실행 CPU와 페이지 위치를 따로 관찰하려면 [NUMA 4주 과정](../../numa/README.md)으로 이어갑니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 관측 수치는 고정값이 아님 | 커널 집계, 페이지 크기, 큰 페이지, Python 초기화 차이 | 방향과 변화량을 기록 |
| FD 제한은 자식에게 상속 | 서브셸이 부모의 제한을 복사 | 실습은 서브셸에서 실행 |
| OOM과 단일 프로세스 RSS는 서로 다른 관측 | cgroup이 여러 프로세스와 다른 메모리의 사용량도 집계 | cgroup의 `memory.current`와 `memory.events`를 [06](06-systemd.md)에서 비교 |

## 7. 문제 해결

| 증상 | 확인 |
| --- | --- |
| 매핑 직후 RSS 증가가 작음 | 첫 쓰기를 전부 끝낸 시점과 비교 |
| RSS보다 VSZ가 크게 표시 | 주소 공간 예약과 상주 페이지를 각각 기록 |
| `ulimit`가 실패 | `ulimit -Hn` 상한이 64 이상인지 확인 |

## 확인 문제

1. 16 MiB를 매핑하면 바로 16 MiB가 상주해야 하는가?
2. 페이지 폴트 카운터가 올라가는 것만으로 디스크 병목을 판단할 수 있는가?
3. 서브셸의 FD 제한이 그대로 남는 범위는 어디인가?

<details>
<summary>해설</summary>

1. 보통 실제 접근 시 페이지가 매핑된다. 주소 공간과 물리 페이지는 별개다.
2. minor fault만 증가한 상황은 저장 장치 읽기를 뜻하지 않는다. major fault와 I/O를 추가 관찰한다.
3. 그 서브셸과 거기서 실행된 자식에게 상속된다.

</details>
