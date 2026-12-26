# 02. 빈 메모리가 적으면 위험할까요?

← [01 CPU와 실행 대기](01-cpu.md) · [Linux 모니터링](../README.md) · [03 디스크 용량과 지연](03-storage.md) →

“메모리 8GiB 중 200MiB밖에 안 남았어요.” 동료가 `free` 열을 읽었습니다. 옆의 `available`은 3GiB입니다. 오늘 주문 파일을 여러 번 읽는 동안 Linux가 파일 내용을 메모리에 보관했다면 두 숫자가 함께 나올 수 있습니다. 어느 값을 보고 다음 작업의 여유를 가늠할까요?

[용어 사전](../glossary.md) · [free](https://man7.org/linux/man-pages/man1/free.1.html) · [프로세스 상태](https://man7.org/linux/man-pages/man5/proc_pid_status.5.html) · [메모리 압박](https://docs.kernel.org/accounting/psi.html)

이 강의를 마치면 다음 두 가지를 할 수 있습니다.

- 빈 공간, 회수 가능한 공간, 한 프로세스가 쓰는 공간을 구분합니다.
- 8MiB를 사용해 보고 스왑 사용량과 실제 이동을 구분합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 페이지 캐시(page cache) | 자주 보는 서류를 책상에 두기 | 파일 내용을 메모리에 보관해 다음 읽기에 재사용하는 영역 |
| 가용 메모리(MemAvailable) | 치우면 더 쓸 수 있는 책상 | 디스크의 스왑 공간을 쓰지 않고 새 작업에 내줄 수 있을 것으로 추정한 메모리의 양 |
| 상주 메모리(RSS) | 지금 책상 위에 펼친 서류 | 프로세스 주소 공간 중 물리 메모리에 있는 부분. 공유 영역도 포함 |
| 스왑(swap) | 서류를 옮겨 두는 보관함 | 메모리 페이지를 옮겨 놓을 수 있는 별도 공간 |

## 2. 구조

**그림 02-1. 물리 구조: 주문 프로세스와 메모리**

```mermaid
flowchart TB
    subgraph L["Linux"]
    P["주문 프로세스"] -->|"페이지 접근"| R["물리 메모리"]
    F[("주문 파일")] -->|"내용 읽기"| C["페이지 캐시"]
    C -->|"공간 사용"| R
    R -.->|"일부 페이지 내보내기"| S[("스왑 공간이 있는 경우")]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class P,C proc
    class F,S store
    class R ctrl
```

**그림 02-2. 논리 구조: 메모리 부족을 판단할 세 질문**

```mermaid
flowchart LR
    A["가용량 감소"] -->|"사용 주체 찾기"| B["프로세스 RSS 변화"]
    A -->|"이동량 확인"| C["스왑 입출력"]
    B -->|"시간 대조"| D["압박과 요청 지연"]
    C -->|"시간 대조"| D
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class B,C,D proc
    class A ctrl
```

## 3. 동작 흐름

**그림 02-3. 동작 흐름: 공간을 예약한 뒤 실제 페이지 만지기**

```mermaid
sequenceDiagram
    autonumber
    participant P as 주문 프로그램
    participant K as 커널
    P->>K: VmRSS 읽기
    K-->>P: 사용 전 상주량
    P->>K: 8MiB 버퍼 확보 후 페이지마다 쓰기
    P->>K: VmRSS 다시 읽기
    K-->>P: 사용 중 상주량
    Note over P,K: 종료 시 프로세스의 매핑 해제
```

가상 주소만 확보하면 실제 메모리를 얼마나 사용하는지 알기 어렵습니다. 실습은 각 페이지에 한 바이트씩 쓰고 버퍼를 유지한 채 다시 측정합니다. 같은 시점에 서버 전체 가용량은 다른 작업의 영향도 받습니다.

## 4. 기능 한눈에

| 질문 | 도구 또는 명령 | 읽을 값 |
| --- | --- | --- |
| 서버에 여유가 있나요? | `free -m` | `Mem` 행의 `free`와 `available`, 단위 MiB |
| 스왑이 오가나요? | `vmstat 1 3` | 두 번째 줄부터 `si`(들어옴)·`so`(나감)의 초당 양 |
| 이 프로세스가 커졌나요? | `/proc/PID/status` | `VmRSS`와 `VmSwap`. `kB` 표시는 여기서 1,024바이트 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　할당한 메모리와 실제 접근량 → 남은 공간과 회수할 수 있는 양

1. **Skydive에 요청** “이 실습에서 ‘할당한 메모리와 실제 접근량’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 2-1. 사용량과 이동량 나누기’입니다.
3. **결과 확인** **남은 공간과 회수할 수 있는 양**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** free가 작고 available이 크면 무엇부터 보나요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 2-1. 사용량과 이동량 나누기

먼저 `Swap` 행의 `used`와 `vmstat`의 `si`·`so`가 동시에 0일지 예상해 보세요.

```bash
LC_ALL=C free -m
awk '/^(MemFree|MemAvailable|Cached|SwapTotal|SwapFree):/' /proc/meminfo
LC_ALL=C vmstat 1 3
```

예를 들어 스왑 512MiB가 이미 쓰이는 중에도 뒤 두 줄의 `si`와 `so`는 0일 수 있습니다. 이전에 옮긴 페이지가 그대로 남았을 수 있습니다. 반대로 스왑 자체가 없으면 메모리가 부족해도 이 두 열은 조용합니다.

### LAB 2-2. 내 프로세스만 8MiB 늘려 보기

`8 × 1,024`는 8,192입니다. 어느 값의 차이가 이 수에 가까울까요? 메모리가 부족한 환경에서는 아래 출력 예시를 사용하세요.

```bash
source observability/linux-monitoring/labs/env.sh
orders_lab memory
```

<!-- lab: expect -->
```text
buffer_bytes=8388608
```

측정 예시에서 `rss_before_KiB=14620`, `rss_after_KiB=22868`이므로 차이는 **8,248KiB**입니다. 버퍼 크기와 약간 다릅니다. Python 자체도 메모리를 쓰고 커널의 RSS 집계도 근삿값입니다. 프로그램은 측정 직후 종료됩니다.

**다음 판단**을 해 보세요. 다섯 구간에 걸쳐 RSS가 커졌지만 요청이 끝날 때마다 원래 범위로 돌아온다면 어떤가요? 같은 요청 수에서 회복 뒤의 최저점까지 계속 오르는지 먼저 확인합니다. 한 번 커진 것만으로 누수라고 할 수 없습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 공유 페이지 | 여러 프로세스 RSS에 중복 | 단순 합계를 서버 사용량으로 쓰지 않기 |
| 가용량은 추정치 | 캐시 전체를 즉시 회수할 수 없음 | `free + cached`로 대신하지 않기 |
| 8MiB는 버퍼 크기 | 인터프리터 메모리도 필요 | 제한이 작은 컨테이너는 기록으로 연습 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `free -m`에서 변화가 작음 | 시스템 전체 반올림, 프로세스 종료 | `orders_lab memory`의 전후 수치 확인 |
| `Swap` 전체가 0 | 스왑 미구성 | `SwapTotal`과 [압박 지표](05-pressure.md) 대조 |
| `available`은 큰데 프로그램 종료 | 그룹 제한 가능 | [05강](05-pressure.md)의 `memory.events` 확인 |

## 확인 문제

1. `free`가 작고 `available`이 크면 무엇부터 보나요?
2. RSS의 합이 시스템 사용량보다 클 수 있나요?
3. `si=so=0`이면 메모리 부족을 제외할 수 있나요?

<details markdown="1">
<summary>답과 해설</summary>

1. 회수 가능한 캐시와 실제 지연, 스왑 입출력 추세를 봅니다.
2. 공유 페이지가 여러 번 포함될 수 있습니다.
3. 스왑이 없거나 관측 간격 밖에서 압박이 생겼을 수 있습니다.

</details>

파일을 메모리에 쓴 뒤 저장 장치에는 언제 반영될까요? [03 디스크 용량과 지연](03-storage.md) →
