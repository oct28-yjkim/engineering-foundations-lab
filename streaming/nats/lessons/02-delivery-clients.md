# 02. 전달 패턴·클라이언트 딥다이브 — 팬아웃·큐 그룹·요청 응답과 느린 구독자

[← 01 Core 서버·서브젝트](01-architecture-subjects.md) · [학습 순서](../learning-path.md) · [다음: 03 스트림·발행 →](03-streams-publishing.md)

[용어 사전](../glossary.md) · [공식 문서: Queue Groups](https://docs.nats.io/nats-concepts/core-nats/queue) · [Request-Reply](https://docs.nats.io/nats-concepts/core-nats/reqreply) · [Slow Consumers](https://docs.nats.io/running-a-nats-service/nats_admin/slow_consumers)

같은 메시지를 구독자 모두가 받아야 할 때도 있고, 여러 작업자 중 하나만 처리해야 할 때도 있습니다. Core NATS에서 일반 구독과 큐 그룹의 수신 건수를 비교하고 응답받을 주소를 붙여 요청도 보내 봅니다.

이 강의를 마치면:

- 같은 10건을 일반 구독자는 각자 10건, 큐 그룹은 합쳐서 10건 받는 것을 확인합니다.
- 요청·응답에서 "응답자 없음"(즉시 실패)과 "시간 초과"(응답자가 처리했을 수도 있음)를 구별합니다.
- 구독자 대기열 한도를 넘겨 메시지가 버려지는 느린 구독자 상황을 재현하고 숫자로 셉니다.
- `drain()`과 `close()`가 처리 중인 메시지를 어떻게 다르게 다루는지 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 팬아웃(fan-out) | 단체 문자 | 조건에 맞는 일반 구독마다 같은 메시지를 한 건씩 보내는 방식 |
| 큐 그룹(queue group) | 콜센터 상담원 대기열 | 같은 이름으로 묶인 구독자 중 메시지 하나를 받을 구독자 하나를 서버가 선택하는 방식 |
| 요청·응답(request-reply) | 전화 문의 | 메시지에 응답받을 주소를 적어 보내고 해당 주소로 답을 기다리는 방식 |
| inbox | 내 전용 회신 주소 | 클라이언트마다 만든 고유 서브젝트. 응답은 여기로 옴 |
| no responders | "없는 번호입니다" | 요청 서브젝트에 구독자가 하나도 없을 때 서버가 즉시 보내는 503 상태 메시지 |
| 시간 초과(timeout) | 신호는 가는데 안 받음 | 정한 시간 안에 응답이 없음. 응답자가 이미 처리했을 수도 있음 |
| 느린 구독자(slow consumer) | 우편함이 꽉 찬 집 | 메시지를 처리하는 속도보다 받는 속도가 빨라 대기열이 넘친 구독자 |
| 대기열 한도(pending limit) | 우편함 크기 | 클라이언트가 처리 전 메시지를 쌓아 두는 상한. nats-py 기본 524,288건·128MiB |
| drain | 영업 종료 안내 후 남은 손님 응대 | 새 메시지를 그만 받고, 이미 받은 메시지는 처리한 뒤 연결을 닫음 |
| 재연결(reconnect) | 다른 지점으로 다시 전화 | 연결이 끊기면 서버 목록을 돌며 다시 접속. 끊긴 동안 온 Core 메시지는 받지 못함 |

## 2. 구조

**그림 2-1. 물리 구조: 큐 그룹 작업자와 클라이언트 내부 대기열**

```mermaid
flowchart TB
    subgraph HOST["내 컴퓨터 127.0.0.1"]
        PUB["발행 프로세스<br/>nt pub jobs"]
        subgraph SRV["nats-server :4222"]
            ROUTE["서브젝트 매칭<br/>+ 큐 그룹 선택"]
            OUTB["연결별 쓰기 버퍼<br/>최대 64MiB"]
        end
        subgraph W1["작업자 프로세스 1"]
            Q1[("구독 대기열<br/>pending limit")]
            CB1["콜백 처리"]
        end
        subgraph W2["작업자 프로세스 2"]
            Q2[("구독 대기열<br/>pending limit")]
            CB2["콜백 처리"]
        end
    end
    PUB -->|"PUB jobs"| ROUTE
    ROUTE -->|"workers 그룹 중 1명"| OUTB
    OUTB -->|"TCP MSG"| Q1
    OUTB -->|"TCP MSG"| Q2
    Q1 -->|"꺼내 처리"| CB1
    Q2 -->|"꺼내 처리"| CB2
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class ROUTE,OUTB,CB1,CB2 proc
    class Q1,Q2 store
    class PUB ext
```

| 구성 요소 | 하는 일 | 넘치면 |
| --- | --- | --- |
| 서버 쓰기 버퍼 | 연결마다 보낼 메시지를 쌓음(`max_pending` 64MiB, `write_deadline` 10초) | 서버가 그 연결을 **느린 구독자로 끊음**. `/varz`의 `slow_consumers`가 1 증가 |
| 클라이언트 구독 대기열 | 소켓에서 읽은 메시지를 콜백이 꺼낼 때까지 보관 | 라이브러리가 **새 메시지를 버리고** 오류 콜백에 `SlowConsumerError` 알림. 연결은 유지 |
| 콜백 | 메시지 하나씩 처리(nats-py는 구독마다 순서대로 하나씩) | 콜백이 느리면 대기열이 참 |

**그림 2-2. 논리 구조: 세 가지 전달 방식**

```mermaid
flowchart LR
    M["메시지 1건<br/>서브젝트 jobs"] -->|"팬아웃: 모두에게 복사"| S1["일반 구독 A"]
    M -->|"팬아웃"| S2["일반 구독 B"]
    M -->|"큐 그룹: 그룹당 1명"| QG["큐 그룹 workers<br/>W1 · W2 중 하나"]
    REQ["요청<br/>reply=_INBOX.x"] -->|"요청 전달"| RS["응답자 svc<br/>(큐 그룹이면 1명)"]
    RS -->|"응답을 _INBOX.x로 발행"| REQ
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class QG ctrl
```

**핵심 규칙:** 일반 구독과 큐 그룹은 동시에 섞일 수 있습니다. 메시지 하나는 일반 구독 **각각**에 한 번, 큐 그룹 **각각**에서 한 명에게 한 번 전달됩니다. 큐 그룹은 서버에 설정할 것이 없고, 구독할 때 그룹 이름을 붙이면 생깁니다. 작업자를 늘리면 바로 분산되지만 **누가 받을지는 무작위**이고 고르게 나뉜다는 보장은 없습니다.

## 3. 동작 흐름

**그림 2-3. 동작 흐름: 요청·응답의 세 가지 결과**

```mermaid
sequenceDiagram
    autonumber
    participant C as 요청자
    participant S as nats-server
    participant R as 응답자 (svc.echo 구독)
    C->>S: SUB _INBOX.abc (회신 주소 준비)
    C->>S: PUB svc.echo reply=_INBOX.abc "hi"
    alt 응답자 있음
        S->>R: MSG svc.echo reply=_INBOX.abc
        R->>S: PUB _INBOX.abc "svc:hi"
        S-->>C: MSG _INBOX.abc "svc:hi"
    else 구독자 없음
        S-->>C: 503 No Responders (즉시)
    else 응답자가 느림
        S->>R: MSG svc.echo
        Note over C: timeout 경과 → 요청자는 실패로 처리
        R->>S: 늦은 응답 (아무도 안 받음)
    end
```

1. 요청자는 자기 inbox를 구독해 두고, 요청 메시지에 그 inbox를 응답 주소로 붙여 발행합니다. nats-py는 inbox 구독 하나를 만들어 여러 요청이 나눠 씁니다.
2. 응답자는 받은 메시지의 응답 주소로 그냥 발행합니다. 응답도 평범한 Core 메시지입니다.
3. 구독자가 하나도 없으면 서버가 헤더 `NATS/1.0 503`만 있는 메시지를 즉시 돌려줍니다(헤더를 지원하는 클라이언트만). 라이브러리는 이것을 `NoRespondersError`로 바꿉니다.
4. **시간 초과는 "실패했다"가 아니라 "모른다"입니다.** 응답자가 처리하고 늦게 응답했을 수 있으므로, 같은 요청을 다시 보낼 때는 응답자 쪽에서 중복을 걸러야 합니다(04강의 멱등 처리).

**그림 2-4a. 상태 변화: 연결이 끊긴 뒤 재접속할 때**

```mermaid
stateDiagram-v2
    state "연결됨" as OK
    state "재연결 중" as RETRY
    state "닫힘" as CLOSED
    [*] --> OK: INFO · CONNECT · PONG
    OK --> RETRY: TCP 단절 또는 PING 무응답
    RETRY --> OK: 재접속 후 구독 복원
    RETRY --> CLOSED: 재시도 소진
```

이 예에서는 PING에 두 번 응답이 없으면 서버 목록에서 다시 연결할 곳을 찾습니다. nats-py의 기본 재시도 간격은 2초, 횟수는 60회입니다.

**그림 2-4b. 상태 변화: 앱이 직접 연결을 닫을 때**

```mermaid
stateDiagram-v2
    state "연결됨" as OK
    state "대기열 처리 중" as WAIT
    state "닫힘" as CLOSED
    OK --> WAIT: drain()
    WAIT --> CLOSED: 처리 완료
    OK --> CLOSED: close()
```

`drain()`은 남은 작업을 처리할 시간을 줍니다. 기본 한도는 30초입니다. `close()`는 바로 닫습니다.

재연결하면 라이브러리가 구독을 서버에 다시 등록하고, 끊긴 동안 발행하려던 메시지는 재연결 버퍼(nats-py 기본 2MiB)에 쌓았다가 보냅니다. 하지만 **끊긴 동안 다른 사람이 보낸 Core 메시지는 서버가 저장하지 않으므로 받을 방법이 없습니다.** 클러스터에서 재연결은 05강 LAB에서 봅니다.

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 이 코스 명령 | nats-py API |
| --- | --- | --- | --- |
| 팬아웃 구독 | 맞는 메시지 전부 받기 | `nt sub 서브젝트` | `nc.subscribe(subj, cb=...)` |
| 큐 그룹 | 그룹 안에서 한 명만 | `nt sub 서브젝트 --queue 그룹` | `nc.subscribe(subj, queue="그룹")` |
| 요청 | 응답 하나 기다리기 | `nt req 서브젝트 데이터 --timeout 2` | `await nc.request(subj, data, timeout=2)` |
| 응답자 | 받은 메시지의 응답 주소로 회신 | `nt reply 서브젝트 [--queue 그룹]` | `await msg.respond(data)` |
| 대기열 한도 | 느린 구독자 판정 기준 | `nt slow --limit N` | `subscribe(..., pending_msgs_limit=N, pending_bytes_limit=B)` |
| drain | 처리 중인 것 마치고 닫기 | `nt drain 서브젝트` | `await nc.drain()`, `await sub.drain()` |
| 재연결 | 끊기면 다시 접속 | `nt sub --reconnect` | `connect(max_reconnect_attempts=, reconnect_time_wait=)` |
| 서버 쪽 느린 구독자 수 | 서버가 끊은 연결 수 | `mon /varz '.slow_consumers'` | — |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　개별 구독과 큐 그룹 구성 → 작업자별로 전달된 건수

1. **Skydive에 요청** “이 실습에서 ‘개별 구독과 큐 그룹 구성’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 2-1. 팬아웃과 큐 그룹 비교’입니다.
3. **결과 확인** **작업자별로 전달된 건수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 일반 구독 2개와 큐 그룹 2개(각 작업자 3명)가 같은 서브젝트를 구독할 때, 메시지 1건은 총 몇 번 전달되나요?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source streaming/nats/labs/env.sh
lab_up > /dev/null
nats_reset
```

### LAB 2-1. 팬아웃과 큐 그룹 비교

일반 구독자 2개(`fanA`, `fanB`)와 큐 그룹 `workers` 작업자 2개(`q1`, `q2`)를 띄우고 10건을 보냅니다.

```bash
bgrun fanA nt sub jobs --timeout 3 --tag fanA
bgrun fanB nt sub jobs --timeout 3 --tag fanB
bgrun q1 nt sub jobs --queue workers --timeout 3 --tag q1
bgrun q2 nt sub jobs --queue workers --timeout 3 --tag q2
nt pub jobs 'job-{i}' --count 10
bgwait fanA | tail -1; bgwait fanB | tail -1
bgwait q1 > /tmp/q1.log; bgwait q2 > /tmp/q2.log
tail -1 /tmp/q1.log; tail -1 /tmp/q2.log
cat /tmp/q1.log /tmp/q2.log | grep -c 'jobs: job-' | sed 's/^/큐 그룹 합계: /'
```

예상 출력:

<!-- lab: expect -->
```text
보냄 10건 → jobs
[fanA] 받음 10건
[fanB] 받음 10건
...
큐 그룹 합계: 10
```

일반 구독자는 각자 10건씩, 큐 그룹은 둘이 합쳐 10건입니다. q1·q2가 몇 건씩 나눠 받는지는 실행할 때마다 다릅니다(서버가 무작위로 고름). **메시지 하나가 큐 그룹 안에서 두 번 전달되지는 않지만, 작업자가 처리 중에 죽으면 그 메시지는 그대로 사라집니다.** 재처리가 필요하면 JetStream 소비자(04강)를 씁니다.

### LAB 2-2. 요청·응답 — 성공, 응답자 없음, 시간 초과

<!-- lab: allow-fail -->
```bash
bgrun r1 nt reply svc.echo --count 1 --tag svc
nt req svc.echo hi
bgwait r1
nt req svc.nobody hi
```

예상 출력:

<!-- lab: expect -->
```text
응답: svc:hi
[svc] 응답 1건
오류: no responders — 이 서브젝트를 구독한 응답자가 없음(서버가 즉시 503 상태로 알림)
```

응답자가 없을 때는 시간 초과(2초)를 기다리지 않고 바로 실패합니다. 이제 처리에 2초 걸리는 응답자에게 1초만 기다리는 요청을 보냅니다.

<!-- lab: allow-fail -->
```bash
bgrun slow nt reply svc.slow --count 1 --delay 2 --tag slow-svc
nt req svc.slow order-42 --timeout 1
bgwait slow
```

예상 출력:

<!-- lab: expect -->
```text
오류: 시간 초과 — 1.0s 안에 응답 없음(응답자는 있었을 수도 있음)
[slow-svc] 응답 1건
```

요청자는 실패로 보았지만 응답자는 `order-42`를 **처리하고 응답까지 보냈습니다**(응답 1건). 요청자가 같은 주문을 새 요청으로 다시 보내면 업무가 두 번 실행됩니다. 재시도하는 요청에는 업무 키(주문 번호)를 넣고 응답자가 이미 처리한 키인지 확인해야 합니다.

### LAB 2-3. 응답자 여러 명을 큐 그룹으로

응답자 둘을 같은 큐 그룹으로 띄우고 요청 6번을 보냅니다. 각 요청에 응답은 **한 번만** 옵니다.

```bash
bgrun ra nt reply svc.calc --queue calc --timeout 3 --tag A
bgrun rb nt reply svc.calc --queue calc --timeout 3 --tag B
for i in 1 2 3 4 5 6; do nt req svc.calc "q$i"; done > /tmp/calc.log
wc -l < /tmp/calc.log | sed 's/^/응답 수: /'
sed 's/응답: //; s/:q[0-9]//' /tmp/calc.log | sort -u | paste -sd' ' | sed 's/^/응답한 서비스: /'
bgwait ra > /dev/null; bgwait rb > /dev/null
```

예상 출력:

<!-- lab: expect match=regex -->
```text
응답 수: 6
응답한 서비스: (A|B)( B)?
```

요청마다 A나 B 중 하나만 응답합니다. 큐 그룹이 없는 응답자 둘이었다면 둘 다 응답하고, 요청자는 먼저 온 하나만 받고 나머지는 버립니다.

### LAB 2-4. 느린 구독자 — 대기열이 넘치면 버린다

`nt slow`는 한 프로세스 안에서 구독자(처리 10ms, 대기열 한도 10건)와 발행자를 만들고 1,000건을 빠르게 보냅니다.

```bash
nt slow fast.ticks --limit 10 --publish 1000
mon /varz '{slow_consumers}'
```

예상 출력:

<!-- lab: expect -->
```text
보냄 1000건, 대기열 한도 10건
...
처리+버림+남음 = 1000 (보낸 수와 같아야 함)
{"slow_consumers":0}
```

대부분이 클라이언트 대기열에서 버려졌습니다. 서버는 이 메시지들을 소켓으로 정상 전달했으므로 서버의 `slow_consumers`는 0입니다. **버림이 클라이언트에서 일어났는지(오류 콜백의 SlowConsumerError), 서버에서 일어났는지(연결이 끊기고 `/varz`의 `slow_consumers` 증가)를 구분해야** 원인을 찾을 수 있습니다. 대처는 대기열 한도를 무작정 늘리는 것이 아니라 처리를 빠르게 하거나, 큐 그룹으로 작업자를 늘리거나, 잃으면 안 되는 흐름은 JetStream으로 옮기는 것입니다.

### LAB 2-5. drain과 close

구독자가 메시지 5건을 받은 직후(각 50ms 처리) 연결을 정리합니다.

```bash
nt drain work.items --publish 5
nt drain work.items --publish 5 --close
```

예상 출력:

<!-- lab: expect match=regex -->
```text
drain: 보냄 5건, 처리 완료 5건
close: 보냄 5건, 처리 완료 [0-4]건
```

`drain()`은 구독을 먼저 해제해 새 메시지를 막고, 이미 받은 메시지를 모두 처리한 뒤 닫습니다. `close()`는 대기열에 남은 메시지를 버립니다. 서비스를 배포·종료할 때는 drain을 씁니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| Core는 최대 한 번 전달 | 저장·재전달이 없음 | 잃으면 안 되면 JetStream(03·04강) |
| 큐 그룹 분배는 무작위 | 서버가 그룹 멤버 중 임의로 고름 | 고른 분배·순서 보장이 필요하면 JetStream 소비자의 작업 분배 |
| 요청 시간 초과 ≠ 미처리 | 응답이 늦거나 유실됐을 수 있음 | 업무 키로 멱등 처리, 재시도 횟수 상한 |
| no responders는 헤더 지원 클라이언트만 | 503 상태를 헤더로 전달 | 오래된 클라이언트는 시간 초과로만 보임 |
| 클라이언트 대기열 기본 524,288건·128MiB(nats-py) | 메모리 보호 | 한도를 늘리기보다 처리량을 늘림. 오류 콜백을 꼭 등록 |
| 서버 쓰기 버퍼 64MiB·10초 | 느린 연결 하나가 서버 메모리를 잡아먹지 않게 | 넘으면 서버가 끊음. `/varz` `slow_consumers`와 서버 로그로 감시 |
| 끊긴 동안 온 Core 메시지는 복구 불가 | 서버가 보관 안 함 | 재연결 콜백에서 상태를 다시 맞추는 로직, 또는 JetStream |
| 콜백은 구독마다 순서대로 하나씩 | nats-py의 구독별 처리 태스크 | 오래 걸리는 처리는 별도 태스크·작업자로 넘김 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `SlowConsumerError`가 쏟아짐 | 콜백 처리 속도 < 수신 속도 | 오류 콜백 로그, 구독 `pending_msgs` |
| 연결이 주기적으로 끊기고 서버 로그에 `Slow Consumer Detected` | 서버 쓰기 버퍼 초과 또는 쓰기 10초 초과 | `mon /varz '.slow_consumers'`, `mon '/connz?sort=pending_bytes'` |
| 요청이 매번 시간 초과 | 응답자가 응답 주소를 무시하거나 처리 시간이 timeout보다 김 | 응답자 쪽 로그, `nt req --show-time`으로 지연 측정 |
| 요청에 응답이 두 번 처리됨 | 응답자가 큐 그룹 없이 여러 개 | 응답자 구독에 같은 `--queue` 이름 |
| 배포 때마다 메시지 몇 건이 사라짐 | 종료 시 `close()` | 종료 신호에서 `drain()` 호출 |

## 확인 문제

1. 일반 구독 2개와 큐 그룹 2개(각 작업자 3명)가 같은 서브젝트를 구독할 때, 메시지 1건은 총 몇 번 전달되나요?
2. `NoRespondersError`와 시간 초과는 재시도 판단에서 어떻게 다른가요?
3. LAB 2-4에서 서버의 `slow_consumers`가 0인데도 메시지가 버려진 이유는?
4. 서비스 재배포 중 메시지 유실을 줄이려면 무엇을 바꿔야 하나요?

<details>
<summary>답 보기</summary>

1. 4번입니다. 일반 구독마다 1번(2번), 큐 그룹마다 작업자 한 명에게 1번(2번).
2. no responders는 받은 사람이 없다는 확실한 신호라 바로 재시도해도 업무 중복 위험이 없습니다. 시간 초과는 응답자가 처리했을 수 있으므로 업무 키로 중복을 막은 뒤에만 재시도합니다.
3. 서버는 소켓으로 정상 전달했고, 버림은 클라이언트 라이브러리의 구독 대기열(한도 10건)에서 일어났기 때문입니다.
4. 종료 시 `drain()`을 호출하고, 큐 그룹 작업자를 여러 개 두어 한 명이 내려가도 다른 작업자가 받게 합니다. 하나도 잃으면 안 되면 JetStream 소비자로 바꿉니다.

</details>
