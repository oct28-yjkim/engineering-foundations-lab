# 04. 연결은 됐는데 왜 답이 안 올까요?

← [03 디스크 용량과 지연](03-storage.md) · [Linux 모니터링](../README.md) · [05 자원 압박과 cgroup](05-pressure.md) →

고객은 주문 내역을 기다리는데 서버에는 이미 연결이 하나 보입니다. “연결됐으니 답도 갔겠죠?” 여기에는 서로 다른 두 시점이 있습니다. 프로그램이 통신할 길을 열고 나서야 합계를 요청합니다. 그 사이에서 사진 한 장을 찍듯 소켓 상태를 확인해 봅시다.

[용어 사전](../glossary.md) · [ss](https://man7.org/linux/man-pages/man8/ss.8.html) · [TCP](https://man7.org/linux/man-pages/man7/tcp.7.html) · [인터페이스 통계](https://docs.kernel.org/networking/statistics.html)

이 강의를 마치면 다음 두 가지를 할 수 있습니다.

- 같은 포트의 연결 대기 소켓과 이미 연결된 소켓을 구별합니다.
- 연결 시간, 요청 이후의 시간, 인터페이스 전송량으로 알 수 있는 범위를 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 소켓(socket) | 통화 단말 | 프로그램이 운영체제를 통해 데이터를 주고받는 통신 끝점 |
| 포트(port) | 구내 전화 내선 | 같은 IP 주소에서 어떤 서비스로 연결할지 구분하는 번호 |
| TCP | 순서를 맞춰 받는 우편 | 두 끝점 사이에서 순서와 재전송을 관리하는 바이트 스트림 통신 방식 |
| LISTEN / ESTAB | 전화 받기 대기 / 통화 연결 | 새 연결을 받는 소켓과 연결이 성립된 소켓의 상태 |

## 2. 구조

**그림 04-1. 물리 구조: 외부 접속 없이 만드는 TCP 연결**

```mermaid
flowchart TB
    subgraph H["같은 Linux의 127.0.0.1"]
    C["요청 소켓<br/>임시 포트"] -->|"연결 요청"| L["대기 소켓<br/>서버 포트"]
    L -.->|"연결 수락"| S["연결된 소켓<br/>같은 서버 포트"]
    S -->|"응답"| C
    T["ss"] -.->|"상태 조회"| S
    end
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class C,L,S proc
    class T ctrl
```

**그림 04-2. 논리 구조: 측정하는 구간과 측정 밖의 시간**

```mermaid
flowchart LR
    A["연결 시작"] -->|"connect_ms"| B["연결 완료"]
    B -->|"수락과 관찰"| C["요청 전송"]
    C -->|"reply_ms"| D["응답 수신 완료"]
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class A,B,C,D proc
```

## 3. 동작 흐름

**그림 04-3. 동작 흐름: 연결을 수락한 뒤 요청 보내기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 요청 코드
    participant S as 서버 코드
    participant T as ss
    C->>S: TCP 연결
    S-->>C: 수락
    T->>S: 서버 포트의 소켓 조회
    S-->>T: LISTEN과 ESTAB
    C->>S: 주문 내역 요청
    Note over S: 응답 전 약 120ms 대기
    S-->>C: 3건 18000원
```

연결할 때마다 Linux에 빈 포트를 배정받습니다. 서버는 연결을 받은 후에도 다음 연결을 기다릴 수 있습니다. `ss`는 첫 요청을 보내기 직전에 실행하고 관찰 비용은 응답 시간에서 뺍니다. 실제 응답은 이미 연결된 소켓을 통해 나갑니다.

## 4. 기능 한눈에

| 질문 | 도구 또는 명령 | 읽을 값 |
| --- | --- | --- |
| 내 실습의 연결만 보려면? | `ss -nta sport = :포트번호` | 숫자 주소와 TCP의 모든 상태. 실제 번호는 실습 코드가 지정 |
| 양쪽이 데이터를 읽었나요? | `ESTAB` 행의 `Recv-Q`와 `Send-Q` | 읽지 않은 바이트와 아직 확인받지 못한 바이트 |
| 인터페이스 전송량은? | `/sys/class/net/lo/statistics/tx_bytes` | 현재 네트워크 공간에서 루프백으로 전송한 누적 바이트 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　연결과 응답 시작 시각 → 연결 후 기다린 구간

1. **Skydive에 요청** “이 실습에서 ‘연결과 응답 시작 시각’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 4-1. 한 포트에서 두 줄 찾기’입니다.
3. **결과 확인** **연결 후 기다린 구간**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** ESTAB은 주문 합계가 맞다는 뜻인가요?

실행기 계획 · 출력 대조 1 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

### LAB 4-1. 한 포트에서 두 줄 찾기

연결이 생긴 뒤 닫히기 전까지 직접 타이밍을 맞출 필요가 없습니다. [실습 코드](../labs/orders.py)가 첫 연결을 열어 둔 채 `ss`를 호출합니다.

```bash
source observability/linux-monitoring/labs/env.sh
orders_lab sockets
```

<!-- lab: expect -->
```text
orders=3 total=18000 ok=3/3
```

실측한 두 행에서 주소와 상태만 골랐습니다. 포트는 실행마다 달라집니다.

| 상태 | 이쪽 주소 | 상대 주소 |
| --- | --- | --- |
| LISTEN | 127.0.0.1:49571 | 0.0.0.0:* |
| ESTAB | 127.0.0.1:49571 | 127.0.0.1:53372 |

첫 행의 `0.0.0.0:*`는 **상대 주소** 칸입니다. 실제로 기다리는 주소는 왼쪽의 `127.0.0.1`입니다. `LISTEN`의 두 큐는 연결 대기 건수와 한도이므로 `ESTAB`의 바이트 수처럼 읽지 않습니다.

### LAB 4-2. 전송량이 답을 대신할 수 있을까요?

다시 정상 요청 세 번을 보내고 루프백 송신량이 얼마나 바뀌는지 재 봅니다.

```bash
counter=/sys/class/net/lo/statistics/tx_bytes
if [[ -r "$counter" ]]; then
    before=$(<"$counter")
    orders_lab normal
    after=$(<"$counter")
    echo "lo_tx_delta_bytes=$((after - before))"
else
    echo 'lo 통계 없음. 첫 실습의 시간 두 개를 비교하세요.'
fi
```

이 수에는 연결 과정과 다른 로컬 통신도 들어갈 수 있습니다. 3으로 나눠서 한 요청의 본문 크기라고 할 수 없습니다. 이번에는 앞선 B의 시간과 비교해 보세요. 한 실행에서 연결은 0.028ms, 요청 이후는 120.222ms였습니다. **연결 이후가 길었고**, 미리 넣어 둔 대기가 그 구간에 있습니다. 운영 환경이라면 서버 처리 시간과 재전송 기록을 더 확인합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 숫자 주소와 로컬 통신 | 이름 조회·암호화·외부 경로가 없음 | 실제 서비스는 [요청 경로](../../../service-network/basics/00-request-path.md)를 나눠 측정 |
| 한 시점의 큐 | 순간적으로 0이어도 이후 지연 가능 | 반복 관찰하고 앱 기록과 대조 |
| 세 요청의 중앙값 | 소켓 사진은 첫 연결만 | 특정 연결의 시간으로 단정하지 않기 |

## 7. 문제 해결

| 증상 | 가능한 원인 | 확인 방법 |
| --- | --- | --- |
| 다시 `ss`를 치면 비어 있음 | 이미 연결 종료 | `orders_lab sockets` 안의 출력 읽기 |
| 포트가 예시와 다름 | 운영체제가 자동 선택 | 내 출력의 같은 로컬 포트 두 줄 비교 |
| `ss` 없음 | 도구 누락 | `command -v ss`와 [준비물](../README.md#실습-준비) 확인 |

## 확인 문제

1. `ESTAB`은 주문 합계가 맞다는 뜻인가요?
2. `LISTEN`과 `ESTAB`에서 `Recv-Q` 단위가 같나요?
3. 연결이 빠르면 네트워크 문제를 모두 제외할 수 있나요?

<details markdown="1">
<summary>답과 해설</summary>

1. TCP 연결이 성립됐다는 뜻입니다. 결과는 응답을 받아 대조합니다.
2. 대기 중인 연결 수와 읽히지 않은 바이트로 다릅니다.
3. 응답 전송 중 손실이나 서버 쪽 지연이 남습니다.

</details>

연결을 받고도 프로그램이 실행 기회를 얻지 못할 수 있습니다. [05 자원 압박과 cgroup](05-pressure.md) →
