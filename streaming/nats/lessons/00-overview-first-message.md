# 00. NATS 한눈에 보기와 첫 메시지 — 서버 한 대로 Core와 JetStream 맛보기

[학습 순서](../learning-path.md) · [다음: 01 Core 서버·서브젝트 →](01-architecture-subjects.md)

메시지를 두 번 보냈고, 두 번 모두 화면에 ‘보냄 1건’이 찍혔습니다. 그런데 받는 쪽의 기록은 `hello` 한 줄뿐입니다. 첫 메시지는 어디로 갔을까요?

이 실습에서는 첫 메시지를 보낸 **뒤에** 받는 프로그램을 켭니다. Core NATS는 메시지에 붙인 이름을 보고 그 순간 해당 이름을 구독 중인 프로그램에 전달합니다. 첫 번째 메시지를 보냈을 때는 들을 사람이 없었던 겁니다.

잠깐 꺼져 있던 주문 처리 프로그램이 다시 켜졌을 때 밀린 주문도 받아야 한다면 어떻게 할까요? 이번에는 같은 서버에서 JetStream으로 주문을 저장하도록 설정한 다음, 세 건을 먼저 보내고 나중에 읽어 봅시다.

[용어 사전](../glossary.md) · [공식 문서: What is NATS](https://docs.nats.io/nats-concepts/what-is-nats) · [Core NATS](https://docs.nats.io/learn/core-nats/) · [JetStream](https://docs.nats.io/concepts/jetstream)

이 강의를 마치면:

- 서버·클라이언트·서브젝트·스트림·소비자가 각각 무엇을 하는지 한 장의 그림으로 설명합니다.
- nats-server 2.15.0 한 대를 띄우고 Core 메시지와 JetStream 메시지를 하나씩 주고받습니다.
- 구독자가 없을 때 Core 메시지는 사라지고 JetStream 메시지는 남는다는 것을 직접 확인합니다.
- 모니터링 포트(8222)와 저장 디렉터리에서 서버 상태를 읽습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 서버(nats-server) | 우체국 | 연결을 받고 메시지를 서브젝트로 배달하는 Go 프로세스 하나. 기본 클라이언트 포트 4222 |
| 클라이언트 | 우체국에 온 손님 | TCP로 서버에 붙어 메시지를 보내거나 받는 프로그램. 이 코스는 nats-py 2.16.0 |
| 서브젝트(subject) | 받는 사람 주소 | 서버가 메시지를 받을 구독자를 찾을 때 사용하는 이름. 예를 들어 `orders.eu.created`처럼 점으로 구분합니다. |
| 발행(publish) | 편지 부치기 | 서브젝트를 붙여 메시지를 서버에 보내는 것 |
| 구독(subscribe) | 사서함 등록 | "이 서브젝트로 오는 편지는 나에게"라고 서버에 알리는 것 |
| Core NATS | 손에서 손으로 건네기 | 구독자에게 바로 전달하고 보관하지 않음. 최대 한 번(at-most-once) |
| JetStream | 보관함이 있는 우체국 | 서버 안의 저장·재전달 기능. `-js` 옵션으로 켬 |
| 스트림(stream) | 보관함 | 정해진 서브젝트의 메시지를 순번(sequence)을 붙여 저장하는 곳 |
| 소비자(consumer) | 보관함 열람 기록 | 스트림을 어디부터 읽었고 무엇을 확인(ACK)했는지 서버가 기억하는 상태 |
| ACK | 수령 확인 서명 | 소비자가 "이 메시지 처리했다"고 서버에 알리는 응답 |

## 2. 구조

이 코스의 LAB은 서버 바이너리를 내 컴퓨터에서 직접 실행합니다. Docker나 클라우드 계정은 필요 없습니다.

**그림 0-1. 물리 구조: LAB 단일 서버 배치**

```mermaid
flowchart TB
    subgraph HOST["내 컴퓨터 (Ubuntu·WSL2, 127.0.0.1)"]
        subgraph PROC["nats-server 2.15.0 프로세스 (서버 이름 lab)"]
            CORE["Core 라우터<br/>:4222 클라이언트"]
            JS["JetStream 엔진"]
            HTTP["모니터링 HTTP<br/>:8222"]
        end
        DISK[("저장 디렉터리<br/>lab-workspaces/nats-run/single/jetstream")]
        PUB["nt pub · nt js pub<br/>(nats-py 클라이언트)"]
        SUB["nt sub · nt 소비자 next<br/>(nats-py 클라이언트)"]
        CURL["curl · mon 함수"]
    end
    PUB -->|"TCP 4222 PUB"| CORE
    CORE -->|"TCP 4222 MSG"| SUB
    CORE -->|"스트림 서브젝트면 넘김"| JS
    JS -->|"블록 파일 쓰기"| DISK
    CURL -->|"HTTP GET /varz /jsz"| HTTP
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class CORE,JS,HTTP proc
    class DISK store
    class PUB,SUB,CURL ext
```

| 구성 요소 | 하는 일 | 이 LAB의 위치 |
| --- | --- | --- |
| Core 라우터 | 연결 관리, 서브젝트 매칭, 구독자에게 복사 전달 | 같은 프로세스, 127.0.0.1:4222 |
| JetStream 엔진 | 스트림 저장, 소비자 상태, 재전달, 클러스터에서는 Raft 복제 | 같은 프로세스. `-js -sd <디렉터리>`로 켬 |
| 모니터링 HTTP | `/varz`(서버) `/connz`(연결) `/subsz`(구독) `/jsz`(JetStream) `/healthz` | 127.0.0.1:8222 |
| 저장 디렉터리 | 스트림 메시지 블록(`msgs/1.blk`)과 소비자 상태(`obs/`) | `lab-workspaces/nats-run/single` |
| `nt` | 이 코스용 작은 CLI(`labs/ntcli.py`). 공식 `nats` CLI와 같은 일을 함 | 리포지토리 안 |

**그림 0-2. 논리 구조: 코스 전체 지도**

```mermaid
flowchart LR
    SUBJ["서브젝트<br/>orders.eu.created"] -->|"01·02강: 매칭·전달 패턴"| CORE["Core NATS<br/>구독자에게 바로 전달"]
    SUBJ -->|"03강: 스트림이 담을 서브젝트"| STREAM[("스트림<br/>순번 1, 2, 3...")]
    STREAM -->|"04강: 읽기 위치·ACK"| CONS["소비자<br/>delivered · ack_floor"]
    STREAM -.->|"05강: Raft 복제"| REPL["복제본 3개<br/>리더 1 + 팔로워 2"]
    ACC["계정·권한<br/>06강"] -.->|"누가 어떤 서브젝트를"| SUBJ
    STREAM -->|"07강: 위에 얹은 저장소"| KV["KV · Object Store"]
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class STREAM,KV store
    class ACC ctrl
```

**핵심 규칙:** Core NATS와 JetStream은 다른 제품이 아니라 같은 서버의 두 층입니다. 모든 메시지는 먼저 Core의 서브젝트 매칭을 거치고, 그 서브젝트를 담는 스트림이 있으면 JetStream이 추가로 저장합니다. JetStream의 관리 명령조차 `$JS.API.*` 서브젝트로 보내는 Core 요청입니다(03강에서 확인).

## 3. 동작 흐름

**그림 0-3. 동작 흐름: Core 발행과 JetStream 발행 비교**

```mermaid
sequenceDiagram
    autonumber
    participant P as 발행자 (nt pub)
    participant S as nats-server
    participant C as 구독자 (nt sub)
    participant D as 스트림 저장소
    C->>S: SUB orders.* (구독 등록)
    P->>S: PUB orders.eu "hello"
    S-->>C: MSG orders.eu "hello"
    Note over P,S: Core는 여기서 끝. 발행자는 누가 받았는지 모름
    P->>S: PUB orders.eu "kept" + reply 서브젝트 (JetStream 발행)
    S->>D: 순번 1로 저장
    S-->>P: PubAck {stream: ORDERS, seq: 1}
    Note over P,D: 구독자가 없어도 스트림에 남고, 나중에 소비자로 읽음
```

1. 구독자는 먼저 `SUB`로 관심 있는 서브젝트를 등록합니다. 서버는 이 목록(sublist)을 메모리에 둡니다.
2. 발행자가 `PUB`를 보내면 서버는 서브젝트와 맞는 구독을 찾아 각각에 `MSG`로 복사해 보냅니다. 맞는 구독이 없으면 메시지는 그대로 버려집니다.
3. JetStream 발행은 응답 받을 주소(reply 서브젝트)를 붙인 같은 `PUB`입니다. 스트림이 저장을 마치면 PubAck(스트림 이름과 순번)를 돌려줍니다.
4. 소비자는 스트림에서 메시지를 꺼내 전달하고, ACK를 받을 때까지 "전달했지만 확인 안 됨" 상태로 기억합니다.

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 이 코스 명령 | 공식 `nats` CLI 대응 |
| --- | --- | --- | --- |
| 발행·구독 | 서브젝트로 바로 전달 | `nt pub`, `nt sub` | `nats pub`, `nats sub` |
| 요청·응답 | 응답 주소를 붙여 한 번 묻고 답 받기 | `nt req`, `nt reply` | `nats request`, `nats reply` |
| 큐 그룹 | 같은 그룹 구독자 중 한 명에게만 전달 | `nt sub --queue` | `nats sub --queue` |
| 스트림 | 서브젝트를 저장, 보존 한도 지정 | `nt stream add/info` | `nats stream add/info` |
| JetStream 발행 | 저장 확인(PubAck) 받기, 중복 제거 | `nt js pub [--id]` | `nats pub --jetstream` |
| 소비자 | 읽기 위치·ACK·재전달 관리 | `nt consumer add/next/info` | `nats consumer add/next/info` |
| 모니터링 | 서버·연결·구독·JetStream 상태 | `mon /varz` 등 | `nats server info`(시스템 계정 필요) |
| KV·Object Store | 스트림 위의 키-값 저장소·파일 저장소 | `nt kv`, `nt obj` | `nats kv`, `nats object` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　발행 시점과 구독 준비 시점 → 각 구독자가 실제 받은 메시지 수

1. **Skydive에 요청** “이 실습에서 ‘발행 시점과 구독 준비 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 0-1. 서버 띄우기’입니다.
3. **결과 확인** **각 구독자가 실제 받은 메시지 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** LAB 0-2에서 첫 번째 메시지가 아무에게도 전달되지 않았는데 발행자는 왜 오류를 받지 않았나요?

실행기 계획 · 출력 대조 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

모든 명령은 리포지토리 루트에서 실행합니다. 처음 한 번 `lab_up`이 공식 릴리스 archive(SHA256 확인)와 nats-py 2.16.0 가상 환경을 `lab-workspaces/` 아래에 준비합니다. 비용은 들지 않고, 다운로드는 서버 약 7MB와 파이썬 패키지 하나입니다.

### LAB 0-1. 서버 띄우기

`nats_reset`은 떠 있는 LAB 서버를 모두 내리고 빈 단일 서버를 새로 띄웁니다. 실제로는 `nats-server -n lab -a 127.0.0.1 -p 4222 -m 8222 -js -sd <디렉터리>`를 백그라운드로 실행합니다.

```bash
source streaming/nats/labs/env.sh
lab_up
nats_reset
nt server
```

예상 출력:

<!-- lab: expect -->
```text
nats-server: v2.15.0
연결: 127.0.0.1:4222 server_name=lab version=2.15.0 jetstream=True max_payload=1048576
```

`max_payload=1048576`은 메시지 하나의 최대 크기(1MiB)입니다. 서버가 접속 직후 보내는 `INFO`에 들어 있습니다(01강).

### LAB 0-2. Core 메시지 — 받는 사람이 있을 때와 없을 때

`bgrun`은 명령을 백그라운드로 띄우고 구독이 서버에 등록될 때까지 기다립니다. `bgwait`는 그 명령이 끝나기를 기다렸다가 출력을 보여 줍니다.

```bash
nt pub orders.eu "아무도 안 듣는 메시지"
bgrun s1 nt sub 'orders.*' --count 1 --tag s1
nt pub orders.eu "hello"
bgwait s1
```

예상 출력:

<!-- lab: expect -->
```text
보냄 1건 → orders.eu
보냄 1건 → orders.eu
[s1] orders.eu: hello
[s1] 받음 1건
```

첫 메시지는 구독자가 생기기 전에 보냈기 때문에 어디에도 남지 않았습니다. 구독자가 받은 것은 두 번째 메시지 하나뿐입니다. 발행자는 두 경우 모두 똑같이 "보냄"만 압니다. **Core NATS에서 발행 성공은 "서버에 넘겼다"는 뜻이지 "누가 받았다"는 뜻이 아닙니다.**

### LAB 0-3. JetStream 메시지 — 구독자 없이도 남는다

스트림 `ORDERS`가 `orders.>`(orders로 시작하는 모든 서브젝트)를 담게 만들고, 구독자 없이 3건을 보냅니다.

```bash
nt stream add ORDERS --subjects 'orders.>'
nt js pub orders.eu.created 'order-{i}' --count 3
nt stream info ORDERS
```

예상 출력:

<!-- lab: expect -->
```text
stream ORDERS: subjects=orders.> storage=file retention=limits replicas=1
  limits: discard=old dupe_window=2m
  state: messages=0 bytes=0 first_seq=0 last_seq=0 consumers=0
PubAck stream=ORDERS seq=1
PubAck stream=ORDERS seq=2
PubAck stream=ORDERS seq=3
stream ORDERS: subjects=orders.> storage=file retention=limits replicas=1
  limits: discard=old dupe_window=2m
  state: messages=3 bytes=162 first_seq=1 last_seq=3 consumers=0
```

이제 소비자를 만들어 처음부터 읽습니다. 소비자는 "어디까지 읽었나"를 서버에 저장하므로, 같은 이름으로 다시 읽으면 이어서 읽습니다.

```bash
nt consumer add ORDERS first-reader
nt consumer next ORDERS first-reader --count 2
nt consumer next ORDERS first-reader
nt consumer next ORDERS first-reader
```

예상 출력:

<!-- lab: expect -->
```text
consumer first-reader: ack=explicit ack_wait=30s max_deliver=-1 filter=- deliver=all
  delivered: stream_seq=0 consumer_seq=0
  ack_floor: stream_seq=0 consumer_seq=0
  num_ack_pending=0 num_redelivered=0 num_pending=3
msg stream_seq=1 consumer_seq=1 delivered=1 pending=2 subject=orders.eu.created data=order-1 → ACK
msg stream_seq=2 consumer_seq=2 delivered=1 pending=1 subject=orders.eu.created data=order-2 → ACK
msg stream_seq=3 consumer_seq=3 delivered=1 pending=0 subject=orders.eu.created data=order-3 → ACK
가져온 메시지 없음
```

LAB 0-2의 Core 구독자는 "지금" 오는 것만 받았지만, 소비자는 과거에 저장된 1번부터 받았습니다. 마지막 줄은 더 읽을 것이 없다는 뜻입니다(`pending=0`). 모두 ACK했지만 스트림에는 3건이 그대로 있습니다. 기본 보존 정책(limits)은 ACK와 상관없이 한도까지 보관하기 때문입니다(03강).

### LAB 0-4. 서버 안 들여다보기

모니터링 포트로 서버 정보를 읽고, 저장 디렉터리에 무엇이 생겼는지 봅니다. `mon`은 `curl http://127.0.0.1:8222<경로> | jq` 줄임말입니다.

```bash
mon /varz '{server_name, version, port, http_port, connections, in_msgs, out_msgs}'
mon /jsz '{streams, consumers, messages, bytes}'
cd lab-workspaces/nats-run/single/jetstream && find . -path '*ORDERS*' | sort; cd - > /dev/null
```

예상 출력:

<!-- lab: expect -->
```text
{"server_name":"lab","version":"2.15.0","port":4222,"http_port":8222,"connections":0,"in_msgs":14,"out_msgs":14}
{"streams":1,"consumers":1,"messages":3,"bytes":162}
./$G/streams/ORDERS
./$G/streams/ORDERS/meta.inf
./$G/streams/ORDERS/meta.sum
./$G/streams/ORDERS/msgs
./$G/streams/ORDERS/msgs/1.blk
./$G/streams/ORDERS/obs
./$G/streams/ORDERS/obs/first-reader
./$G/streams/ORDERS/obs/first-reader/meta.inf
./$G/streams/ORDERS/obs/first-reader/meta.sum
./$G/streams/ORDERS/obs/first-reader/o.dat
```

| 보이는 것 | 뜻 |
| --- | --- |
| `connections: 0` | `nt`는 명령마다 접속했다 끊으므로 지금 붙어 있는 클라이언트가 없음 |
| `in_msgs`·`out_msgs` | 서버가 받은·보낸 메시지 수. 우리가 보낸 5건보다 많은 것은 `$JS.API` 관리 요청·응답과 PubAck도 메시지이기 때문 |
| `$G` | 계정 이름. 계정을 설정하지 않으면 모두 전역 계정 `$G`에 속함(06강) |
| `msgs/1.blk` | 메시지가 순서대로 붙는 블록 파일. 블록이 차면 `2.blk`가 생김 |
| `meta.inf` | 스트림·소비자 설정(JSON). `meta.sum`은 그 체크섬 |
| `obs/first-reader/o.dat` | 소비자 상태(어디까지 전달·확인했나) |

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| Core 메시지는 구독자가 없으면 사라짐 | Core는 저장하지 않는 최대 한 번 전달 | 잃으면 안 되는 메시지는 스트림이 담는 서브젝트로 보내고 JetStream 발행으로 PubAck 확인 |
| 메시지 하나 최대 1MiB(`max_payload` 기본 1048576) | 서버가 한 메시지를 메모리에 통째로 다룸 | 큰 파일은 Object Store(07강)로 조각내 저장. `max_payload`를 올릴 수는 있지만 8MiB를 넘기면 서버가 경고함(소스 `MAX_PAYLOAD_MAX_SIZE`) |
| JetStream은 `-js`를 켜야 동작 | 기본은 Core만 | 설정 파일 `jetstream {}` 블록 또는 `-js -sd <디렉터리>` |
| 서버 한 대는 디스크·프로세스가 하나 | 복제본이 없으므로 그 디스크를 잃으면 데이터도 잃음 | 운영은 3대 이상 클러스터와 복제본 3(05강) |
| 이 LAB 서버는 인증 없음 | 학습 편의 | 127.0.0.1에만 바인딩. 운영 설정은 06강 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `오류: 서버에 연결할 수 없음` | 서버가 안 떠 있음 | `mon /healthz`, `cat lab-workspaces/nats-run/single.log` |
| `FAIL: 127.0.0.1:8222 서버가 준비되지 않음` | 4222·8222 포트를 다른 프로그램이 사용 중 | `ss -ltnp` 출력에서 4222·8222 찾기 |
| `no responders — ... 스트림(리더)이 없음` | JetStream 발행 서브젝트를 담는 스트림이 없음 | `nt stream ls`, `nt stream info 이름` |
| 구독자가 아무것도 못 받음 | 구독 전에 발행했거나 서브젝트 철자·대소문자가 다름 | `mon '/connz?subs=1'`로 구독 목록 확인 |
| `nt: command not found` | 새 터미널에서 env.sh를 안 불러옴 | `source streaming/nats/labs/env.sh` |

## 확인 문제

1. LAB 0-2에서 첫 번째 메시지가 아무에게도 전달되지 않았는데 발행자는 왜 오류를 받지 않았나요?
2. 스트림의 순번(stream_seq)과 소비자의 순번(consumer_seq)은 각각 무엇을 셉니까?
3. 모든 메시지를 ACK했는데 `messages=3`이 그대로인 이유는 무엇인가요?
4. JetStream을 쓰는 서버에서 Core 발행(`nt pub orders.x`)을 하면 스트림에 저장될까요? 저장된다면 Core 발행과 JetStream 발행의 차이는 무엇일까요?

<details>
<summary>답 보기</summary>

1. Core 발행은 서버에 메시지를 넘기면 끝납니다. 서버는 맞는 구독이 없으면 조용히 버리고 발행자에게 알리지 않습니다(요청·응답의 no responders는 예외, 02강).
2. stream_seq는 스트림에 저장된 위치(모든 소비자가 공유), consumer_seq는 그 소비자가 전달을 시도한 횟수입니다. 재전달이 일어나면 consumer_seq만 늘어납니다(04강).
3. 기본 보존 정책 limits는 ACK와 관계없이 개수·크기·기간 한도까지 보관합니다. ACK하면 지우는 정책은 workqueue·interest입니다(03강).
4. 저장됩니다. 스트림은 서브젝트를 보고 담기 때문입니다. 다만 Core 발행은 PubAck를 기다리지 않으므로 발행자는 저장 성공 여부와 순번을 모릅니다(03강 LAB 3-2).

</details>
