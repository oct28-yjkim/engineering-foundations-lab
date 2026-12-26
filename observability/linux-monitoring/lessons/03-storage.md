# 03. 공간이 남았는데 왜 저장이 늦을까요?

← [02 메모리와 스왑](02-memory.md) · [Linux 모니터링](../README.md) · [04 TCP와 응답 시간](04-network.md) →

주문 내역 256KiB를 저장했습니다. 앱에서는 “262,144바이트를 썼다”고 하는데 저장 장치 쪽에는 쓰기 0바이트로 보입니다. 둘 다 맞을까요? 같은 크기의 데이터를 한 번은 쓰자마자 버리는 장치로, 한 번은 임시 파일로 보내 보겠습니다.

[용어 사전](../glossary.md) · [df](https://man7.org/linux/man-pages/man1/df.1.html) · [프로세스 입출력](https://man7.org/linux/man-pages/man5/proc_pid_io.5.html) · [iostat](https://man7.org/linux/man-pages/man1/iostat.1.html)

이 강의를 마치면 다음 두 가지를 할 수 있습니다.

- 파일을 더 만들 수 있는지와 쓰기 요청이 밀리는지를 다른 지표로 확인합니다.
- 프로그램이 보낸 바이트와 저장 계층에 잡힌 바이트를 비교합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 파일시스템 | 서류 보관 방식 | 파일 이름, 내용과 위치를 관리하는 구조 |
| 아이노드(inode) | 서류마다 붙는 관리 카드 | 파일의 속성과 데이터 위치를 기록하는 단위. 디스크에 빈 공간이 남아도 이 단위가 부족하면 새 파일을 만들지 못할 수 있습니다. |
| 동기화(fsync) | 저장 완료 확인 요청 | 수정한 파일 데이터와 관련 메타데이터를 저장 장치로 보내도록 요청하고 완료를 기다리는 호출 |
| 평균 지연(await) | 줄 서서 기다린 시간과 처리 시간 | 블록 장치가 요청을 완료하기까지 걸린 평균 시간(ms) |

## 2. 구조

**그림 03-1. 물리 구조: 같은 크기를 서로 다른 경로로 쓰기**

```mermaid
flowchart TB
    subgraph H["Linux"]
    P["Python"] -->|"버리기"| N["/dev/null"]
    P -->|"임시 파일에 쓰기"| C["/tmp 파일시스템"]
    C -->|"블록 장치가 있으면 기록"| D[("디스크 또는 가상 장치")]
    P -.->|"두 번 읽기"| I["/proc/self/io"]
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class P,N proc
    class C,D store
    class I ctrl
```

**그림 03-2. 논리 구조: 저장 오류와 느린 저장 구별**

```mermaid
flowchart LR
    S["주문 저장 문제"] -->|"파일 생성 실패"| F["여유 블록과 아이노드"]
    S -->|"저장 시간 증가"| L["장치별 지연과 대기열"]
    L -->|"같은 시각 대조"| A["앱 동기화 시간"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class F,L,A proc
    class S ctrl
```

## 3. 동작 흐름

**그림 03-3. 동작 흐름: 두 누적값의 차이를 각각 재는 순서**

```mermaid
sequenceDiagram
    autonumber
    participant P as Python
    participant K as 커널
    participant D as 파일시스템
    P->>K: 쓰기 전 프로세스 통계
    P->>K: 256KiB 쓰기
    alt 임시 파일
    K->>D: 동기화 요청
    D-->>K: 완료
    else 버리기 장치
    Note over K: 데이터 폐기
    end
    P->>K: 같은 통계 다시 읽기
```

프로세스가 성공적으로 쓴 바이트는 `wchar`에 누적됩니다. `write_bytes`는 그 프로세스 때문에 저장 계층으로 내려가는 것으로 집계된 양입니다. 페이지를 변경할 때 미리 잡힐 수 있어서 이 값으로 장치의 실제 완료 시각을 알 수는 없습니다.

## 4. 기능 한눈에

| 질문 | 도구 또는 명령 | 읽을 값 |
| --- | --- | --- |
| 어느 경로가 찼나요? | `df -h /tmp` | `Avail`과 마운트 위치 |
| 작은 파일을 더 만들 수 있나요? | `df -i /tmp` | `IFree`와 `IUse%` |
| 어느 장치가 밀렸나요? | `iostat -xz -y 1 3` | `r_await`·`w_await`(ms), `aqu-sz`(평균 대기열 길이), `%util`(요청 처리 중인 시간 비율) |
| 어느 작업이 썼나요? | `pidstat -d -p PID 1 3` | `kB_wr/s`를 해당 PID의 작업 시각과 대조 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　저장 장치의 동시 요청 수 → 여유 용량과 요청 대기 시간

1. **Skydive에 요청** “이 실습에서 ‘저장 장치의 동시 요청 수’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 3-1. 실제로 쓰는 경로부터’입니다.
3. **결과 확인** **여유 용량과 요청 대기 시간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 여유 공간 1GiB인데 파일 생성이 실패하면요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 3-1. 실제로 쓰는 경로부터

저장소가 있는 폴더와 `/tmp`가 다른 장치일 수도 있습니다. 아래 결과에서 두 경로가 있는 행의 첫 열을 비교하세요.

```bash
LC_ALL=C df -h . /tmp
LC_ALL=C df -i . /tmp
LC_ALL=C df -T /tmp
```

예를 들어 사용량이 40%여도 `IFree=0`이면 고정된 아이노드를 모두 썼을 수 있습니다. 공간과 아이노드가 충분한데도 파일을 만들 수 없다면 사용자 할당량, 읽기 전용 여부와 실제 오류 문구를 확인합니다.

### LAB 3-2. 쓰기 두 번, 같은 값은 어느 쪽일까요?

`/tmp`에 여유가 있을 때만 실행합니다. 임시 파일 하나를 열어 256KiB를 쓰고 동기화한 뒤 닫으면서 정리합니다. 캐시를 비우거나 디스크를 채울 필요가 없습니다.

```bash
source observability/linux-monitoring/labs/env.sh
orders_lab writes
```

<!-- lab: expect -->
```text
null wchar_delta=262144
file wchar_delta=262144
```

WSL2의 ext4에서 `write_bytes_delta`는 각각 0과 262,144였습니다. `/tmp`가 메모리 기반인 `tmpfs`라면 두 번째 값도 0일 수 있습니다. 이때는 앞에서 확인한 파일시스템 종류까지 답에 적습니다.

### LAB 3-3. 장치 지연 읽기

`sysstat`가 설치돼 있으면 부팅 이후 평균을 건너뛰고 1초씩 세 번 읽습니다. 활동이 없는 장치는 `-z` 때문에 빠집니다.

```bash
if command -v iostat >/dev/null; then
    LC_ALL=C iostat -xz -y 1 3
else
    echo '아래의 장치 기록으로 연습하세요.'
fi
```

다음은 같은 장치를 관찰했다고 가정한 연습 기록입니다.

| 비교 항목 | 정상 | 지연 |
| --- | --- | --- |
| 초당 쓰기 | 100 | 100 |
| w_await | 2ms | 45ms |
| aqu-sz | 0.2 | 4.5 |
| 주문 저장 시간 | 5ms | 51ms |

초당 쓰기 수가 같은데 대기열과 지연이 함께 늘었습니다. 이 장치를 주문 파일이 사용하는지, 같은 시점에 앱도 동기화를 기다렸는지 확인해야 두 현상을 연결할 수 있습니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 가상 디스크 | 게스트와 실제 장치는 다름 | 마운트와 장치 이름부터 맞추기 |
| SSD 등 병렬 장치 | `%util` 100%에도 처리 여력 가능 | 처리량·평균 지연·대기열 함께 보기 |
| 평균값 | 드문 지연이 가려짐 | [eBPF 지연 분포](../../ebpf/lessons/02-bcc-tools.md)로 확장 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 장치 행이 비어 있음 | 해당 초에 활동이 없음 | `iostat -x -y 1 3`으로 재확인 |
| `IFree`가 대시로 표시됨 | 파일시스템별 제공 차이 | `df -T /tmp` 확인 |
| `write_bytes_delta`가 예상과 다름 | 메모리 파일시스템 또는 할당 방식 | `wchar_delta`와 파일시스템 종류 기록 |

## 확인 문제

1. 여유 공간 1GiB인데 파일 생성이 실패하면요?
2. `wchar`가 1MiB 증가하면 디스크에도 그만큼 기록됐나요?
3. `w_await`에 대기 시간이 들어가나요?

<details markdown="1">
<summary>답과 해설</summary>

1. 해당 경로에서 아이노드·할당량·권한과 오류를 확인합니다.
2. 버리기 장치에도 쓸 수 있습니다. 저장 계층의 집계는 별개입니다.
3. 대기와 처리 시간을 합한 쓰기 요청의 평균입니다.

</details>

이번에는 파일 대신 소켓에 바이트를 보냅니다. [04 TCP와 응답 시간](04-network.md) →
