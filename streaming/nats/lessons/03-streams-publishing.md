# 03. 스트림·발행 딥다이브 — 저장, 보존 한도, PubAck와 중복 제거

[← 02 전달 패턴·클라이언트](02-delivery-clients.md) · [학습 순서](../learning-path.md) · [다음: 04 소비자·ACK →](04-consumers-ack.md)

[용어 사전](../glossary.md) · [공식 문서: Streams](https://docs.nats.io/nats-concepts/jetstream/streams) · [Retention policies](https://docs.nats.io/learn/jetstream/retention-policies) · [Publishing](https://docs.nats.io/learn/jetstream/publishing)

메시지를 보낸 직후 연결이 끊겨 저장 여부를 알 수 없습니다. JetStream에서는 저장 확인 응답인 PubAck로 스트림 이름과 순번을 확인합니다. 정해진 중복 제거 시간 안에 같은 ID로 다시 보내면 한 번만 저장됩니다.

이 강의를 마치면:

- 스트림을 만들고 디스크의 블록 파일·설정 파일과 `$JS.API` 관리 요청을 직접 봅니다.
- Core 발행과 JetStream 발행이 같은 스트림에 저장되지만 확인 방식이 다르다는 것을 확인합니다.
- 중복 제거 창 안과 밖에서 같은 메시지 ID가 어떻게 처리되는지 봅니다.
- 개수 한도에서 `discard=old`와 `discard=new`, 서브젝트별 한도, 세 가지 보존 정책의 차이를 실측합니다.
- 서버를 재시작해도 메시지가 남는 것과, 디스크 동기화 주기(기본 2분)의 의미를 설명합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 스트림(stream) | 서브젝트별 보관함 | 지정한 이름의 메시지를 받아 순서대로 저장하는 JetStream의 저장 단위 |
| 순번(sequence) | 접수 번호 | 저장할 때 1부터 매기는 번호. 메시지를 지워도 번호는 다시 쓰지 않습니다. |
| PubAck | 접수증 | 서버가 저장 결과로 돌려주는 응답. 스트림 이름, 순번, 중복 여부를 담습니다. |
| 메시지 ID(`Nats-Msg-Id`) | 중복 접수 방지 번호 | 발행자가 헤더로 붙이는 고유 ID. 중복 제거 창 안에서 같은 ID는 한 번만 저장 |
| 중복 제거 창(duplicate window) | 접수 기록을 기억하는 기간 | 메시지 ID를 기억하는 시간. 기본 2분 |
| 보존 정책(retention) | 보관함을 비우는 규칙 | `limits`(한도까지 보관), `interest`(모든 소비자(consumer)가 ACK하면 삭제), `workqueue`(아무 소비자나 ACK하면 삭제) |
| 한도(limits) | 보관함 크기 | `max_msgs`·`max_bytes`·`max_age`·`max_msgs_per_subject` |
| 버림 정책(discard) | 꽉 찼을 때 | `old`(오래된 것 삭제, 기본), `new`(새 발행 거부) |
| 저장 방식(storage) | 금고 vs 책상 서랍 | `file`(디스크, 기본) 또는 `memory`(재시작하면 사라짐) |
| 블록 파일 | 장부 한 권 | `msgs/1.blk`. 메시지를 순서대로 붙여 쓰는 파일. 일정 크기를 넘으면 다음 블록 |
| purge | 보관함 비우기 | 스트림 설정은 두고 메시지만 지움(전체·서브젝트별·N개만 남기기) |

## 2. 구조

**그림 3-1. 물리 구조: 스트림 하나가 디스크에 놓이는 방식**

```mermaid
flowchart TB
    subgraph HOST["내 컴퓨터"]
        subgraph PROC["nats-server 프로세스"]
            API["JetStream API 처리<br/>$JS.API.STREAM.*"]
            MSET["스트림 ORDERS<br/>메모리 인덱스 + 쓰기 버퍼"]
        end
        subgraph DIR["저장 디렉터리 jetstream/$G/streams/ORDERS"]
            META[("meta.inf · meta.sum<br/>설정 JSON + 체크섬")]
            BLK1[("msgs/1.blk<br/>순번 1..N")]
            BLK2[("msgs/2.blk<br/>블록이 차면 다음 파일")]
            OBS[("obs/소비자이름/<br/>o.dat 소비자 상태")]
        end
    end
    API -->|"생성·수정"| META
    MSET -->|"append"| BLK1
    MSET -.->|"블록 교체"| BLK2
    MSET -.->|"주기적 fsync(기본 2분)"| BLK1
    MSET -->|"ACK 위치 기록"| OBS
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class API,MSET proc
    class META,BLK1,BLK2,OBS store
```

| 구성 요소 | 하는 일 |
| --- | --- |
| JetStream API | `$JS.API.STREAM.CREATE.<이름>` 같은 서브젝트로 오는 JSON 요청을 처리. 스트림·소비자 관리도 Core 요청·응답 |
| 스트림 객체 | 서브젝트 필터에 맞는 메시지를 받아 순번을 붙이고 한도를 적용 |
| 블록 파일 | 메시지를 붙여 쓰는 파일. 블록 크기는 스트림 설정에 따라 서버가 정함(소스 `defaultLargeBlockSize` 8MiB 등) |
| 디스크 동기화 | 기본은 2분마다 fsync(`sync_interval`). 운영체제가 쓰기를 이미 받았으므로 **프로세스 종료**에는 안전하지만 **전원 차단**에는 마지막 동기화 이후 데이터가 사라질 수 있음 |

**그림 3-2. 논리 구조: 서브젝트 → 스트림 → 보존 규칙**

```mermaid
flowchart LR
    PUBC["발행 orders.eu.created"] -->|"서브젝트 필터 orders.>"| ST["스트림 ORDERS<br/>순번 1, 2, 3..."]
    ST -->|"max_msgs·max_bytes·max_age"| LIM["한도 초과 시<br/>discard old · new"]
    ST -->|"retention"| RET["limits · interest · workqueue"]
    ST -->|"Nats-Msg-Id 기억"| DUP["중복 제거 창<br/>기본 2분"]
    CONS["소비자들"] -.->|"ACK 상태 (interest·workqueue에서만 삭제에 영향)"| RET
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class ST store
    class LIM,RET,DUP ctrl
```

**핵심 규칙:** 한 서브젝트는 **한 계정 안에서 스트림 하나에만** 속할 수 있습니다(서브젝트가 겹치면 생성이 거부됨). 스트림은 발행 방식과 상관없이 서브젝트만 보고 저장합니다. 그래서 Core 발행도 저장되지만, 발행자가 결과를 확인할 수 있는 것은 JetStream 발행(PubAck)뿐입니다.

## 3. 동작 흐름

**그림 3-3. 동작 흐름: JetStream 발행과 중복 제거**

```mermaid
sequenceDiagram
    autonumber
    participant P as 발행자
    participant S as 서버 (스트림 ORDERS)
    participant D as 블록 파일
    P->>S: PUB orders.new reply=_INBOX.a 헤더 Nats-Msg-Id=ord-100
    S->>S: 중복 제거 창에서 ord-100 찾기 → 없음
    S->>D: 순번 5로 append
    S-->>P: PubAck {stream: ORDERS, seq: 5}
    Note over P: 네트워크 문제로 PubAck를 못 받았다고 가정 → 같은 ID로 재시도
    P->>S: PUB orders.new 헤더 Nats-Msg-Id=ord-100
    S->>S: 창 안에 ord-100 있음 → 저장 안 함
    S-->>P: PubAck {stream: ORDERS, seq: 5, duplicate: true}
```

1. JetStream 발행은 응답 주소를 붙인 평범한 `PUB`입니다. 스트림이 없으면 서버가 no responders를 돌려줍니다.
2. 서버는 메시지 ID를 중복 제거 창에서 찾습니다. 있으면 저장하지 않고 **처음 저장한 순번**과 `duplicate: true`를 돌려줍니다. 본문이 달라도 처음 것이 남습니다.
3. 한도를 확인합니다. `discard=old`면 가장 오래된 메시지를 지우고 새것을 저장, `discard=new`면 발행을 거부합니다.
4. PubAck는 "스트림이 저장을 받아들였다"는 뜻입니다. 구독자나 소비자가 처리했다는 뜻이 아닙니다. 클러스터에서는 복제본 과반이 저장한 뒤에 옵니다(05강).

**그림 3-4. 상태 변화: 메시지가 스트림에서 사라지는 경로**

```mermaid
stateDiagram-v2
    state "저장됨" as STORED
    state "삭제됨" as REMOVED
    [*] --> STORED: PubAck
    STORED --> REMOVED: limits — 개수·크기·기간 한도 초과(discard old)
    STORED --> REMOVED: interest — 관심 있는 컨슈머 전원 ACK
    STORED --> REMOVED: workqueue — 한 컨슈머가 ACK
    STORED --> REMOVED: purge·메시지 삭제 API
    REMOVED --> [*]
```

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 이 코스 명령 | 스트림 설정 키 |
| --- | --- | --- | --- |
| 스트림 생성 | 서브젝트·저장 방식·복제본 | `nt stream add 이름 --subjects 'a.>'` | `subjects`, `storage`, `num_replicas` |
| 개수·크기·기간 한도 | 넘으면 discard 정책 적용 | `--max-msgs` `--max-bytes` `--max-age 1h` | `max_msgs`, `max_bytes`, `max_age` |
| 서브젝트별 한도 | 서브젝트마다 최근 N개만 | `--max-per-subject 1` | `max_msgs_per_subject` |
| 버림 정책 | 오래된 것 삭제 / 새것 거부 | `--discard old`, `--discard new` | `discard` |
| 보존 정책 | limits / interest / workqueue | `--retention` | `retention` |
| 중복 제거 | 메시지 ID 기억 기간 | `--dupe-window 2m`, `nt js pub --id` | `duplicate_window`, 헤더 `Nats-Msg-Id` |
| 메시지 조회 | 순번·서브젝트로 한 건 읽기 | `nt stream get 이름 --seq N` | API `STREAM.MSG.GET` |
| 서브젝트별 개수 | 어떤 서브젝트가 몇 건 | `nt stream subjects 이름` | API `STREAM.INFO` + `subjects_filter` |
| purge | 메시지만 지움 | `nt stream purge 이름 [--subject s] [--keep N]` | API `STREAM.PURGE` |
| 기대값 발행 | 마지막 순번이 기대와 같을 때만 저장 | (헤더) | `Nats-Expected-Last-Sequence` 등 |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　스트림의 보존 설정과 발행 ID → 저장 순번과 실제 남은 메시지 수

1. **Skydive에 요청** “이 실습에서 ‘스트림의 보존 설정과 발행 ID’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 3-1. 스트림 만들기와 디스크에서 보기’입니다.
3. **결과 확인** **저장 순번과 실제 남은 메시지 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** PubAck를 받았다는 것은 무엇을 보장하고, 무엇을 보장하지 않나요?

실행기 계획 · 출력 대조 10 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source streaming/nats/labs/env.sh
lab_up > /dev/null
nats_reset
```

### LAB 3-1. 스트림 만들기와 디스크에서 보기

```bash
nt stream add ORDERS --subjects 'orders.>'
nt js pub orders.eu.created 'order-{i}' --count 3
jq -c '{name, subjects, retention, storage, max_msgs, duplicate_window}' "lab-workspaces/nats-run/single/jetstream/\$G/streams/ORDERS/meta.inf"
ls lab-workspaces/nats-run/single/jetstream/\$G/streams/ORDERS/msgs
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
{"name":"ORDERS","subjects":["orders.>"],"retention":"limits","storage":"file","max_msgs":-1,"duplicate_window":120000000000}
1.blk
```

`meta.inf`는 우리가 보낸 설정이 그대로 저장된 JSON입니다. `duplicate_window`는 나노초(120,000,000,000 = 2분)입니다.

이번에는 관리 명령이 Core 요청이라는 것을 확인합니다. `$JS.API.>`를 구독해 두고 `stream info`를 실행하면, 구독자에게 그 요청이 보입니다.

```bash
bgrun api nt sub '$JS.API.>' --count 1 --tag api
nt stream info ORDERS > /dev/null
bgwait api
```

예상 출력:

<!-- lab: expect -->
```text
[api] $JS.API.STREAM.INFO.ORDERS:
[api] 받음 1건
```

JetStream의 모든 관리 기능(스트림·소비자 생성, 정보 조회, 삭제)은 `$JS.API.*` 서브젝트로 가는 요청·응답입니다. 그래서 06강에서 서브젝트 권한으로 관리 기능도 막을 수 있습니다.

### LAB 3-2. Core 발행 vs JetStream 발행

<!-- lab: allow-fail -->
```bash
nt pub orders.core.sent "core 발행"
nt stream info ORDERS | tail -1
nt stream get ORDERS --seq 4
nt js pub payments.new "담을 스트림 없음"
```

예상 출력:

<!-- lab: expect -->
```text
보냄 1건 → orders.core.sent
  state: messages=4 bytes=219 first_seq=1 last_seq=4 consumers=0
seq=4 subject=orders.core.sent data=core 발행
오류: no responders — payments.new를 받아 줄 스트림(리더)이 없음(서버가 즉시 503으로 알림)
```

Core 발행도 스트림에 저장되었습니다(순번 4). 하지만 발행자는 "보냄"만 알고 순번을 모릅니다. 스트림이 없는 서브젝트에 JetStream 발행을 하면 바로 실패하지만, 같은 상황의 Core 발행은 오류 없이 사라집니다. **잃으면 안 되는 메시지는 반드시 JetStream 발행으로 PubAck를 확인합니다.**

### LAB 3-3. 중복 제거 — 창 안과 밖

같은 메시지 ID로 본문을 바꿔 두 번 보냅니다.

```bash
nt js pub orders.eu.created 'amount=7' --id ord-100
nt js pub orders.eu.created 'amount=9' --id ord-100
nt stream get ORDERS --seq 5
```

예상 출력:

<!-- lab: expect -->
```text
PubAck stream=ORDERS seq=5
PubAck stream=ORDERS seq=5 duplicate
seq=5 subject=orders.eu.created data=amount=7 Nats-Msg-Id=ord-100
```

두 번째는 같은 순번 5와 `duplicate`를 받았고, 저장된 본문은 처음 것(`amount=7`)입니다. 이제 중복 제거 창을 1초로 줄인 스트림에서 창이 지난 뒤 다시 보냅니다.

```bash
nt stream add SHORT --subjects 'short.>' --dupe-window 1s | sed -n 2p
nt js pub short.pay 'p1' --id pay-1
sleep 1.5
nt js pub short.pay 'p1' --id pay-1
```

예상 출력:

<!-- lab: expect -->
```text
  limits: discard=old dupe_window=1s
PubAck stream=SHORT seq=1
PubAck stream=SHORT seq=2
```

창이 지나면 같은 ID도 새 메시지(순번 2)로 저장됩니다. **중복 제거는 "창 안의, 이 스트림 안의" 중복만 막습니다.** 몇 시간 뒤의 재시도, 다른 스트림, 외부 DB의 중복은 업무 키로 따로 막아야 합니다(04강).

### LAB 3-4. 한도와 버림 정책

`max_msgs=3`인 스트림 두 개에 같은 수를 보내 봅니다.

<!-- lab: allow-fail -->
```bash
nt stream add OLD --subjects 'old.>' --max-msgs 3 > /dev/null
nt js pub old.x 'm{i}' --count 5 --quiet
nt stream info OLD | tail -1
nt stream add NEW --subjects 'new.>' --max-msgs 3 --discard new > /dev/null
nt js pub new.x 'm{i}' --count 4
```

예상 출력:

<!-- lab: expect -->
```text
저장 요청 5건 완료 → old.x
  state: messages=3 bytes=111 first_seq=3 last_seq=5 consumers=0
PubAck stream=NEW seq=1
PubAck stream=NEW seq=2
PubAck stream=NEW seq=3
오류: maximum messages exceeded (err_code=10077)
```

`discard=old`는 1·2번을 지우고 3~5번을 남겼습니다(`first_seq=3`). `discard=new`는 4번째 발행을 **거부**했습니다. 로그·지표처럼 최근 것이 중요하면 old, 주문처럼 하나도 잃으면 안 되고 발행자가 거부를 처리할 수 있으면 new를 씁니다.

서브젝트별 한도는 "서브젝트마다 최신 N개"를 남깁니다. 07강의 KV가 이 기능 위에 만들어져 있습니다.

```bash
nt stream add LATEST --subjects 'price.>' --max-per-subject 1 > /dev/null
nt js pub price.btc 'v{i}' --count 3 --quiet
nt js pub price.eth 'v1' --quiet
nt stream subjects LATEST
nt stream get LATEST --subject price.btc
```

예상 출력:

<!-- lab: expect -->
```text
저장 요청 3건 완료 → price.btc
저장 요청 1건 완료 → price.eth
price.btc: 1
price.eth: 1
seq=3 subject=price.btc data=v3
```

### LAB 3-5. 보존 정책 세 가지

**interest**: 소비자가 없을 때 온 메시지는 남지 않고, 모든 소비자가 ACK하면 지워집니다.

```bash
nt stream add EVENTS --subjects 'events.>' --retention interest > /dev/null
nt js pub events.signup 'before-consumers'
nt stream info EVENTS | tail -1
nt consumer add EVENTS mailer > /dev/null; nt consumer add EVENTS analytics > /dev/null
nt js pub events.signup 'user-1'
nt consumer next EVENTS mailer
nt stream info EVENTS | tail -1
nt consumer next EVENTS analytics
sleep 0.3; nt stream info EVENTS | tail -1
```

예상 출력:

<!-- lab: expect -->
```text
PubAck stream=EVENTS seq=1
  state: messages=0 bytes=0 first_seq=2 last_seq=1 consumers=0
PubAck stream=EVENTS seq=2
msg stream_seq=2 consumer_seq=1 delivered=1 pending=0 subject=events.signup data=user-1 → ACK
  state: messages=1 bytes=49 first_seq=2 last_seq=2 consumers=2
msg stream_seq=2 consumer_seq=1 delivered=1 pending=0 subject=events.signup data=user-1 → ACK
  state: messages=0 bytes=0 first_seq=3 last_seq=2 consumers=2
```

첫 메시지는 PubAck를 받았지만 관심 있는 소비자가 없어 바로 지워졌습니다(`messages=0`, `first_seq=2`). 두 번째는 mailer가 ACK한 뒤에도 남아 있다가 analytics까지 ACK하자 지워졌습니다.

**workqueue**: 한 메시지는 한 소비자만 가져가고, ACK하면 지워집니다. 그래서 같은 메시지를 받을 수 있는 소비자가 둘이면 거부됩니다.

<!-- lab: allow-fail -->
```bash
nt stream add JOBS --subjects 'jobs.>' --retention workqueue > /dev/null
nt consumer add JOBS any-worker | head -1
nt consumer add JOBS second-worker
nt js pub jobs.resize 'img-1'
nt consumer next JOBS any-worker
sleep 0.3; nt stream info JOBS | tail -1
```

예상 출력:

<!-- lab: expect -->
```text
consumer any-worker: ack=explicit ack_wait=30s max_deliver=-1 filter=- deliver=all
오류: multiple non-filtered consumers not allowed on workqueue stream (code=400, err_code=10099)
PubAck stream=JOBS seq=1
msg stream_seq=1 consumer_seq=1 delivered=1 pending=0 subject=jobs.resize data=img-1 → ACK
  state: messages=0 bytes=0 first_seq=2 last_seq=1 consumers=1
```

workqueue에서 여러 작업자가 나눠 처리하려면 **소비자 하나를 여러 작업자가 같이 읽거나**(04강 LAB 4-5), 서브젝트가 겹치지 않는 필터로 소비자를 나눕니다.

### LAB 3-6. 재시작해도 남는가

서버를 정상 종료하고 다시 띄운 뒤 같은 스트림을 봅니다. `nats_stop`은 데이터를 지우지 않고 프로세스만 끝냅니다.

```bash
nt stream info ORDERS | tail -1
nats_stop; nats_up
nt stream info ORDERS | tail -1
mon /varz '.jetstream.config.sync_interval / 1e9 | "sync_interval: \(.)초"'
```

예상 출력:

<!-- lab: expect -->
```text
  state: messages=5 bytes=312 first_seq=1 last_seq=5 consumers=0
  state: messages=5 bytes=312 first_seq=1 last_seq=5 consumers=0
sync_interval: 120초
```

파일 저장 스트림은 재시작 후에도 그대로입니다. `sync_interval` 120초는 서버가 블록 파일을 디스크에 강제로 동기화(fsync)하는 주기입니다. 프로세스가 죽어도 운영체제가 받은 쓰기는 남지만, **전원이 나가면 마지막 동기화 이후 최대 2분치가 사라질 수 있습니다.** 그래서 운영에서는 복제본 3개(05강)로 다른 서버에 사본을 두고, 꼭 필요하면 `sync_interval: always`(매번 동기화, 처리량 감소)를 씁니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 한 서브젝트는 계정당 스트림 하나 | 저장 위치가 하나로 정해져야 함 | 서브젝트 체계를 스트림 단위로 설계. 같은 데이터가 둘 필요하면 mirror·sources |
| 중복 제거는 창(기본 2분) 안에서만 | 메시지 ID를 메모리에 기억하는 비용 | 창을 늘리면 메모리 증가. 장기 중복은 업무 키로 |
| 같은 ID의 두 번째 본문은 버려짐 | 첫 저장이 기준 | 재시도는 같은 본문으로. 다른 업무에 같은 ID를 재사용하지 않음 |
| ACK해도 limits 스트림에서는 안 지워짐 | limits는 한도만 봄 | 처리 후 삭제가 필요하면 workqueue·interest |
| interest 스트림은 소비자가 없으면 바로 삭제 | 관심 있는 대상이 없음 | 소비자를 먼저 만든 뒤 발행 |
| workqueue는 겹치는 소비자 금지 | 한 메시지를 한 곳만 처리해야 함 | 소비자 하나를 공유하거나 필터를 나눔 |
| fsync 기본 2분 | 처리량을 위해 묶어서 동기화 | 복제본 3개, 꼭 필요하면 `sync_interval: always` |
| memory 저장은 재시작하면 사라짐 | 메모리에만 있음 | 임시 데이터에만 사용 |
| 계정 JetStream 용량 한도 | 서버·계정 설정 `max_memory`·`max_file` | `nt account`로 사용량과 한도 확인(06강) |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| JetStream 발행이 `no responders` | 서브젝트를 담는 스트림이 없음, JetStream이 꺼짐, 클러스터에서 스트림 리더가 없음(05강) | `nt stream ls`, `nt stream info 이름`, `mon /jsz` |
| 스트림 생성이 `subjects overlap` | 다른 스트림이 같은 서브젝트를 이미 가짐 | `nt stream ls`, 각 스트림 `subjects=` |
| `maximum messages exceeded` | `discard=new`이고 한도 도달 | `nt stream info 이름`의 `limits`·`state` |
| 메시지가 예상보다 빨리 사라짐 | `max_age`·`max_msgs`·interest·workqueue 규칙 | `nt stream info`의 `first_seq` 변화 |
| 재시도했는데 중복 저장됨 | 메시지 ID 없음 또는 중복 제거 창 초과 | `nt stream get 이름 --seq N`에서 `Nats-Msg-Id` 확인 |
| 디스크가 계속 참 | 한도 없는 limits 스트림 | `mon /jsz '{storage, bytes}'`, 스트림마다 `max_bytes`·`max_age` 설정 |

## 확인 문제

1. PubAck를 받았다는 것은 무엇을 보장하고, 무엇을 보장하지 않나요?
2. LAB 3-3에서 같은 ID로 다른 본문을 보냈을 때 어떤 본문이 남았고, 그 이유는?
3. 주문 이벤트를 1년 보관해야 하고, 처리 후 지우면 안 됩니다. 보존 정책과 버림 정책은?
4. LAB 3-5 interest 스트림에서 첫 메시지가 PubAck를 받고도 사라진 이유는?
5. 서버 프로세스가 `kill -9`로 죽는 것과 전원이 나가는 것은 데이터 손실 면에서 어떻게 다른가요?

<details>
<summary>답 보기</summary>

1. 스트림이 그 메시지를 받아들여 순번을 붙였다는 것(클러스터면 복제본 과반 저장)을 보장합니다. 소비자가 읽거나 처리했다는 것, 전원 차단에도 디스크에 동기화됐다는 것은 보장하지 않습니다.
2. 처음 본문(`amount=7`)입니다. 중복 제거 창 안에서 같은 ID는 저장하지 않고 처음 순번만 돌려주기 때문입니다.
3. `retention=limits`, `max_age=8760h`(1년), `discard=old`. 처리(ACK)와 상관없이 기간 한도로만 지워져야 하기 때문입니다.
4. interest는 관심 있는 소비자가 ACK할 때까지만 보관하는데, 그때는 소비자가 하나도 없어 지킬 대상이 없었기 때문입니다.
5. `kill -9`는 운영체제가 이미 받은 쓰기를 보존하므로 PubAck를 받은 메시지는 남습니다. 전원 차단은 아직 fsync되지 않은 데이터(기본 최대 2분치)를 잃을 수 있습니다.

</details>
