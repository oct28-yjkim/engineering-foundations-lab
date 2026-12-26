# 07. KV·Object Store 딥다이브와 소스 읽기 — 스트림 위에 얹은 저장소

[← 06 보안·운영](06-security-operations.md) · [학습 순서](../learning-path.md) · [심화: 가설·실험 과제 →](../advanced/README.md)

[용어 사전](../glossary.md) · [공식 문서: Key/Value Store](https://docs.nats.io/nats-concepts/jetstream/key-value-store) · [Object Store](https://docs.nats.io/nats-concepts/jetstream/obj_store) · [소스 지도](../source-reading.md)

설정값 하나와 큰 파일은 JetStream에 어떻게 저장될까요? KV는 키별로 값의 변경 이력을 남기고 Object Store는 파일을 여러 조각으로 나눠 저장합니다. 두 방식이 실제로 만든 스트림을 열어 봅니다.

이 강의를 마치면:

- KV 버킷을 만들고 그 밑의 스트림·서브젝트·순번이 키·값·revision과 어떻게 대응하는지 봅니다.
- 기대 revision이 맞을 때만 쓰는 비교 후 쓰기(CAS)로 동시 수정 충돌을 막습니다.
- watch·삭제 표식·history·purge·TTL이 스트림에서 어떤 메시지로 남는지 확인합니다.
- 파일을 Object Store에 올리고 조각 수와 SHA-256 다이제스트로 내려받은 파일을 검증합니다.
- nats-server 2.15.0 소스에서 강의에 나온 기본값(4222, 1MiB, AckWait 30초 등)의 정의를 찾습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| KV 버킷(bucket) | 이름표 붙은 서랍장 | 여러 키와 값을 담는 저장 단위. `config` 버킷을 만들면 `KV_config` 스트림이 생깁니다. |
| 키(key) | 서랍 이름 | 값을 저장하거나 찾을 때 쓰는 이름. `app.mode`처럼 점으로 나눌 수 있습니다. |
| revision | 서랍에 넣은 순서 번호 | 값을 저장할 때 부여하는 버전 번호. 버킷 전체에서 증가하는 스트림 순번을 사용합니다. |
| history | 서랍마다 남기는 이전 값 수 | `max_msgs_per_subject`. 기본 1, 최대 64 |
| CAS(비교 후 쓰기) | "내가 본 게 3번이면 바꿔" | `update(key, value, last=rev)`. 그사이 누가 바꿨으면 거부 |
| create | 빈 서랍일 때만 넣기 | 키가 없을 때만 쓰기. 분산 잠금·선착순에 씀 |
| 삭제 표식(DEL) | "비었음" 쪽지 | 삭제도 메시지 하나(헤더 `KV-Operation: DEL`). 이전 값은 history에 남음 |
| purge(키) | 서랍 통째로 비우기 | 그 키의 이전 값을 모두 지우고 표식 하나만 남김(`PURGE`) |
| watch | 서랍 감시 카메라 | 키 변화를 실시간으로 받음. 내부적으로 순서 보장 소비자(consumer) |
| TTL | 유통기한 | 버킷의 `max_age`. 지나면 값이 사라짐 |
| Object Store | 큰 짐 보관소 | 스트림 `OBJ_<버킷>`. 파일을 조각(chunk) 메시지로 나누고 메타데이터 메시지 하나를 따로 둠 |
| 다이제스트(digest) | 짐 무게·지문 | 파일 전체의 SHA-256. 내려받은 뒤 같은지 비교 |

## 2. 구조

**그림 7-1. 물리 구조: KV 버킷과 Object Store가 디스크에 놓이는 곳**

```mermaid
flowchart TB
    subgraph HOST["내 컴퓨터"]
        subgraph PROC["nats-server 프로세스"]
            KVS["스트림 KV_config<br/>서브젝트 $KV.config.>"]
            OBS["스트림 OBJ_files<br/>서브젝트 $O.files.C.> · $O.files.M.>"]
        end
        subgraph DIR["jetstream/$G/streams"]
            KVD[("KV_config/msgs/1.blk")]
            OBD[("OBJ_files/msgs/1.blk<br/>조각 메시지 + 메타 메시지")]
        end
        APP["애플리케이션<br/>kv.put · obs.put"]
    end
    APP -->|"PUB $KV.config.app.mode"| KVS
    APP -->|"PUB $O.files.C.(nuid) 조각들"| OBS
    KVS -->|"append"| KVD
    OBS -->|"append"| OBD
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class KVS,OBS proc
    class KVD,OBD store
    class APP ext
```

| 구성 요소 | 스트림 설정 |
| --- | --- |
| KV 버킷 | `max_msgs_per_subject=history`, `discard=new`, `allow_rollup_hdrs`(purge용), `allow_direct`(빠른 읽기), TTL이면 `max_age` |
| Object Store | 조각 서브젝트 `$O.<버킷>.C.<nuid>`, 메타 서브젝트 `$O.<버킷>.M.<이름 base64>`. 조각 기본 128KiB |
| 복제·백업 | 버킷 생성 때 복제본 수를 정하면 스트림 복제(05강)가 그대로 적용. 백업도 스트림 백업 |

**그림 7-2. 논리 구조: KV 개념과 스트림 개념의 대응**

```mermaid
flowchart LR
    B["버킷 config"] -->|"= 스트림"| S[("KV_config")]
    K["키 app.mode"] -->|"= 서브젝트"| SUBJ["$KV.config.app.mode"]
    V["값 + revision 3"] -->|"= 메시지 + 순번 3"| MSG["순번 3의 메시지"]
    H["history 5"] -->|"= 서브젝트별 한도"| LIM["max_msgs_per_subject=5"]
    D["삭제"] -->|"= 헤더 KV-Operation: DEL 메시지"| MSG
    W["watch"] -->|"= 순서 보장 소비자"| SUBJ
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class S,MSG store
```

**핵심 규칙:** KV는 **키 하나 단위**로만 원자적입니다. 키 두 개를 함께 바꾸는 트랜잭션은 없습니다. Object Store는 공유 파일 시스템이 아니라 "조각 메시지 묶음"이므로 부분 수정·추가 쓰기가 없고, 같은 이름으로 다시 올리면 새 조각을 저장한 뒤 옛 조각을 지웁니다.

## 3. 동작 흐름

**그림 7-3. 동작 흐름: 두 작업자가 같은 키를 CAS로 수정**

```mermaid
sequenceDiagram
    autonumber
    participant A as 작업자 A
    participant B as 작업자 B
    participant KV as 버킷 config (스트림)
    A->>KV: get app.mode
    KV-->>A: green (revision 2)
    B->>KV: get app.mode
    KV-->>B: green (revision 2)
    A->>KV: update app.mode=red, last=2
    KV-->>A: 성공 (revision 3)
    B->>KV: update app.mode=blue, last=2
    KV-->>B: 거부 wrong last sequence: 3
    Note over B: 다시 읽고(revision 3) 판단한 뒤 재시도
```

1. CAS는 발행 헤더 `Nats-Expected-Last-Subject-Sequence`로 구현됩니다. 서버는 그 서브젝트의 마지막 순번이 기대값과 같을 때만 저장합니다.
2. 같은 revision을 읽은 두 작업자 중 먼저 쓴 쪽만 성공하고, 나머지는 거부를 받아 다시 읽습니다. 잠금 없이 "잃어버린 갱신"을 막습니다.
3. `create`는 기대값 0(키 없음)으로 쓰는 것과 같아, 여러 작업자 중 한 명만 성공합니다(선출·분산 잠금).

**그림 7-4a. 상태 변화: 키를 만들고 갱신할 때**

```mermaid
stateDiagram-v2
    state "키 없음" as EMPTY
    state "값 있음" as VALUE
    [*] --> EMPTY
    EMPTY --> VALUE: put 또는 create
    VALUE --> EMPTY: TTL 만료
```

값을 바꿀 때 `put`은 새 값을 기록합니다. `update`는 기대한 마지막 리비전이 실제 값과 일치해야 성공합니다.

**그림 7-4b. 상태 변화: 삭제한 뒤 남는 기록**

```mermaid
stateDiagram-v2
    state "값 있음" as VALUE
    state "삭제 표식" as DEL
    state "purge 표식" as PURGE
    VALUE --> DEL: delete
    VALUE --> PURGE: purge
```

`delete`는 보관 범위 안의 이전 값을 남깁니다. `purge`는 이전 값도 지웁니다. 두 경우 모두 `put`이나 `create`로 값을 다시 쓸 수 있습니다.

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 이 코스 명령 | nats-py API |
| --- | --- | --- | --- |
| 버킷 생성 | history·TTL·복제본 | `nt kv add 버킷 --history 5 --ttl 1h` | `js.create_key_value(bucket=, history=, ttl=)` |
| 쓰기·읽기 | 최신 값과 revision | `nt kv put·get 버킷 키 [값]` | `kv.put`, `kv.get` |
| CAS | 기대 revision일 때만 | `nt kv update 버킷 키 값 --last N` | `kv.update(key, value, last=N)` |
| 없을 때만 쓰기 | 선착순·잠금 | `nt kv create 버킷 키 값` | `kv.create` |
| 삭제·purge | 표식 남김 / 이전 값 제거 | `nt kv del·purge 버킷 키` | `kv.delete`, `kv.purge` |
| 이력 | 키의 이전 값들 | `nt kv history 버킷 키` | `kv.history` |
| 감시 | 변화 실시간 수신 | `nt kv watch 버킷 '키패턴' --count N` | `kv.watch` |
| 키 목록 | 현재 키 | `nt kv keys 버킷` | `kv.keys` |
| 파일 올리기 | 조각으로 나눠 저장 | `nt obj put 버킷 파일 [--chunk N]` | `obs.put` |
| 파일 받기·정보 | 다이제스트 확인 | `nt obj get·info 버킷 이름` | `obs.get`, `obs.get_info` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　키의 변경 이력과 객체 크기 → 조회한 버전과 다시 읽은 내용

1. **Skydive에 요청** “이 실습에서 ‘키의 변경 이력과 객체 크기’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 7-1. KV 버킷 = 스트림’입니다.
3. **결과 확인** **조회한 버전과 다시 읽은 내용**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** LAB 7-1에서 app.limit의 revision이 1이 아니라 3인 이유는?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

```bash
source streaming/nats/labs/env.sh
lab_up > /dev/null
nats_reset
```

### LAB 7-1. KV 버킷 = 스트림

```bash
nt kv add config --history 5
nt stream info KV_config
nt kv put config app.mode blue
nt kv put config app.mode green
nt kv put config app.limit 10
nt kv get config app.mode
nt stream subjects KV_config
nt stream get KV_config --seq 2
```

예상 출력:

<!-- lab: expect -->
```text
bucket config: history=5 ttl=0s stream=KV_config
stream KV_config: subjects=$KV.config.> storage=file retention=limits replicas=1
  limits: max_per_subject=5 discard=new dupe_window=2m
  state: messages=0 bytes=0 first_seq=0 last_seq=0 consumers=0
app.mode = blue (revision 1)
app.mode = green (revision 2)
app.limit = 10 (revision 3)
app.mode = green (revision 2)
$KV.config.app.limit: 1
$KV.config.app.mode: 2
seq=2 subject=$KV.config.app.mode data=green
```

버킷은 `max_per_subject=5`(history)인 스트림입니다. 키마다 6번째 값을 쓰면 같은 키의 가장 오래된 값이 지워집니다. `discard=new`는 버킷 전체 용량 한도(`max_bytes`)에 닿았을 때 새 쓰기를 거부한다는 뜻입니다. revision 2는 스트림 순번 2와 같은 메시지입니다. revision은 **키마다가 아니라 버킷 전체에서** 증가합니다(app.limit이 3).

### LAB 7-2. CAS — 동시 수정 충돌 막기

두 작업자가 모두 revision 2(green)를 읽었다고 가정합니다.

<!-- lab: allow-fail -->
```bash
nt kv update config app.mode red --last 2
nt kv update config app.mode blue --last 2
nt kv create config app.mode yellow
nt kv create config lock.leader worker-a
nt kv create config lock.leader worker-b
```

예상 출력:

<!-- lab: expect -->
```text
app.mode = red (revision 4, 기대 revision 2 일치)
오류: revision 불일치 — wrong last sequence: 4
오류: revision 불일치 — wrong last sequence: 4
lock.leader = worker-a (revision 5, 새로 만듦)
오류: revision 불일치 — wrong last sequence: 5
```

먼저 쓴 A만 성공(revision 4)하고 B는 거부됐습니다. `create`는 키가 이미 있으면 거부되므로, `lock.leader`를 먼저 만든 worker-a만 리더가 됩니다. 리더가 죽으면 키가 남아 있게 되므로, 실제 잠금에는 TTL 버킷과 주기적 갱신을 함께 씁니다.

### LAB 7-3. watch·삭제·history·purge

```bash
bgrun w nt kv watch config 'app.*' --count 3
nt kv put config app.mode purple > /dev/null
nt kv del config app.mode
bgwait w
nt kv history config app.mode
nt kv get config app.mode
nt kv purge config app.mode
nt kv history config app.mode
nt kv keys config
```

예상 출력:

<!-- lab: expect -->
```text
삭제 표식: app.mode
watch: app.limit PUT 10 (revision 3)
watch: app.mode PUT red (revision 4)
watch: app.mode PUT purple (revision 6)
revision 1: PUT blue
revision 2: PUT green
revision 4: PUT red
revision 6: PUT purple
revision 7: DEL
오류: 키 없음 — app.mode
purge: app.mode의 이전 값 모두 제거
revision 8: PURGE
app.limit lock.leader
```

watch는 시작할 때 **현재 값**(app.limit=10, app.mode=red)을 먼저 주고 이후 변화를 줍니다. 이 LAB은 3건만 받고 끝나므로 마지막 삭제는 history로 확인합니다. 삭제 후에도 이전 값은 history에 남아 있고, `get`은 키가 없다고 답합니다. purge는 그 키의 이전 값을 모두 지우고 `PURGE` 표식 하나만 남깁니다. 개인 정보처럼 **값 자체를 지워야 할 때는 delete가 아니라 purge**입니다.

### LAB 7-4. TTL — 유통기한 있는 값

세션·잠금처럼 일정 시간이 지나면 사라져야 하는 값입니다.

<!-- lab: allow-fail -->
```bash
nt kv add sessions --ttl 1s
nt kv put sessions user-42 alive
nt kv get sessions user-42
sleep 1.5
nt kv get sessions user-42
```

예상 출력:

<!-- lab: expect -->
```text
bucket sessions: history=1 ttl=1s stream=KV_sessions
user-42 = alive (revision 1)
user-42 = alive (revision 1)
오류: 키 없음 — user-42
```

TTL은 버킷 스트림의 `max_age`입니다. **버킷 전체에 같은 TTL**이 적용되고, 값을 다시 쓰면 그 값의 시간이 새로 시작됩니다. 키마다 다른 TTL은 서버 2.11부터의 메시지별 TTL(`Nats-TTL` 헤더) 기능을 따로 켜야 합니다.

### LAB 7-5. Object Store — 큰 파일을 조각으로

348,894바이트짜리 파일을 올리고 내려받아 비교합니다. 메시지 한 건 한도(1MiB, 01강)보다 큰 파일도 이 방식으로 저장합니다.

```bash
seq 1 60000 > /tmp/report.csv
nt obj add files
nt obj put files /tmp/report.csv
nt stream info OBJ_files | sed -n 3p | sed 's/ consumers=[0-9]*//'
nt stream subjects OBJ_files | sed 's/C\.[A-Za-z0-9]*:/C.<조각 ID>:/'
nt obj get files report.csv /tmp/report-copy.csv
cmp /tmp/report.csv /tmp/report-copy.csv && echo "원본과 같음"
```

예상 출력:

<!-- lab: expect -->
```text
object store files: stream=OBJ_files
put report.csv: size=348894 chunks=3 digest=SHA-256=ZyNSgeu-UAxADLn9eUBxJdVHl1-f_-ZxkX4KgADffdM=
  state: messages=4 bytes=349446 first_seq=1 last_seq=4
$O.files.C.<조각 ID>: 3
$O.files.M.cmVwb3J0LmNzdg==: 1
get report.csv: 348894 bytes → report-copy.csv SHA-256=ZyNSgeu-UAxADLn9eUBxJdVHl1-f_-ZxkX4KgADffdM=
원본과 같음
```

128KiB 조각 3개 + 메타데이터 메시지 1개 = 스트림 메시지 4건입니다. 메타 서브젝트 끝의 `cmVwb3J0LmNzdg==`는 파일 이름 `report.csv`의 base64입니다. 받을 때 라이브러리가 조각을 순서대로 이어 붙이고 다이제스트를 다시 계산해 비교합니다.

### LAB 7-6. 소스에서 기본값 찾기

강의에 나온 숫자들이 서버 소스 어디에 정의돼 있는지 확인합니다. 2.15.0 태그만 얕게 받습니다(약 10MB).

```bash
SRC=lab-workspaces/nats-server-src
[ -d "$SRC/.git" ] || git clone -q --depth 1 --branch v2.15.0 https://github.com/nats-io/nats-server "$SRC" 2> /dev/null
cd "$SRC"
git describe --tags
grep -n "DEFAULT_PORT = \|DEFAULT_HTTP_PORT = \|MAX_PAYLOAD_SIZE = \|MAX_PENDING_SIZE = \|DEFAULT_FLUSH_DEADLINE = \|DEFAULT_ROUTE_POOL_SIZE = " server/const.go
grep -n "JsAckWaitDefault *= \|JsDefaultMaxAckPending *= " server/consumer.go
grep -n "defaultSyncInterval *= " server/filestore.go
grep -n "^func (s \*Sublist) Match\|^func (c \*client) parse\|^func (o \*consumer) processAck\|^func (n \*raft) runAsLeader" server/sublist.go server/parser.go server/consumer.go server/raft.go
cd - > /dev/null
```

예상 출력:

<!-- lab: expect -->
```text
v2.15.0
78:	DEFAULT_PORT = 4222
94:	MAX_PAYLOAD_SIZE = (1024 * 1024)
102:	MAX_PENDING_SIZE = (64 * 1024 * 1024)
132:	DEFAULT_FLUSH_DEADLINE = 10 * time.Second
135:	DEFAULT_HTTP_PORT = 8222
159:	DEFAULT_ROUTE_POOL_SIZE = 3
597:	JsAckWaitDefault = 30 * time.Second
604:	JsDefaultMaxAckPending = 1000
339:	defaultSyncInterval = 2 * time.Minute
server/sublist.go:532:func (s *Sublist) Match(subject string) *SublistResult {
server/sublist.go:538:func (s *Sublist) MatchBytes(subject []byte) *SublistResult {
server/parser.go:137:func (c *client) parse(buf []byte) error {
server/consumer.go:2838:func (o *consumer) processAck(subject, reply string, hdr int, rmsg []byte) {
server/consumer.go:3728:func (o *consumer) processAckMsg(sseq, dseq, dc uint64, reply string, doSample bool) bool {
server/consumer.go:3732:func (o *consumer) processAckMsgLocked(sseq, dseq, dc uint64, reply string, doSample bool, needLock bool) bool {
server/raft.go:3458:func (n *raft) runAsLeader() {
```

| 소스 위치 | 강의 |
| --- | --- |
| `const.go` 포트·`MAX_PAYLOAD_SIZE`·`MAX_PENDING_SIZE`·`DEFAULT_FLUSH_DEADLINE` | 00·01·02강 (4222·8222·1MiB·64MiB·10초) |
| `const.go` `DEFAULT_ROUTE_POOL_SIZE` | 05강 라우트 8개 |
| `consumer.go` `JsAckWaitDefault`·`JsDefaultMaxAckPending` | 04강 (30초·1,000) |
| `filestore.go` `defaultSyncInterval` | 03강 (2분 fsync) |
| `Sublist.Match` · `client.parse` · `consumer.processAck` · `raft.runAsLeader` | 01·04·05강의 동작 흐름을 코드로 따라가는 출발점 |

더 깊이 읽을 파일 목록과 순서는 [소스 지도](../source-reading.md)에 있습니다. 가설을 세우고 반증하는 연구형 과제는 [심화 과제](../advanced/README.md)로 이어집니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 키 여러 개를 한 번에 바꾸는 트랜잭션 없음 | 키 하나 = 서브젝트 하나의 CAS | 함께 바뀌어야 하는 값은 한 키의 JSON으로 묶거나 DB 사용 |
| history 최대 64 | 클라이언트 제한(`KeyHistoryTooLargeError`) | 긴 이력은 일반 스트림으로 |
| 삭제는 값이 남음 | 삭제도 메시지 | 값을 지워야 하면 purge |
| TTL은 버킷 단위 | 스트림 `max_age` | 키별 만료는 메시지별 TTL(`allow_msg_ttl`, 2.11+) |
| watch 시작 시 현재 값 전부 전달 | 초기 상태를 맞추기 위해 | 키가 많은 버킷은 키 패턴을 좁히거나 `include_history`를 신중히 |
| 키 이름 규칙 | 서브젝트 토큰 규칙을 따름 | 공백·와일드카드 금지. 점으로 계층화 |
| Object Store는 부분 수정 없음 | 조각 메시지 묶음 | 파일 전체를 다시 올림 |
| Object Store 큰 파일은 스트림 용량을 씀 | 조각도 스트림 메시지 | 계정 `max_file`·스트림 `max_bytes` 확인(06강) |
| 소스 줄 번호는 버전마다 바뀜 | 코드가 계속 변경 | 항상 태그를 고정해 읽음 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `wrong last sequence` | CAS 기대값이 오래됨(다른 작업자가 먼저 씀) | `nt kv get 버킷 키`로 현재 revision 확인 후 재시도 |
| `키 없음`인데 history에는 값이 있음 | 삭제 표식 또는 TTL 만료 | `nt kv history 버킷 키` |
| 값을 지웠는데 디스크가 안 줄어듦 | delete는 표식을 추가할 뿐 | `nt kv purge`, 버킷 스트림 `nt stream info KV_버킷` |
| 버킷 생성 실패 `history` | 64 초과 | 버킷 설정 |
| Object Store 받기에서 다이제스트 불일치 | 조각 누락(한도·삭제) | `nt stream info OBJ_버킷`, `nt obj info` |
| `nats-server-src` 클론 실패 | 네트워크 차단 | GitHub 웹에서 같은 태그의 파일을 열어 같은 이름을 검색 |

## 확인 문제

1. LAB 7-1에서 `app.limit`의 revision이 1이 아니라 3인 이유는?
2. 재고 수량을 여러 작업자가 동시에 줄일 때 `put` 대신 무엇을 써야 하나요?
3. 고객이 개인 정보 삭제를 요청했습니다. KV에서 `delete`만 하면 충분한가요?
4. Object Store에 300KB 파일을 올리면 스트림 메시지는 몇 건 생기나요(조각 128KiB)?
5. AckWait 기본 30초는 서버 소스의 어느 상수인가요?

<details>
<summary>답 보기</summary>

1. revision은 버킷 스트림의 순번이라 버킷 전체에서 증가합니다. app.mode가 1·2를 썼으므로 app.limit은 3입니다.
2. `update(key, value, last=revision)`으로 읽은 revision을 기대값으로 걸어야 합니다. 거부되면 다시 읽고 계산해 재시도합니다.
3. 아닙니다. delete는 삭제 표식을 추가할 뿐 이전 값이 history에 남습니다. `purge`로 그 키의 이전 값을 모두 지워야 합니다.
4. 300KB ÷ 128KiB(131,072바이트) → 조각 3개 + 메타데이터 1개 = 4건입니다.
5. `server/consumer.go`의 `JsAckWaitDefault = 30 * time.Second`입니다.

</details>
