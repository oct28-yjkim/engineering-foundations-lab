# 01. Core 서버·프로토콜·서브젝트 딥다이브 — 이름이 곧 라우팅 규칙

[← 00 한눈에 보기](00-overview-first-message.md) · [학습 순서](../learning-path.md) · [다음: 02 전달 패턴·클라이언트 →](02-delivery-clients.md)

[용어 사전](../glossary.md) · [공식 문서: Subject-Based Messaging](https://docs.nats.io/nats-concepts/subjects) · [Client Protocol](https://docs.nats.io/reference/protocols/client)

`orders.*`를 구독했는데 `orders.eu.created`는 도착하지 않습니다. NATS는 메시지의 목적지 이름을 점으로 나눠 비교합니다. `*`는 한 부분에만 맞고 마지막에 쓰는 `>`는 한 부분 이상에 맞습니다.

이 강의를 마치면:

- bash만으로 서버에 TCP 접속해 프로토콜 명령을 직접 보내고 `MSG`를 받습니다.
- 구독 패턴 4개 × 서브젝트 5개의 매칭 결과를 손으로 예측하고 실제 수신과 비교합니다.
- `/connz`·`/subsz` 모니터링으로 서버가 기억하는 구독 목록을 읽습니다.
- 서브젝트 이름 규칙과 메시지 크기 한도(1MiB)가 어디서 막히는지 확인합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 토큰(token) | 주소의 시·구·동 한 칸 | 메시지의 목적지 이름을 점으로 나눈 각 부분. `orders.eu.created`는 세 부분입니다. |
| 와일드카드 `*` | "어느 구든" | 이름의 한 부분과 일치하는 기호. `orders.*`는 `orders.eu`에는 맞고 `orders.eu.created`에는 맞지 않습니다. |
| 와일드카드 `>` | "그 아래 전부" | 이름 끝의 한 부분 이상과 일치하는 기호. `orders.>`로 구독하면 `orders` 자체는 받지 않습니다. |
| 와일드카드 구독 | 여러 주소를 한 사서함으로 | 구독할 때만 와일드카드를 씀. 발행은 항상 구체적 서브젝트 |
| sublist | 우체국의 주소별 사서함 장부 | 서버 메모리의 서브젝트 트리. 매칭 결과는 캐시함 |
| INFO | 우체국 안내문 | 접속 직후 서버가 보내는 JSON(서버 이름·버전·max_payload·JetStream 여부) |
| CONNECT | 손님 등록 | 클라이언트가 보내는 JSON(이름·인증 정보·옵션) |
| PING / PONG | "계세요?" / "네" | 연결 확인. `PONG`이 오면 그 전에 보낸 명령은 서버가 모두 처리한 것 |
| flush | 보낸 편지가 접수됐는지 확인 | 클라이언트가 `PING`을 보내고 `PONG`을 기다리는 것. 구독자의 처리 완료는 아님 |
| max_payload | 소포 무게 한도 | 메시지 본문 최대 크기. 기본 1,048,576바이트(1MiB) |

## 2. 구조

**그림 1-1. 물리 구조: 서버 프로세스 안의 연결과 구독 장부**

```mermaid
flowchart TB
    subgraph HOST["내 컴퓨터 127.0.0.1"]
        subgraph PROC["nats-server 프로세스"]
            ACCEPT["연결 수락<br/>:4222"]
            C1["클라이언트 연결 1<br/>읽기 고루틴 + 쓰기 버퍼"]
            C2["클라이언트 연결 2<br/>읽기 고루틴 + 쓰기 버퍼"]
            SL[("계정 $G의 sublist<br/>메모리 서브젝트 트리")]
            MON["모니터링 HTTP<br/>:8222 /connz /subsz"]
        end
        PUBC["발행 클라이언트"]
        SUBC["구독 클라이언트"]
    end
    PUBC -->|"TCP PUB"| ACCEPT
    SUBC -->|"TCP SUB"| ACCEPT
    ACCEPT -->|"연결마다 생성"| C1
    ACCEPT -->|"연결마다 생성"| C2
    C2 -->|"SUB 등록"| SL
    C1 -->|"PUB 서브젝트 매칭"| SL
    C1 -->|"MSG를 상대 쓰기 버퍼에 복사"| C2
    MON -.->|"읽기"| SL
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class ACCEPT,C1,C2,MON proc
    class SL store
    class PUBC,SUBC ext
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 연결 수락 | 4222 포트에서 TCP를 받고 연결마다 클라이언트 객체를 만듦. 접속 즉시 `INFO`를 보냄 |
| 클라이언트 연결 | 받은 바이트를 파서(`server/parser.go`)로 명령 단위로 자르고, 보낼 메시지는 연결별 쓰기 버퍼에 쌓음 |
| sublist | 계정마다 하나. 구독 패턴을 토큰 트리로 저장하고 `Match(subject)` 결과를 캐시(`server/sublist.go`) |
| 쓰기 버퍼 한도 | 연결마다 최대 64MiB(`max_pending`). 넘치거나 10초(`write_deadline`) 안에 못 쓰면 서버가 그 연결을 느린 구독자로 끊음(02강) |

**그림 1-2. 논리 구조: 서브젝트 트리와 와일드카드 매칭**

```mermaid
flowchart LR
    ROOT["(루트)"] -->|"토큰 orders"| ORD["orders"]
    ORD -->|"토큰 eu"| EU["orders.eu"]
    ORD -->|"토큰 us"| US["orders.us"]
    EU -->|"토큰 created"| EUC["orders.eu.created"]
    W1["구독 orders.*"] -.->|"토큰 정확히 1개 더"| EU
    W1 -.->|"매칭"| US
    W2["구독 orders.>"] -.->|"토큰 1개 이상 더"| EU
    W2 -.->|"매칭"| US
    W2 -.->|"매칭"| EUC
    W3["구독 orders.*.created"] -.->|"가운데 1개 + created"| EUC
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class W1,W2,W3 ctrl
```

서브젝트는 **대소문자를 구분**하고(`Orders.eu`와 `orders.eu`는 다름), 빈 토큰(`orders..eu`)과 공백은 쓰지 않습니다. 이름을 설계할 때는 `<업무>.<지역>.<이벤트>`처럼 **넓은 것에서 좁은 것 순서**로 두면 와일드카드 구독과 권한(06강)을 같은 규칙으로 쓸 수 있습니다.

## 3. 동작 흐름

**그림 1-3. 동작 흐름: 접속부터 메시지 수신까지 프로토콜**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant S as nats-server
    C->>S: TCP 접속 (4222)
    S-->>C: INFO {"server_name":"lab","max_payload":1048576,...}
    C->>S: CONNECT {"name":"raw","verbose":false}
    C->>S: SUB demo.* 1
    Note over S: sublist에 demo.* → 구독 ID 1 등록
    C->>S: PUB demo.hello 5 + 본문 hello
    S->>S: Match(demo.hello) → 구독 1
    S-->>C: MSG demo.hello 1 5 + 본문 hello
    C->>S: PING
    S-->>C: PONG (앞의 명령을 모두 처리했다는 뜻)
```

1. 서버는 접속하자마자 `INFO`를 보냅니다. 클라이언트 라이브러리는 여기서 `max_payload`, 헤더 지원(`headers`), 클러스터의 다른 서버 주소(`connect_urls`)를 읽습니다.
2. `CONNECT`로 이름과 인증 정보를 보냅니다. `verbose:false`면 서버는 명령마다 `+OK`를 보내지 않습니다.
3. `SUB <서브젝트> [큐 그룹] <구독 ID>`로 구독을 등록합니다. 구독 ID는 클라이언트가 정하는 번호입니다.
4. `PUB <서브젝트> [응답 주소] <바이트 수>` 다음 줄에 본문을 보냅니다. **본문 길이는 바이트 수로 정해지므로** 본문 안의 줄바꿈은 명령 구분자가 아닙니다.
5. 서버는 맞는 구독마다 `MSG <서브젝트> <구독 ID> [응답 주소] <바이트 수>`로 복사해 보냅니다. 헤더가 있으면 `HPUB`/`HMSG`를 씁니다.
6. `PING`에 `PONG`이 오면, 그 전에 보낸 `SUB`·`PUB`는 서버가 처리했습니다. 라이브러리의 `flush()`가 바로 이것입니다.

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 이 코스 명령 · 설정 |
| --- | --- | --- |
| 와일드카드 구독 | 여러 서브젝트를 한 구독으로 | `nt sub 'orders.*'`, `nt sub 'orders.>'` |
| 헤더 | 본문과 별도로 키-값 전달(`HPUB`) | `nt pub s data --header K:V` |
| 구독 목록 보기 | 연결별 구독 서브젝트 | `mon '/connz?subs=1'` |
| sublist 통계 | 구독 수·캐시 적중률 | `mon /subsz` |
| 서버 한도 | 메시지 크기·연결 수·쓰기 버퍼 | 설정 `max_payload`, `max_connections`, `max_pending`, `write_deadline` |
| 엄격 모드 | 잘못된 서브젝트를 서버가 거부 | `CONNECT`의 `"pedantic":true` |
| 서브젝트 변환 | 들어온 서브젝트를 다른 이름으로 바꿈 | 계정 설정 `mappings` (가중치 분배·카나리) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　클라이언트의 구독 명령과 발행 순서 → 서버가 전달한 메시지와 응답

1. **Skydive에 요청** “이 실습에서 ‘클라이언트의 구독 명령과 발행 순서’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 1-1. bash로 프로토콜 직접 말하기’입니다.
3. **결과 확인** **서버가 전달한 메시지와 응답**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** orders.&#42;.created와 orders.&gt; 중 orders.eu.created, orders.eu.created.v2를 각각 받는 것은?

실행기 계획 · 출력 대조 4 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

새 터미널이면 환경을 불러오고 빈 서버로 시작합니다.

```bash
source streaming/nats/labs/env.sh
lab_up > /dev/null
nats_reset
```

### LAB 1-1. bash로 프로토콜 직접 말하기

bash의 `/dev/tcp`로 서버에 TCP 접속합니다. NATS 라이브러리 없이 텍스트 명령만 보냅니다. 서버가 보내는 줄 끝은 `\r\n`이라 `\r`을 지우고 출력합니다.

```bash
exec 3<>/dev/tcp/127.0.0.1/4222
read -r -t 2 info <&3
echo "${info#INFO }" | jq -c '{server_name, version, proto, headers, max_payload, jetstream}'
printf 'CONNECT {"verbose":false,"name":"raw"}\r\nSUB demo.* 1\r\nPUB demo.hello 5\r\nhello\r\nPUB demo.multi.line 12\r\nline1\r\nline2\r\nPING\r\n' >&3
while read -r -t 2 line <&3; do echo "${line%$'\r'}"; [ "${line%$'\r'}" = PONG ] && break; done
exec 3>&-
```

예상 출력:

<!-- lab: expect -->
```text
{"server_name":"lab","version":"2.15.0","proto":1,"headers":true,"max_payload":1048576,"jetstream":true}
MSG demo.hello 1 5
hello
PONG
```

`demo.hello`는 `demo.*`와 맞아 `MSG demo.hello 1 5`(구독 ID 1, 5바이트)로 돌아왔습니다. `demo.multi.line`은 토큰이 3개라 `demo.*`와 맞지 않아 오지 않았습니다. 본문에 줄바꿈(`\r\n`)이 들어 있어도 서버는 바이트 수(12 = 5 + 2 + 5)로 본문을 잘랐기 때문에 `line2`를 명령으로 오해하지 않았습니다.

### LAB 1-2. 와일드카드 매칭 표 — 먼저 예측하고 확인

아래 표의 빈칸을 먼저 손으로 채웁니다(○ = 받음).

| 서브젝트 \ 구독 | `orders.*` | `orders.>` | `orders.*.created` | `>` |
| --- | --- | --- | --- | --- |
| `orders` | | | | |
| `orders.eu` | | | | |
| `orders.eu.created` | | | | |
| `orders.us.created` | | | | |
| `Orders.eu.created` | | | | |

구독자 4개를 띄우고 다섯 서브젝트에 한 번씩 발행합니다.

```bash
bgrun a nt sub 'orders.*' --timeout 5 --tag 'orders.*'
bgrun b nt sub 'orders.>' --timeout 5 --tag 'orders.>'
bgrun c nt sub 'orders.*.created' --timeout 5 --tag 'orders.*.created'
bgrun d nt sub '>' --timeout 5 --tag '>'
for s in orders orders.eu orders.eu.created orders.us.created Orders.eu.created; do nt pub "$s" "$s" > /dev/null; done
bgwait a; bgwait b; bgwait c; bgwait d
```

예상 출력:

<!-- lab: expect -->
```text
[orders.*] orders.eu: orders.eu
[orders.*] 받음 1건
[orders.>] orders.eu: orders.eu
[orders.>] orders.eu.created: orders.eu.created
[orders.>] orders.us.created: orders.us.created
[orders.>] 받음 3건
[orders.*.created] orders.eu.created: orders.eu.created
[orders.*.created] orders.us.created: orders.us.created
[orders.*.created] 받음 2건
[>] orders: orders
[>] orders.eu: orders.eu
[>] orders.eu.created: orders.eu.created
[>] orders.us.created: orders.us.created
[>] Orders.eu.created: Orders.eu.created
[>] 받음 5건
```

| 확인할 점 | 이유 |
| --- | --- |
| `orders`는 `orders.>`로 못 받음 | `>`는 토큰이 **하나 이상** 더 있어야 함 |
| `orders.*`는 `orders.eu`만 받음 | `*`는 토큰 **정확히 하나** |
| `Orders.eu.created`는 `>`만 받음 | 대소문자가 다르면 다른 서브젝트 |
| 같은 메시지를 여러 구독이 받음 | Core는 맞는 구독마다 **복사**해 보냄(팬아웃). 받은 수 합계 11건(1 + 3 + 2 + 5) ≠ 발행 5건 |

### LAB 1-3. 서버가 기억하는 구독 보기

구독 두 개를 띄워 둔 채로 모니터링을 읽습니다. `nt --conn-name`은 서버에 보일 연결 이름입니다.

```bash
bgrun s1 nt --conn-name billing sub 'orders.*.paid' --timeout 1 --tag billing
bgrun s2 nt --conn-name audit sub 'orders.>' --timeout 1 --tag audit
mon '/connz?subs=1&sort=cid' '.connections[] | {name, subscriptions_list}'
mon /subsz '{num_subscriptions}'
bgwait s1; bgwait s2
```

예상 출력:

<!-- lab: expect -->
```text
{"name":"billing","subscriptions_list":["orders.*.paid"]}
{"name":"audit","subscriptions_list":["orders.>"]}
{"num_subscriptions":65}
[billing] 받음 0건
[audit] 받음 0건
```

`/connz`는 연결마다 구독 서브젝트 목록을 보여 줍니다. 운영에서 "메시지가 안 온다"면 먼저 여기서 구독자가 **실제로 붙어 있는지, 서브젝트 철자가 맞는지** 봅니다. `/subsz`의 `num_subscriptions`에는 우리 구독 둘 말고도 서버 내부 구독(JetStream API·시스템 계정 등)이 포함됩니다.

### LAB 1-4. 한도에 부딪혀 보기

메시지 크기 한도와 헤더를 확인합니다.

```bash
nt pub big - --size 2000000
nt pub big - --size 1000000
bgrun h nt sub 'trace.>' --count 1 --tag h
nt pub trace.order "with header" --header trace-id:abc123 --header tenant:eu
bgwait h
```

예상 출력:

<!-- lab: expect -->
```text
오류: 메시지 2000000 bytes가 서버 max_payload 1048576 bytes를 넘음(보내기 전에 클라이언트가 거부)
보냄 1건 → big
보냄 1건 → trace.order
[h] trace.order: with header tenant=eu trace-id=abc123
[h] 받음 1건
```

첫 줄은 2,000,000바이트가 서버 `INFO`의 `max_payload`(1,048,576)를 넘어 **보내기 전에 클라이언트 라이브러리가 거부**한 것입니다. 한도를 모르는 클라이언트가 그냥 보내면 서버가 `-ERR 'Maximum Payload Violation'`을 보내고 연결을 끊습니다. 헤더는 본문과 별도로 전달되어 구독자에게 키-값으로 보입니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 발행 서브젝트에 와일드카드 금지 | 와일드카드는 구독 패턴 문법. 엄격 모드(pedantic)는 거부, 기본 모드는 이상한 이름으로 그대로 전달 | 발행은 항상 구체적 서브젝트. 라이브러리 검증에 기대지 않음 |
| `>`는 마지막 토큰에만 | 문법 규칙 | `orders.>.created` 대신 `orders.*.created` |
| 대소문자·공백·빈 토큰 | 서브젝트는 바이트 비교 | 소문자와 점·하이픈만 쓰는 이름 규칙을 팀에서 정함 |
| 메시지 최대 1MiB | 기본 `max_payload` 1,048,576. 8MiB 넘게 올리면 서버 경고 | 큰 데이터는 Object Store(07강) |
| 서브젝트 수가 많으면 메모리 | sublist 노드와 캐시가 메모리에 있음 | 사용자 ID 같은 고유값을 서브젝트에 넣을 때는 구독 수를 먼저 계산 |
| flush는 처리 완료가 아님 | `PONG`은 서버가 명령을 읽었다는 뜻 | 상대가 처리했는지는 요청·응답(02강)이나 JetStream ACK(04강)로 확인 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 구독자가 메시지를 못 받음 | 서브젝트 철자·대소문자·토큰 수 불일치 | `mon '/connz?subs=1'`의 `subscriptions_list`와 발행 서브젝트 비교 |
| 구독 직후 보낸 메시지를 놓침 | 구독 `SUB`가 서버에 닿기 전에 발행 | 구독 쪽에서 `flush()` 후 발행 시작(`bgrun`이 이렇게 기다림) |
| `Maximum Payload Violation` 후 연결 끊김 | 본문이 `max_payload` 초과 | `nt server`의 `max_payload`, 클라이언트 오류 로그 |
| `Parser Error`로 연결 끊김 | 직접 만든 클라이언트가 바이트 수와 실제 본문 길이를 다르게 보냄 | 서버 로그 `lab-workspaces/nats-run/single.log` |
| 메모리가 계속 늘어남 | 고유 서브젝트 구독이 계속 쌓임(구독 해제 누락) | `mon /subsz`의 `num_subscriptions` 추이 |

## 확인 문제

1. `orders.*.created`와 `orders.>` 중 `orders.eu.created`, `orders.eu.created.v2`를 각각 받는 것은?
2. LAB 1-2에서 발행은 5건인데 수신 합계가 11건인 이유는?
3. `flush()`가 성공적으로 돌아왔다면 구독자는 메시지를 처리했나요?
4. 본문에 `\r\n`이 들어 있는 메시지를 보내도 프로토콜이 깨지지 않는 이유는?

<details>
<summary>답 보기</summary>

1. `orders.eu.created`는 둘 다 받습니다. `orders.eu.created.v2`는 토큰이 4개라 `orders.*.created`(토큰 3개 고정)는 못 받고 `orders.>`만 받습니다.
2. Core는 맞는 구독마다 메시지를 복사합니다. 메시지 하나가 구독 여러 개와 맞으면 그 수만큼 전달됩니다(`orders.eu.created`는 `orders.>`·`orders.*.created`·`>` 세 구독과 맞음).
3. 아닙니다. 서버가 그 전 명령을 받아 처리(라우팅)했다는 뜻일 뿐입니다. 구독자 쪽 처리 여부는 응답이나 ACK로만 알 수 있습니다.
4. `PUB`·`MSG` 줄에 본문 바이트 수가 있고, 파서는 그 길이만큼을 본문으로 읽기 때문입니다.

</details>
