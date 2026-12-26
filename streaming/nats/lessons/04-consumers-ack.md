# 04. 소비자(consumer)·ACK 딥다이브 — 어디까지 줬고, 무엇을 확인받았나

[← 03 스트림·발행](03-streams-publishing.md) · [학습 순서](../learning-path.md) · [다음: 05 클러스터·Raft·복구 →](05-raft-recovery.md)

[용어 사전](../glossary.md) · [공식 문서: 소비자](https://docs.nats.io/nats-concepts/jetstream/consumers) · [Ack responses and redelivery](https://docs.nats.io/learn/jetstream/acknowledgment) · [Pull consumers](https://docs.nats.io/learn/jetstream/pull-consumers)

메시지를 처리했어도 서버가 정해진 시간 안에 확인 응답(ACK)을 받지 못하면 같은 메시지를 다시 보낼 수 있습니다. JetStream에 남은 전달 기록과 확인 기록을 비교해 재전송 이유를 찾습니다.

이 강의를 마치면:

- durable pull 소비자를 만들고 `delivered`·`ack_floor`·`num_ack_pending`·`num_pending`을 읽습니다.
- ACK·NAK·TERM·in-progress가 각각 서버 상태를 어떻게 바꾸는지 확인합니다.
- AckWait가 지나 재전달되고, MaxDeliver에 닿으면 더 주지 않는 것과 그 알림(advisory)을 봅니다.
- 소비자 하나를 작업자 둘이 나눠 읽는 경우와 소비자 둘이 각자 읽는 경우를 비교합니다.
- 처리 시간이 AckWait보다 길 때 생기는 중복 처리를 재현하고 in-progress로 막습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 소비자(consumer) | 열람 기록 카드 | 어떤 메시지를 보냈고 어디까지 처리 확인을 받았는지 서버가 관리하는 상태 |
| durable | 이름 붙은 카드 | 프로그램의 연결이 끊긴 후에도 전달 기록을 유지할 수 있도록 이름을 붙인 소비자 |
| pull / push | 내가 가서 가져옴 / 집으로 배달 | pull은 클라이언트가 `fetch(N)`으로 요청, push는 서버가 정해진 서브젝트로 계속 보냄. 새 코드는 pull 권장 |
| 전달 순번(consumer_seq) | 카드에 적힌 전달 횟수 | 이 소비자가 전달을 시도할 때마다 1 증가. 재전달도 증가 |
| delivered | 어디까지 줬나 | 마지막으로 전달한 stream_seq·consumer_seq |
| ack_floor | 빈틈없이 확인된 마지막 위치 | 이 순번까지는 모두 ACK됨. 중간에 미확인이 하나라도 있으면 거기서 멈춤 |
| ack pending | 줬는데 대답 없음 | 전달했지만 ACK가 안 온 메시지 수. 한도 `max_ack_pending`(기본 1,000) |
| num_pending | 아직 안 준 것 | 필터에 맞고 아직 전달 안 한 메시지 수 |
| ACK / NAK / TERM | 처리 완료 / 다시 줘 / 포기 | ACK는 완료, NAK는 즉시(또는 지연 후) 재전달 요청, TERM은 다시 주지 말라는 표시 |
| in-progress(+WPI) | "아직 하는 중이에요" | AckWait 타이머를 다시 시작시켜 재전달을 미룸 |
| AckWait | 대답 기다리는 시간 | 이 시간 안에 응답이 없으면 재전달 대상. 기본 30초 |
| MaxDeliver | 최대 전달 횟수 | 이 횟수만큼 전달하고도 ACK가 없으면 더 주지 않음. 기본 -1(무제한). 자동 DLQ 이동은 아님 |
| advisory | 서버 공지 | `$JS.EVENT.ADVISORY.*` 서브젝트로 서버가 보내는 이벤트(최대 전달 도달, TERM 등) |

## 2. 구조

**그림 4-1. 물리 구조: 소비자 상태가 놓이는 곳**

```mermaid
flowchart TB
    subgraph HOST["내 컴퓨터"]
        subgraph PROC["nats-server 프로세스"]
            STR["스트림 TASKS<br/>메시지 블록 인덱스"]
            CON["소비자 workers<br/>delivered · ack_floor · pending 맵 · 재전달 타이머"]
            WAITQ["대기 중인 pull 요청<br/>최대 512개(max_waiting)"]
        end
        subgraph DISK["저장 디렉터리 streams/TASKS"]
            BLK[("msgs/1.blk")]
            OD[("obs/workers/o.dat<br/>소비자 상태")]
        end
        W1["작업자 1<br/>fetch(batch=3)"]
        W2["작업자 2<br/>fetch(batch=3)"]
    end
    W1 -->|"$JS.API.CONSUMER.MSG.NEXT.TASKS.workers"| WAITQ
    W2 -->|"pull 요청"| WAITQ
    WAITQ -->|"요청 순서대로 배정"| CON
    CON -->|"메시지 읽기"| STR
    STR -->|"읽기"| BLK
    CON -->|"전달 MSG + ACK 회신 주소"| W1
    W1 -->|"+ACK를 $JS.ACK.TASKS.workers.…로"| CON
    CON -.->|"상태 저장"| OD
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class STR,CON,WAITQ proc
    class BLK,OD store
    class W1,W2 ext
```

| 구성 요소 | 하는 일 |
| --- | --- |
| 소비자 상태 | 전달 위치, ack_floor, 미확인 메시지 맵(순번 → 전달 횟수·시각), 재전달 대기열 |
| pull 요청 대기열 | 작업자가 보낸 "N개 주세요" 요청을 줄 세움. 메시지가 오면 요청 순서대로 나눠 줌 |
| ACK 회신 주소 | 전달된 메시지마다 `$JS.ACK.<스트림>.<컨슈머>.<전달횟수>.<stream_seq>.<consumer_seq>.<시각>.<남은수>` 형태의 응답 주소가 붙음. 메타데이터도 여기서 읽음 |
| `o.dat` | 소비자 상태를 디스크에 저장. 서버를 재시작해도 이어서 전달 |

**그림 4-2. 논리 구조: 스트림 순번과 소비자의 위치 표시**

```mermaid
flowchart LR
    S1["seq 1<br/>ACK됨"] -->|"다음"| S2["seq 2<br/>전달·미확인"]
    S2 -->|"다음"| S3["seq 3<br/>ACK됨"]
    S3 -->|"다음"| S4["seq 4<br/>아직 안 줌"]
    S4 -->|"다음"| S5["seq 5<br/>아직 안 줌"]
    AF["ack_floor = 1"] -.->|"빈틈없이 확인된 끝"| S1
    DL["delivered = 3"] -.->|"마지막으로 준 것"| S3
    AP["ack pending = 1 (seq 2)"] -.->|"AckWait 지나면 재전달"| S2
    NP["num_pending = 2"] -.->|"남은 것"| S4
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class S1,S2,S3,S4,S5 store
    class AF,DL,AP,NP ctrl
```

**핵심 규칙:** 소비자는 스트림마다 여러 개 둘 수 있고 서로 독립입니다. 같은 소비자를 작업자 여러 명이 읽으면 **일을 나눠 갖고**, 다른 소비자끼리는 **같은 메시지를 각자 받습니다**. Core의 큐 그룹과 일반 구독의 관계와 같지만, 여기서는 서버가 확인·재전달까지 책임집니다.

## 3. 동작 흐름

**그림 4-3. 동작 흐름: pull·ACK·재전달**

```mermaid
sequenceDiagram
    autonumber
    participant W as 작업자
    participant C as 소비자 (서버)
    participant DB as 업무 DB
    W->>C: fetch(batch=1)
    C-->>W: seq 7 (전달 1회차, reply=$JS.ACK...)
    W->>DB: 처리 + 업무 키 기록 (커밋)
    alt 정상
        W->>C: +ACK
        C->>C: pending에서 제거, ack_floor 이동
    else 작업자가 커밋 후 ACK 전에 죽음
        Note over C: AckWait(30초) 경과
        C-->>W: seq 7 재전달 (전달 2회차)
        W->>DB: 업무 키가 이미 있음 → 건너뜀
        W->>C: +ACK
    end
```

1. 작업자가 pull 요청을 보내면 소비자가 다음 메시지를 골라 전달하고 "미확인" 맵에 넣은 뒤 AckWait 타이머를 겁니다.
2. 처리 결과에 따라 ACK(완료), NAK(다시), TERM(포기), in-progress(타이머 연장)를 메시지의 회신 주소로 보냅니다.
3. AckWait 안에 아무 응답이 없으면 재전달 대상이 됩니다. 다음 pull 요청에 같은 stream_seq가 **전달 횟수만 늘어서** 다시 나갑니다.
4. **ACK를 처리 전에 보내면** 작업자가 죽을 때 업무가 누락되고, **처리 후에 보내면** ACK 전에 죽을 때 업무가 두 번 실행됩니다. 두 시스템(NATS와 DB) 사이의 이 틈은 ACK 설정으로 없앨 수 없고, 업무 키로 중복을 걸러야 합니다.

**그림 4-4. 상태 변화: 소비자 안에서 메시지 하나의 상태**

```mermaid
stateDiagram-v2
    state "전달 대기" as WAITING
    state "전달됨·미확인" as PENDING
    state "확인 완료" as ACKED
    state "재전달 대기" as REDELIVER
    state "포기" as DONE_FAIL
    [*] --> WAITING: 스트림에 저장
    WAITING --> PENDING: pull 요청에 전달
    PENDING --> ACKED: +ACK
    PENDING --> PENDING: in-progress (AckWait 다시 시작)
    PENDING --> REDELIVER: NAK 또는 AckWait 초과
    REDELIVER --> PENDING: 다음 pull에 재전달 (전달 횟수 +1)
    REDELIVER --> DONE_FAIL: 전달 횟수 = MaxDeliver (advisory 발행)
    PENDING --> DONE_FAIL: TERM (advisory 발행)
    ACKED --> [*]
    DONE_FAIL --> [*]
```

`포기` 상태가 되어도 메시지는 **스트림에 그대로 남습니다**(limits 정책이면). 소비자가 더 이상 주지 않을 뿐입니다. 실패한 메시지를 따로 모으려면 advisory를 구독해 별도 스트림에 복사하는 처리를 직접 만들어야 합니다.

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 이 코스 명령 | 소비자 설정 키 |
| --- | --- | --- | --- |
| durable pull 소비자 | 이름 있는 열람 기록 | `nt consumer add 스트림 이름` | `durable_name` |
| ACK 정책 | 메시지마다 / 누적 / 안 받음 | `--ack explicit`·`all`·`none` | `ack_policy` |
| 시작 위치 | 전부·새것만·마지막·특정 순번 | `--deliver all`·`new`·`last`, `--start-seq N` | `deliver_policy`, `opt_start_seq` |
| 필터 | 스트림 서브젝트 중 일부만 | `--filter 'tasks.sms'` | `filter_subject(s)` |
| AckWait | 응답 대기 시간 | `--ack-wait 30s` | `ack_wait` |
| 재전달 상한 | 최대 전달 횟수 | `--max-deliver 5` | `max_deliver` |
| BackOff | 재전달 간격을 점점 늘림 | `--backoff 1s,5s,30s` | `backoff`(AckWait 대신) |
| 동시 처리 한도 | 미확인 최대 개수 | `--max-ack-pending N` | `max_ack_pending` |
| 꺼내기 | N개 받아 처리 | `nt consumer next 스트림 이름 --count N --act ack` | API `CONSUMER.MSG.NEXT` |
| 처리 응답 | ACK·NAK(지연)·TERM·in-progress | `--act ack`·`nak [--nak-delay S]`·`term`·`wpi`, `--hold S --wpi` | `+ACK` `-NAK` `+TERM` `+WPI` |
| 상태 보기 | 위치·미확인·남은 수 | `nt consumer info 스트림 이름` | API `CONSUMER.INFO` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　확인 응답을 보낸 시점 → 같은 메시지의 재전달 횟수

1. **Skydive에 요청** “이 실습에서 ‘확인 응답을 보낸 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 4-1. 소비자 상태 읽기와 ack&#95;floor’입니다.
3. **결과 확인** **같은 메시지의 재전달 횟수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 일치했다면 해당 값을 만든 입력이나 코드 한 줄을 직접 설명하세요.

**마무리 질문** LAB 4-1에서 3번을 ACK했는데 ack&#95;floor가 1인 이유는?

실행기 계획 · 출력 대조 11 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source streaming/nats/labs/env.sh
lab_up > /dev/null
nats_reset
nt stream add TASKS --subjects 'tasks.>' > /dev/null
nt js pub tasks.email 'mail-{i}' --count 3 --quiet
nt js pub tasks.sms 'sms-{i}' --count 2 --quiet
```

예상 출력:

<!-- lab: expect -->
```text
저장 요청 3건 완료 → tasks.email
저장 요청 2건 완료 → tasks.sms
```

스트림에는 순번 1~3이 `tasks.email`, 4~5가 `tasks.sms`로 들어 있습니다.

### LAB 4-1. 소비자 상태 읽기와 ack_floor

```bash
nt consumer add TASKS workers
nt consumer next TASKS workers --act ack
nt consumer next TASKS workers --act none
nt consumer next TASKS workers --act ack
nt consumer info TASKS workers
```

예상 출력:

<!-- lab: expect -->
```text
consumer workers: ack=explicit ack_wait=30s max_deliver=-1 filter=- deliver=all
  delivered: stream_seq=0 consumer_seq=0
  ack_floor: stream_seq=0 consumer_seq=0
  num_ack_pending=0 num_redelivered=0 num_pending=5
msg stream_seq=1 consumer_seq=1 delivered=1 pending=4 subject=tasks.email data=mail-1 → ACK
msg stream_seq=2 consumer_seq=2 delivered=1 pending=3 subject=tasks.email data=mail-2 → NONE
msg stream_seq=3 consumer_seq=3 delivered=1 pending=2 subject=tasks.email data=mail-3 → ACK
consumer workers: ack=explicit ack_wait=30s max_deliver=-1 filter=- deliver=all
  delivered: stream_seq=3 consumer_seq=3
  ack_floor: stream_seq=1 consumer_seq=1
  num_ack_pending=1 num_redelivered=0 num_pending=2
```

| 값 | 읽는 법 |
| --- | --- |
| `delivered: stream_seq=3` | 3번까지 전달함 |
| `ack_floor: stream_seq=1` | 2번이 아직 미확인이라 3번을 ACK했어도 바닥은 1에 머묾 |
| `num_ack_pending=1` | 2번 하나가 대답을 기다리는 중 |
| `num_pending=2` | 4·5번이 아직 전달 전 |

"가장 큰 ACK 번호"를 처리 완료 위치로 보면 2번을 놓칩니다. 처리 진행은 **ack_floor와 미확인 목록**으로 판단합니다.

### LAB 4-2. NAK — 지금 다시 주세요

```bash
nt consumer add TASKS retry-now > /dev/null
nt consumer next TASKS retry-now --act nak
nt consumer next TASKS retry-now --act ack
nt consumer info TASKS retry-now | tail -1
```

예상 출력:

<!-- lab: expect -->
```text
msg stream_seq=1 consumer_seq=1 delivered=1 pending=4 subject=tasks.email data=mail-1 → NAK
msg stream_seq=1 consumer_seq=2 delivered=2 pending=4 subject=tasks.email data=mail-1 → ACK
  num_ack_pending=0 num_redelivered=0 num_pending=4
```

같은 `stream_seq=1`이 `consumer_seq=2`, `delivered=2`로 다시 왔습니다. 스트림에 새 메시지가 생긴 것이 아니라 **같은 메시지의 두 번째 전달**입니다. 처리 코드는 메타데이터의 전달 횟수(`delivered`)로 재전달인지 알 수 있습니다.

### LAB 4-3. AckWait 초과와 MaxDeliver, 그리고 advisory

AckWait 1초, 최대 2번 전달하는 소비자를 만들고 ACK 없이 두 번 받습니다. 최대 전달에 닿으면 서버가 보내는 advisory도 함께 구독합니다.

```bash
nt consumer add TASKS fragile --ack-wait 1s --max-deliver 2 > /dev/null
bgrun adv nt sub '$JS.EVENT.ADVISORY.CONSUMER.MAX_DELIVERIES.TASKS.fragile' --count 1 --timeout 6 --tag adv
nt consumer next TASKS fragile --act none
sleep 1.3
nt consumer next TASKS fragile --act none
sleep 1.3
nt consumer next TASKS fragile --act ack
bgwait adv | sed 's/: {.*"stream_seq":\([0-9]*\).*"deliveries":\([0-9]*\).*/: stream_seq=\1 deliveries=\2/'
nt stream get TASKS --seq 1
```

예상 출력:

<!-- lab: expect -->
```text
msg stream_seq=1 consumer_seq=1 delivered=1 pending=4 subject=tasks.email data=mail-1 → NONE
msg stream_seq=1 consumer_seq=2 delivered=2 pending=4 subject=tasks.email data=mail-1 → NONE
msg stream_seq=2 consumer_seq=3 delivered=1 pending=3 subject=tasks.email data=mail-2 → ACK
[adv] $JS.EVENT.ADVISORY.CONSUMER.MAX_DELIVERIES.TASKS.fragile: stream_seq=1 deliveries=2
[adv] 받음 1건
seq=1 subject=tasks.email data=mail-1
```

1번 메시지는 두 번 전달된 뒤 더 이상 오지 않고, 세 번째 pull은 다음 메시지(2번)를 받았습니다. 서버는 `MAX_DELIVERIES` advisory로 이 사실을 알렸고, 1번 메시지는 스트림에 그대로 있습니다. **MaxDeliver는 "그만 준다"이지 "다른 곳으로 옮긴다"가 아닙니다.** 실패 메시지 보관함(DLQ)이 필요하면 이 advisory를 구독해 `nt stream get`으로 원본을 꺼내 별도 스트림에 넣는 처리를 만듭니다.

### LAB 4-4. TERM — 다시 주지 마세요

형식이 잘못돼 몇 번을 다시 받아도 처리할 수 없는 메시지는 TERM으로 끝냅니다.

```bash
nt consumer add TASKS strict > /dev/null
nt consumer next TASKS strict --act term
nt consumer next TASKS strict --act ack
nt consumer info TASKS strict | sed -n '3,4p'
```

예상 출력:

<!-- lab: expect -->
```text
msg stream_seq=1 consumer_seq=1 delivered=1 pending=4 subject=tasks.email data=mail-1 → TERM
msg stream_seq=2 consumer_seq=2 delivered=1 pending=3 subject=tasks.email data=mail-2 → ACK
  ack_floor: stream_seq=2 consumer_seq=2
  num_ack_pending=0 num_redelivered=0 num_pending=3
```

TERM한 1번은 재전달되지 않고 다음 pull은 2번을 받았습니다. TERM도 ACK처럼 미확인 목록에서 빠지므로 `ack_floor`가 2까지 올라갑니다. **ack_floor는 "처리 성공" 위치가 아니라 "더 이상 기다리지 않는" 위치입니다.**

### LAB 4-5. 소비자 하나를 나눠 읽기 vs 소비자 둘이 각자 읽기

작업자 둘이 **같은 소비자** `pool`에서 동시에 꺼내면 5건을 나눠 갖습니다.

```bash
nt consumer add TASKS pool > /dev/null
nt consumer next TASKS pool --count 5 --timeout 1 > /tmp/w1.log & P1=$!
nt consumer next TASKS pool --count 5 --timeout 1 > /tmp/w2.log & P2=$!
wait $P1 $P2
cat /tmp/w1.log /tmp/w2.log | grep -c '^msg' | sed 's/^/둘이 받은 합계: /'
cat /tmp/w1.log /tmp/w2.log | grep -o 'stream_seq=[0-9]*' | sort -u | wc -l | sed 's/^/서로 다른 메시지: /'
```

예상 출력:

<!-- lab: expect -->
```text
둘이 받은 합계: 5
서로 다른 메시지: 5
```

**서로 다른 소비자** 두 개는 같은 5건을 각자 다 받습니다.

```bash
nt consumer add TASKS audit-a > /dev/null; nt consumer add TASKS audit-b > /dev/null
nt consumer next TASKS audit-a --count 5 | grep -c '^msg' | sed 's/^/audit-a: /'
nt consumer next TASKS audit-b --count 5 | grep -c '^msg' | sed 's/^/audit-b: /'
```

예상 출력:

<!-- lab: expect -->
```text
audit-a: 5
audit-b: 5
```

작업 분배는 소비자 하나 + 작업자 여러 명, 서로 다른 용도(알림·감사·통계)는 용도마다 소비자 하나입니다. 필터 소비자는 스트림 순번과 전달 순번이 다르게 붙습니다.

```bash
nt consumer add TASKS sms-only --filter 'tasks.sms' | sed -n 4p
nt consumer next TASKS sms-only --count 2
```

예상 출력:

<!-- lab: expect -->
```text
  num_ack_pending=0 num_redelivered=0 num_pending=2
msg stream_seq=4 consumer_seq=1 delivered=1 pending=1 subject=tasks.sms data=sms-1 → ACK
msg stream_seq=5 consumer_seq=2 delivered=1 pending=0 subject=tasks.sms data=sms-2 → ACK
```

### LAB 4-6. 처리가 AckWait보다 길면 — 중복 처리와 in-progress

AckWait 2초인 소비자에서 작업자 A가 4초 걸리는 처리를 시작하고, 2.5초 뒤 작업자 B가 꺼냅니다.

```bash
nt consumer add TASKS slowjob --ack-wait 2s --deliver new > /dev/null
nt js pub tasks.report 'report-1' > /dev/null
nt consumer next TASKS slowjob --hold 4 > /tmp/a.log & PA=$!
sleep 2.5; nt consumer next TASKS slowjob | sed 's/^/B: /'
wait $PA; sed 's/^/A: /' /tmp/a.log
```

예상 출력:

<!-- lab: expect -->
```text
B: msg stream_seq=6 consumer_seq=2 delivered=2 pending=0 subject=tasks.report data=report-1 → ACK
A: msg stream_seq=6 consumer_seq=1 delivered=1 pending=0 subject=tasks.report data=report-1 → ACK
A:   4초 처리 끝
```

A가 아직 처리 중인데 AckWait가 지나 B가 **같은 메시지(stream_seq 같음, delivered=2)**를 받아 처리했습니다. 업무가 두 번 실행된 것입니다. 이번에는 A가 1초마다 in-progress를 보냅니다.

```bash
nt js pub tasks.report 'report-2' > /dev/null
nt consumer next TASKS slowjob --hold 4 --wpi > /tmp/a.log & PA=$!
sleep 2.5; nt consumer next TASKS slowjob | sed 's/^/B: /'
wait $PA; sed 's/^/A: /' /tmp/a.log
```

예상 출력:

<!-- lab: expect -->
```text
B: 가져온 메시지 없음
A: msg stream_seq=7 consumer_seq=3 delivered=1 pending=0 subject=tasks.report data=report-2 → ACK
A:   4초 처리 끝 (1초마다 in_progress 보냄)
```

in-progress가 AckWait 타이머를 계속 다시 시작해 B는 아무것도 받지 않았습니다. 처리 시간이 들쭉날쭉하면 AckWait를 무작정 늘리기보다 in-progress를 보내는 편이 작업자가 실제로 죽었을 때 빨리 재전달됩니다.

### LAB 4-7. 재전달을 업무 중복으로 만들지 않기

[실제 서버 정확성 검사](../labs/native.md)의 업무 원장 결과를 봅니다. 같은 주문(amount=7)이 NAK 때문에 두 번 전달됐을 때, 단순 합계와 업무 키로 중복을 거른 합계를 비교합니다.

```bash
natspy -B streaming/nats/labs/native_lab.py --run-local --server-binary "$NATS_BIN" | jq -c '.business'
```

예상 출력:

<!-- lab: expect -->
```text
{"deliveries":2,"naive_total":14,"idempotent_total":7,"applied_business_keys":1,"transactional_database":false}
```

전달 2번을 그대로 더하면 14, 업무 키(주문 ID)로 한 번만 반영하면 7입니다. 실제 서비스에서는 업무 키를 DB의 고유 제약과 같은 트랜잭션에 넣어 "처리했다"와 "기록했다"를 한 번에 커밋합니다(`transactional_database: false`는 이 검사가 메모리 원장이라는 표시).

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 기본은 최소 한 번 전달 | ACK와 업무 커밋이 서로 다른 시스템 | 업무 키·고유 제약으로 멱등 처리 |
| ack_floor ≠ 최대 ACK 번호 | 중간 미확인이 바닥을 붙잡음 | 진행률은 ack_floor + 미확인 목록으로 |
| AckWait 기본 30초 | 서버가 작업자 생존을 알 방법이 응답뿐 | 긴 처리는 in-progress, 들쭉날쭉하면 BackOff |
| MaxDeliver 기본 무제한 | 설정 안 하면 독성 메시지를 영원히 재전달 | 3~5 정도로 제한하고 advisory로 실패 보관 처리 |
| MaxDeliver 도달 ≠ DLQ 이동 | 소비자가 주지 않을 뿐 메시지는 스트림에 남음 | advisory 구독 → 원본 복사 → 별도 스트림 |
| `max_ack_pending` 기본 1,000 | 미확인이 쌓이면 더 주지 않음(흐름 제어) | 작업자 동시 처리 수에 맞춤. 너무 작으면 처리량 감소 |
| pull 대기 요청 최대 512개(`max_waiting`) | 서버 메모리 보호 | 작업자 수가 많으면 설정 확인 |
| ACK 정책 기본값이 도구마다 다름 | JetStream API는 생략 시 `none`, SDK·CLI는 보통 `explicit` | 소비자를 만들 때 항상 명시 |
| 같은 이름으로 지우고 다시 만들면 처음부터 | 상태가 새로 생성됨 | 소비자 삭제는 읽기 위치 초기화로 보고 신중히 |
| 순서 보장은 미확인 1개일 때만 | 재전달이 나중 메시지 뒤로 갈 수 있음 | 엄격한 순서가 필요하면 `max_ack_pending=1` 또는 ordered 소비자 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 같은 메시지가 계속 다시 옴 | ACK를 안 보내거나 AckWait보다 처리가 김 | `nt consumer info`의 `num_redelivered`, 메타데이터 `delivered` |
| 메시지가 남았는데 더 안 옴 | `max_ack_pending`에 도달(미확인이 꽉 참) | `num_ack_pending`와 설정값 비교 |
| 특정 메시지만 영영 처리 안 됨 | MaxDeliver 도달 또는 TERM | `$JS.EVENT.ADVISORY.CONSUMER.MAX_DELIVERIES.>` 구독, `nt stream get` |
| 작업자를 늘렸는데 같은 메시지를 둘 다 받음 | 작업자마다 서로 다른 소비자를 만듦 | 소비자 이름이 같은지 확인 |
| 재시작 후 처음부터 다시 읽음 | ephemeral 소비자였거나 durable을 삭제·재생성 | `nt consumer info`의 `delivered` |
| workqueue 스트림에 소비자 생성 실패 | 필터가 겹침 | 03강 LAB 3-5 |

## 확인 문제

1. LAB 4-1에서 3번을 ACK했는데 ack_floor가 1인 이유는?
2. NAK와 AckWait 초과는 둘 다 재전달을 일으킵니다. 무엇이 다른가요?
3. MaxDeliver=3에 도달한 메시지는 어디에 있고, 운영자는 어떻게 알 수 있나요?
4. 결제 작업자가 "DB 커밋 → ACK" 순서로 처리합니다. 커밋 직후 프로세스가 죽으면 무슨 일이 생기고, 어떻게 막나요?
5. 알림 서비스와 감사 서비스가 같은 주문 스트림을 각자 전부 받아야 합니다. 소비자를 몇 개 만들어야 하나요?

<details>
<summary>답 보기</summary>

1. 2번이 아직 미확인이기 때문입니다. ack_floor는 그 순번까지 빈틈없이 확인된 위치라 중간에 하나라도 남으면 올라가지 않습니다.
2. NAK는 작업자가 명시적으로 "다시"를 요청해 즉시(또는 지정 지연 후) 재전달됩니다. AckWait 초과는 아무 응답이 없어 서버가 시간 초과로 판단한 것입니다. BackOff는 시간 초과 재전달에만 적용됩니다.
3. 스트림에 그대로 있고(limits 정책), 소비자가 더 주지 않을 뿐입니다. `$JS.EVENT.ADVISORY.CONSUMER.MAX_DELIVERIES.<스트림>.<컨슈머>` advisory로 알 수 있습니다.
4. ACK가 안 갔으므로 AckWait 뒤 재전달되어 결제가 두 번 시도됩니다. 결제 ID를 DB 고유 제약으로 두고 같은 트랜잭션에서 기록해, 두 번째 처리는 "이미 있음"으로 건너뛰고 ACK만 보냅니다.
5. 두 개입니다. 용도마다 소비자 하나씩 두면 각자 전체를 받고 서로의 진행에 영향을 주지 않습니다. 각 서비스의 작업자가 여러 대면 그 서비스의 소비자 하나를 같이 읽습니다.

</details>
