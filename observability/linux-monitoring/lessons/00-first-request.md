# 00. 주문은 세 건인데 왜 답이 늦을까요?

← [실습 준비](../README.md#실습-준비) · [Linux 모니터링](../README.md) · [01 CPU와 실행 대기](01-cpu.md) →

주문 내역에 3,000원, 5,000원, 10,000원이 있습니다. 합계는 18,000원입니다. 그런데 같은 화면을 여는 데 어제는 1밀리초도 안 걸렸고 오늘은 120밀리초가 걸렸다고 해 봅시다. 서버가 계산할 일이 많아졌을까요?

아래 두 줄은 이 실습을 실행한 기록에서 반올림한 값입니다. **손님이 기다린 시간**과 **프로그램이 CPU에서 실행된 시간**을 각각 손가락으로 짚어 보세요.

| 비교 항목 | 조회 A | 조회 B |
| --- | --- | --- |
| 주문 | 3건 | 3건 |
| 합계 | 18,000원 | 18,000원 |
| 기다린 시간 | 120.12ms | 120.21ms |
| CPU에서 실행된 시간 | 120.11ms | 0.14ms |

B에서 프로그램은 약 120ms 동안 무엇을 했을까요? CPU에서 실행된 시간이 아주 짧다는 것까지는 보입니다. 잠시 잠들었는지, 실행할 차례를 기다렸는지, 다른 곳에 보낸 요청이 늦었는지는 아직 모릅니다. 이번 시간에는 **평소의 값부터** 직접 재 봅니다.

[용어 사전](../glossary.md) · [Python의 두 가지 시계](https://docs.python.org/3/library/time.html) · [Linux 부하 평균](https://man7.org/linux/man-pages/man5/proc_loadavg.5.html)

이 강의를 마치면 다음 두 가지를 할 수 있습니다.

- 같은 주문을 세 번 조회한 뒤 건수와 금액이 모두 맞는지 확인합니다.
- 언제 어디서 무엇을 잰 값인지 적고 경과 시간과 CPU 시간을 구분합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 기준선(baseline) | 평소 출근 시간 | 같은 조건으로 정상 요청을 반복해 얻은 비교값 |
| 경과 시간(wall time) | 손님이 보는 스톱워치 | 요청을 보내기 직전부터 답을 다 받을 때까지 흐른 시간. 1초는 1,000ms |
| CPU 시간 | 직접 계산한 시간 | 프로그램이 직접 계산하거나 운영체제에 일을 맡겨 CPU를 사용한 시간의 합. 대기 시간은 빠집니다. |
| 중앙값(median) | 세 사람 중 키가 가운데인 사람 | 세 값을 정렬했을 때 두 번째 값 |
| 루프백(loopback) | 내게 쓴 편지 | 외부로 나가지 않고 같은 컴퓨터 안에서 오가는 통신. 여기서는 `127.0.0.1` |

## 2. 구조

**그림 00-1. 물리 구조: Linux 한 대에서 실행하는 주문 조회**

```mermaid
flowchart TB
    subgraph HOST["Linux 또는 WSL2"]
    subgraph APP["Python 프로세스 한 개"]
        C["요청을 보내는 코드"]
        S["합계를 계산하는 코드"]
    end
    C -->|"요청 전송"| T["로컬 TCP<br/>127.0.0.1"]
    T -->|"주문 조회"| S
    S -->|"결과 전송"| T
    T -->|"결과 수신"| C
    B["Bash 터미널"] -.->|"실행"| C
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class C,S proc
    class T ctrl
    class B ext
```

**그림 00-2. 논리 구조: 한 건의 지연에서 다음 조사로**

```mermaid
flowchart LR
    A["주문 건수와 합계"] -->|"정답 확인"| B["응답 시간 비교"]
    B -->|"CPU 시간도 증가"| C["01 계산과 실행 대기"]
    B -->|"CPU 시간이 짧음"| D["02~05 자원과 연결"]
    C -->|"시각 맞추기"| E["06~07 기록과 회복"]
    D -->|"시각 맞추기"| E
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class A,B,C,D proc
    class E ctrl
```

## 3. 동작 흐름

**그림 00-3. 동작 흐름: 연결을 마친 뒤 응답에 걸린 시간 재기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 요청 코드
    participant K as Linux TCP
    participant S as 합계 코드
    C->>K: 로컬 주소에 연결
    K-->>C: 연결 완료
    Note over C,S: 경과 시간과 CPU 시간 측정 시작
    C->>S: 주문 합계 요청
    S-->>C: 3건 18000원
    Note over C,S: 측정 종료 후 정답 대조
```

연결할 때 걸린 시간은 따로 둡니다. 연결을 받아들인 뒤 요청을 보내고, 두 시계의 시작값과 끝값을 뺍니다. 프로그램은 매번 답을 미리 정한 `3 18000`과 대조합니다. 이 과정을 세 번 반복해 시간 열마다 중앙값을 냅니다.

## 4. 기능 한눈에

| 질문 | 도구 또는 명령 | 읽을 값 |
| --- | --- | --- |
| 언제 관찰했나요? | `date -u` | 세계 협정시(UTC). 다른 기록과 맞출 기준 |
| 실행 가능한 CPU는 몇 개인가요? | `nproc` | 현재 명령이 사용할 수 있는 처리 장치 수 |
| 최근 부하는요? | `uptime` | 마지막 세 수는 1·5·15분 부하 평균 |
| 평소 주문 조회는요? | `orders_lab normal` | 연결·응답·CPU 시간과 정답 수 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　같은 주문을 처리한 두 실행 → 경과 시간과 실제 CPU 사용 시간

1. **Skydive에 요청** “이 실습에서 ‘같은 주문을 처리한 두 실행’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 0-1. 내 터미널에서 첫 조회’입니다.
3. **결과 확인** **경과 시간과 실제 CPU 사용 시간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 3건과 ok=3/3은 무엇이 다른가요?

실행기 계획 · 출력 대조 2 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 0-1. 내 터미널에서 첫 조회

[실습 준비](../README.md#실습-준비)를 따라 저장소 맨 위 폴더에서 Bash를 엽니다. 첫 줄은 이 창에 실습 명령을 불러옵니다. 준비가 됐다는 한 줄이 보이면 계속하세요.

```bash
source observability/linux-monitoring/labs/env.sh
lab_up
```

<!-- lab: expect -->
```text
OK: Linux 도구 준비 완료
```

먼저 시간을 적습니다. 마지막 줄의 값 세 개는 백분율이 아닙니다. [01강](01-cpu.md)에서 어느 작업이 이 값에 들어가는지 봅니다.

```bash
date -u +%FT%TZ
nproc
uptime
```

### LAB 0-2. 숫자 넷 중 바뀌면 안 되는 것

같은 조회를 두 묶음 실행합니다. 주문 3건과 합계 18,000원은 매번 같아야 합니다. 시간은 얼마나 달라질까요?

```bash
orders_lab normal
orders_lab normal
```

<!-- lab: expect -->
```text
orders=3 total=18000 ok=3/3
orders=3 total=18000 ok=3/3
```

한 번의 출력 예시입니다.

```text
normal   connect_ms=0.020 reply_ms=0.040 cpu_ms=0.039 orders=3 total=18000 ok=3/3
```

`connect_ms`는 연결, `reply_ms`는 요청부터 답을 다 받기까지, `cpu_ms`는 그동안 이 프로그램이 CPU를 쓴 시간입니다. `ok=3/3`은 조회 세 번이 모두 맞았다는 뜻입니다. 한 번에 담긴 주문 수도 우연히 3입니다.

두 줄의 `reply_ms`가 0.04와 0.08이라면 두 배 차이지만 실제 차이는 0.04ms입니다. **내 기준선은 ‘UTC 시각 / Linux 또는 WSL2 / 3건·18,000원 / 두 묶음의 응답 시간’ 한 줄**로 남기세요. 다음에는 같은 주문에 계산만 더해 봅니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 세 번의 중앙값 | 느린 한 건이 가려짐 | 세 값이 1·2·900ms라면 중앙값은 2ms. 꼬리 지연은 별도 표본으로 확인 |
| 한 프로세스가 두 역할 수행 | CPU 시간에 양쪽 코드가 포함됨 | 실제 분리된 서버의 CPU와 구분 |
| WSL2 | Linux 가상 머신의 범위 | Windows 전체 값과 섞지 않기 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| `orders_lab: command not found` | 새 창을 열었음 | `pwd`로 루트 확인 후 첫 블록 반복 |
| `FAIL` 또는 정답 오류 | 도구 누락 또는 입력 변경 | [준비물](../README.md#실습-준비)과 `lab_check` 확인 후 진행 |
| 연결 권한 오류 | 루프백이 제한된 셸 | 개인 Linux 환경 또는 위 기록으로 연습 |

## 확인 문제

1. 3건과 `ok=3/3`은 무엇이 다른가요?
2. `reply_ms`에 연결 시간도 들어가나요?
3. B에서 디스크가 느렸다고 결론 낼 수 있나요?

<details markdown="1">
<summary>답과 해설</summary>

1. 한 응답에 담긴 주문 수와 정답을 받은 요청 횟수입니다.
2. 연결과 수락이 끝나고 나서 요청을 보낼 때부터 잽니다.
3. CPU를 쓰지 않은 이유가 여러 가지입니다. 어떤 자원을 기다렸는지 확인할 기록이 더 필요합니다.

</details>

A처럼 CPU 시간도 함께 늘었다면 어디부터 볼까요? [01 CPU와 실행 대기](01-cpu.md) →
