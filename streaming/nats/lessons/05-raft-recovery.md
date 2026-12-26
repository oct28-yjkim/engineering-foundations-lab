# 05. 클러스터·Raft·복구 딥다이브 — 서버 셋 중 몇 대가 살아야 쓸 수 있나

[← 04 소비자·ACK](04-consumers-ack.md) · [학습 순서](../learning-path.md) · [다음: 06 보안·운영 →](06-security-operations.md)

[용어 사전](../glossary.md) · [공식 문서: JetStream Clustering](https://docs.nats.io/running-a-nats-service/configuration/clustering/jetstream_clustering) · [Clustering & Replication](https://docs.nats.io/learn/clustering/) · [Backup & Recovery](https://docs.nats.io/learn/backup-recovery/)

복제본 세 개를 둔 스트림은 두 서버가 서로 통신할 수 있어야 새 기록을 확정할 수 있습니다. 서버 장애에는 복제가 도움이 되지만 실수로 지운 데이터까지 복구하려면 별도 백업이 필요합니다.

이 강의를 마치면:

- 3노드 클러스터를 내 컴퓨터에 띄우고 라우트 연결과 메타 그룹 리더를 확인합니다.
- R3 스트림의 리더·팔로워와, 각 노드 디스크에 생긴 Raft 그룹 디렉터리를 봅니다.
- 리더를 내리면 새 리더가 뽑히고 쓰기가 계속되는 것, 두 대를 내리면 쓰기가 멈추는 것을 실측합니다.
- 클라이언트가 다른 노드로 자동 재연결하는 것을 봅니다.
- 스트림을 백업(스냅샷)하고, 지운 뒤 소비자 상태까지 복원합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 클러스터(cluster) | 같은 지역 우체국 연합 | 메시지를 주고받기 위해 서로 연결한 서버들의 모임. 같은 `cluster.name`을 사용합니다. |
| 라우트(route) | 우체국 사이 직통 전화선 | 클러스터 안에서 서버끼리 메시지를 주고받는 TCP 연결. 기본 포트는 6222입니다. |
| Raft | 다수결로 장부 맞추기 | 서버들이 기록 순서에 합의하는 방식. 리더가 제안한 기록을 과반의 서버에 복제해 확정합니다. |
| 메타 그룹(meta group) | 연합 본부 | 클러스터 전체의 스트림·소비자 목록과 배치를 정하는 Raft 그룹. 모든 JetStream 서버가 참여 |
| 스트림 그룹 · 소비자 그룹(consumer group) | 지점별 장부 | 스트림·소비자마다 따로 있는 Raft 그룹. 복제본 수만큼의 서버가 참여 |
| 복제본 수(replicas, R) | 사본 개수 | R1·R3·R5. 홀수로 둠 |
| 쿼럼(quorum) | 의결 정족수 | 과반. R3이면 2, R5이면 3 |
| 리더 · 팔로워 | 기록 담당 · 받아 적는 사람 | 리더가 쓰기를 받고 팔로워에게 복제. 리더가 사라지면 남은 과반이 새 리더를 뽑음 |
| stepdown | 자리 넘기기 | 리더가 스스로 물러나 다른 복제본이 리더가 되게 하는 운영 명령 |
| 스냅샷(snapshot) · 백업 | 장부 사진 | 스트림 메시지와 소비자 상태를 한 파일로 떠 둔 것. 다른 곳에 복원 가능 |
| `$SYS` 계정 | 본부 전용 회선 | 서버끼리 내부 메시지·Raft 통신에 쓰는 시스템 계정 |

## 2. 구조

**그림 5-1. 물리 구조: 한 컴퓨터 안의 3노드 클러스터**

```mermaid
flowchart TB
    subgraph HOST["내 컴퓨터 127.0.0.1 (운영에서는 서버 3대·가용 영역 3개)"]
        subgraph N1["n1 프로세스"]
            N1P["클라이언트 :4222<br/>모니터링 :8222<br/>라우트 :6222"]
            N1D[("n1/jetstream")]
        end
        subgraph N2["n2 프로세스"]
            N2P["클라이언트 :4223<br/>모니터링 :8223<br/>라우트 :6223"]
            N2D[("n2/jetstream")]
        end
        subgraph N3["n3 프로세스"]
            N3P["클라이언트 :4224<br/>모니터링 :8224<br/>라우트 :6224"]
            N3D[("n3/jetstream")]
        end
        CLI["클라이언트<br/>NATS_URL=4222,4223,4224"]
    end
    CLI -->|"하나에 접속"| N1P
    N1P -.->|"라우트 pool 3 + $SYS 1"| N2P
    N2P -.->|"라우트"| N3P
    N1P -.->|"라우트"| N3P
    N1P -->|"쓰기"| N1D
    N2P -->|"쓰기"| N2D
    N3P -->|"쓰기"| N3D
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class N1P,N2P,N3P proc
    class N1D,N2D,N3D store
    class CLI ext
```

| 구성 요소 | 하는 일 | 이 LAB |
| --- | --- | --- |
| 라우트 | 서버끼리 구독 관심(interest)과 메시지를 전달. 어느 서버에 붙어도 전체 구독자에게 배달됨 | 설정 `cluster.routes`에 세 주소를 모두 적음 |
| 서버별 저장 디렉터리 | 그 서버가 맡은 복제본의 메시지와 Raft 로그 | `lab-workspaces/nats-run/n1`~`n3` |
| `$SYS/_js_/_meta_` | 메타 그룹 Raft 로그 | 모든 노드 |
| `$SYS/_js_/S-R3F-…` · `C-R3F-…` | 스트림 그룹·소비자 그룹 Raft 로그(R3, File) | 복제본을 가진 노드 |

**그림 5-2. 논리 구조: 합의 그룹은 서버 수가 아니라 객체 수만큼**

```mermaid
flowchart LR
    META["메타 그룹<br/>n1·n2·n3 (리더 1)"] -->|"배치 결정"| SG["스트림 그룹 PAY<br/>R3: 리더 + 팔로워 2"]
    META -->|"배치 결정"| CG["소비자 그룹 PAY/settle<br/>R3"]
    META -->|"배치 결정"| SG1["스트림 그룹 LOGS<br/>R1: 서버 하나"]
    SG -->|"쓰기 확정 = 2/3 저장"| Q["쿼럼 2"]
    CG -.->|"ACK 상태 복제"| Q
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class META ctrl
    class SG,CG,SG1 store
```

**핵심 규칙:** "서버 3대 중 2대가 살아 있다"는 말로는 부족합니다. **어느 그룹의 복제본 중 과반이 살아 있나**를 그룹마다 따져야 합니다. R1 스트림은 그 서버 하나만 죽어도 멈추고, 메타 그룹이 과반을 잃으면 기존 스트림 쓰기는 되더라도 새 스트림 생성 같은 관리 작업이 멈춥니다.

## 3. 동작 흐름

**그림 5-3. 동작 흐름: R3 스트림 쓰기와 리더 장애**

```mermaid
sequenceDiagram
    autonumber
    participant P as 발행자
    participant L as n1 (PAY 리더)
    participant F2 as n2 (팔로워)
    participant F3 as n3 (팔로워)
    P->>L: PUB pay.card (JetStream)
    L->>F2: Raft 추가 요청
    L->>F3: Raft 추가 요청
    F2-->>L: 저장함
    Note over L: 자신 + n2 = 2/3 과반 → 확정
    L-->>P: PubAck seq=5
    Note over L: n1 종료
    F2->>F3: 투표 요청 (임기 +1)
    F3-->>F2: 찬성
    Note over F2: n2가 새 리더 (2/3)
    P->>F2: PUB pay.card
    F2-->>P: PubAck seq=6
```

1. 쓰기는 항상 그 스트림 그룹의 리더가 받습니다. 리더가 그 스트림의 서브젝트를 구독(interest)해 두기 때문입니다. 클라이언트가 다른 서버에 붙어 있어도 라우트로 리더에게 전달됩니다.
2. 리더는 Raft 로그에 추가하고 팔로워에게 복제합니다. **자신을 포함한 과반이 저장하면** 확정하고 PubAck를 돌려줍니다.
3. 리더가 응답하지 않으면 팔로워가 선거를 시작합니다. 과반의 표를 얻은 쪽이 새 리더가 되고, 확정된 기록은 새 리더도 갖고 있으므로 PubAck를 받은 메시지는 잃지 않습니다.
4. 과반이 없으면 리더를 뽑을 수 없습니다. 서브젝트를 받아 줄 리더가 없으므로 쓰기는 no responders로 바로 실패하고(LAB 5-5), 다시 과반이 모이면 뒤처진 노드가 리더에게서 따라잡습니다.

**그림 5-4. 상태 변화: Raft 그룹 구성원의 역할**

```mermaid
stateDiagram-v2
    state "팔로워" as FOLLOWER
    state "후보" as CANDIDATE
    state "리더" as LEADER
    state "중지" as OFFLINE
    [*] --> FOLLOWER: 시작
    FOLLOWER --> CANDIDATE: 리더 신호 끊김(선거 시간 초과)
    CANDIDATE --> LEADER: 과반 득표
    CANDIDATE --> FOLLOWER: 다른 리더 발견
    LEADER --> FOLLOWER: stepdown 또는 더 높은 임기 발견
    FOLLOWER --> OFFLINE: 프로세스 종료
    LEADER --> OFFLINE: 프로세스 종료
    OFFLINE --> FOLLOWER: 재시작 후 리더에게서 따라잡기
```

## 4. 기능 한눈에

| 기능 | 무엇을 하나 | 이 코스 명령 · 설정 | 공식 `nats` CLI |
| --- | --- | --- | --- |
| 클러스터 구성 | 라우트로 서버 연결 | 설정 `cluster { name, listen, routes }` | — |
| 복제본 수 | 스트림 사본 개수 | `nt stream add --replicas 3` | `nats stream add --replicas 3` |
| 리더·팔로워 보기 | 그룹 상태 | `nt stream info 이름`의 `cluster:` 줄 | `nats stream info` |
| 메타 그룹 보기 | 클러스터 크기·리더 | `mon /jsz '.meta_cluster'` | `nats server report jetstream` |
| 리더 넘기기 | 계획된 점검 전 | `nt stream stepdown 이름` | `nats stream cluster step-down` |
| 클라이언트 장애 조치 | 서버 목록을 돌며 재연결 | `NATS_URL`에 여러 주소, `nt sub --reconnect` | `--server a,b,c` |
| 헬스 체크 | JetStream 준비 여부 | `mon /healthz` (503이면 아님) | — |
| 백업·복원 | 메시지 + 소비자 상태 파일로 | `nt stream backup 이름 파일`, `nt stream restore 파일` | `nats stream backup/restore` |
| 배치 지정 | 특정 태그 서버에만 복제본 | 서버 `server_tags`, 스트림 `placement` | `--tag` |
| 다른 클러스터 연결 | 지역 간 연결 | gateway(7222), leaf node(7422) | — |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　복제본 수와 리더 상태 → 장애 전후 확정된 메시지와 서비스 회복

1. **Skydive에 요청** “이 실습에서 ‘복제본 수와 리더 상태’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 본문에서 지정한 작업 폴더와 입력을 확인하세요. 첫 예제를 실행하고 다음 사례에서 달라진 입력만 표시하세요. 첫 실습은 ‘LAB 5-1. 클러스터 띄우고 연결 보기’입니다.
3. **결과 확인** **장애 전후 확정된 메시지와 서비스 회복**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 의도한 실패는 오류 이유까지 일치하는지 확인하세요.

**마무리 질문** LAB 5-2에서 서버는 3대인데 Raft 그룹이 3개였습니다. 각각 무엇이고, 소비자를 하나 더 만들면 몇 개가 되나요?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

이 강의는 단일 서버 대신 3노드 클러스터를 씁니다. `cluster_up`은 단일 서버를 멈추고 n1~n3을 띄웁니다. 각 노드는 메모리 약 20~40MB를 씁니다.

### LAB 5-1. 클러스터 띄우고 연결 보기

```bash
source streaming/nats/labs/env.sh
lab_up > /dev/null
cluster_down; nats_down
cluster_up
export NATS_URL=nats://127.0.0.1:4222,nats://127.0.0.1:4223,nats://127.0.0.1:4224
for p in 8222 8223 8224; do MON_PORT=$p mon /varz '"\(.server_name): routes=\(.routes)"'; done
mon /routez '[.routes[] | {to: .remote_name, account: (.account // "pool")}] | group_by(.to)[] | "\(.[0].to): \(map(.account) | join(","))"'
mon /jsz '"메타 그룹: 크기=\(.meta_cluster.cluster_size) 리더=\(.meta_cluster.leader)"'
```

예상 출력:

<!-- lab: expect -->
```text
클러스터 lab: n1 n2 n3 준비
n1: routes=8
n2: routes=8
n3: routes=8
n2: pool,pool,pool,$SYS
n3: pool,pool,pool,$SYS
메타 그룹: 크기=3 리더=n1
```

노드마다 라우트가 8개입니다. 피어 2대 × (일반 메시지용 pool 3개 + `$SYS` 계정 전용 1개)입니다. 한 연결이 막혀도 다른 메시지가 함께 막히지 않도록 2.10부터 라우트를 여러 개 씁니다(소스 `DEFAULT_ROUTE_POOL_SIZE = 3`). 메타 그룹 리더는 실행마다 다를 수 있습니다.

### LAB 5-2. R3 스트림과 디스크의 Raft 그룹

```bash
nt stream add PAY --subjects 'pay.>' --replicas 3 | tail -1
nt consumer add PAY settle | head -1
nt js pub pay.card 'p-{i}' --count 3 --quiet
sleep 1; nt stream info PAY | tail -2
for n in 1 2 3; do echo "n$n: $(ls "lab-workspaces/nats-run/n$n/jetstream/\$G/streams/PAY/msgs") / $(ls "lab-workspaces/nats-run/n$n/jetstream/\$SYS/_js_" | sort | paste -sd' ')"; done
```

예상 출력:

<!-- lab: expect -->
```text
  cluster: leader=n1 followers=n2(current) n3(current)
consumer settle: ack=explicit ack_wait=30s max_deliver=-1 filter=- deliver=all
저장 요청 3건 완료 → pay.card
  state: messages=3 bytes=123 first_seq=1 last_seq=3 consumers=1
  cluster: leader=n1 followers=n2(current) n3(current)
n1: 1.blk / C-R3F-AHd8oCw9 S-R3F-V6O4bn5u _meta_
n2: 1.blk / C-R3F-AHd8oCw9 S-R3F-V6O4bn5u _meta_
n3: 1.blk / C-R3F-AHd8oCw9 S-R3F-V6O4bn5u _meta_
```

세 노드 모두 PAY의 블록 파일을 갖고 있습니다(복제본 3개). `$SYS/_js_` 아래 `_meta_`는 메타 그룹, `S-R3F-…`는 스트림 PAY 그룹, `C-R3F-…`는 소비자 settle 그룹의 Raft 로그입니다(R3F = 복제본 3, File 저장). **스트림 하나와 소비자 하나를 만들었더니 합의 그룹이 3개**가 된 것입니다.

### LAB 5-3. 리더 넘기기(stepdown)

점검 전에 리더를 다른 노드로 옮기는 운영 명령입니다.

```bash
nt stream stepdown PAY
nt js pub pay.card 'after-stepdown'
```

예상 출력:

<!-- lab: expect -->
```text
리더 변경: n1 → n3
PubAck stream=PAY seq=4
```

### LAB 5-4. 리더 노드 장애 — 새 리더와 클라이언트 재연결

먼저 n1에만 붙은 재연결 구독자를 띄웁니다. 그다음 스트림 리더 노드를 멈춥니다.

```bash
bgrun rc nt --server nats://127.0.0.1:4222 sub 'pay.live' --reconnect --count 1 --timeout 15 --tag rc
LEADER=$(nt stream info PAY | sed -n 's/.*leader=n\([0-9]\).*/\1/p')
node_stop 1
[ "$LEADER" != 1 ] && node_stop "$LEADER"; [ "$LEADER" != 1 ] && node_start 1
wait_leader PAY
sleep 1
nt pub pay.live 'core-after-failover'
bgwait rc
nt js pub pay.card 'after-leader-down'
nt stream info PAY | tail -2
```

예상 출력:

<!-- lab: expect -->
```text
보냄 1건 → pay.live
연결 끊김
다시 연결: 127.0.0.1:4223
[rc] pay.live: core-after-failover
[rc] 받음 1건
PubAck stream=PAY seq=6
  state: messages=6 bytes=287 first_seq=1 last_seq=6 consumers=1
  cluster: leader=n2
```

| 확인할 점 | 뜻 |
| --- | --- |
| `연결 끊김` → `다시 연결: 127.0.0.1:422x` | 클라이언트는 접속할 때 받은 `INFO`의 다른 서버 주소로 자동 재연결하고 구독을 다시 등록함 |
| 재연결 뒤 Core 메시지 수신 | 재연결 **뒤에** 보낸 것만 받음. 끊긴 동안 보낸 Core 메시지는 복구되지 않음 |
| `PubAck seq=6` | 리더 노드가 없어도 남은 2/3이 새 리더를 뽑아 쓰기가 계속됨. 순번 5는 앞의 Core 메시지 `pay.live`(스트림 서브젝트 `pay.>`에 맞아 저장됨) |
| `(offline)` 팔로워 | 멈춘 노드는 복제본 목록에 남아 있고 돌아오면 따라잡음 |

(1번 노드가 리더가 아니었으면 1번은 재연결 구독자를 끊기 위해 내렸다가 바로 다시 켜고, 실제 리더를 멈춥니다.)

### LAB 5-5. 과반을 잃으면 — 쓰기 정지와 복구

남은 두 노드 중 하나를 더 멈춰 1/3만 남깁니다.

<!-- lab: expect-fail -->
```bash
DOWN=$(nt stream info PAY | sed -n 's/.*leader=n\([0-9]\).*/\1/p')
node_stop "$DOWN"
LAST=$(for n in 1 2 3; do [ -f "$NATS_RUN/n$n.pid" ] && echo $n; done)
wait_health "$LAST" unavailable
nt js pub pay.card 'no-quorum' --timeout 2
```

예상 출력(마지막 명령이 실패하므로 종료 코드는 1):

<!-- lab: expect -->
```text
{"status":"unavailable","error":"JetStream has not established contact with a meta leader"}
오류: no responders — pay.card를 받아 줄 스트림(리더)이 없음(서버가 즉시 503으로 알림)
```

리더를 뽑을 수 없으니 이 스트림의 서브젝트를 받아 줄 곳이 없어, 서버가 즉시 no responders(503)를 돌려줬습니다. 이 경우는 확실히 저장되지 않은 것입니다. 반면 리더가 PubAck를 보내기 직전에 사라지면 **시간 초과**가 나고, 이때는 저장됐는지 알 수 없으므로 같은 메시지 ID로 재시도합니다(03강). 스트림 정보 조회는 남은 노드가 아는 마지막 상태로 응답하므로 `leader=없음`이 보입니다. 남은 노드의 `/healthz`도 메타 리더를 잃었다는 이유로 503(`unavailable`)을 돌려주므로 로드 밸런서·쿠버네티스 준비 상태 검사(readiness probe)에 쓰기 좋습니다. 이제 멈춘 노드를 모두 다시 켭니다.

```bash
for n in 1 2 3; do node_start $n > /dev/null; done
wait_leader PAY
nt stream info PAY | tail -2
nt js pub pay.card 'recovered'
cluster_msgs
```

예상 출력:

<!-- lab: expect -->
```text
  state: messages=6 bytes=287 first_seq=1 last_seq=6 consumers=1
  cluster: leader=n1 followers=n2(current) n3(current)
PubAck stream=PAY seq=7
n1: messages=7
n2: messages=7
n3: messages=7
```

과반이 돌아오자 새 리더가 뽑히고, 꺼져 있던 노드들도 리더에게서 빠진 기록을 받아 세 노드의 메시지 수가 같아졌습니다.

### LAB 5-6. 백업과 복원 — 실수로 지운 스트림 되살리기

복제는 삭제도 복제합니다. 스트림을 지우면 세 노드에서 모두 사라집니다. 지우기 전에 스냅샷을 떠 둡니다. 소비자 settle은 먼저 두 건을 처리해 둡니다.

```bash
nt consumer next PAY settle --count 2 > /dev/null
nt consumer info PAY settle | sed -n 3p
nt stream backup PAY lab-workspaces/nats-run/pay.snap
nt stream rm PAY
nt stream ls
nt stream restore lab-workspaces/nats-run/pay.snap
sleep 1
nt stream info PAY | sed -n 3p
nt consumer info PAY settle | sed -n 3p
```

예상 출력:

<!-- lab: expect -->
```text
  ack_floor: stream_seq=2 consumer_seq=2
백업: stream PAY → pay.snap (조각 1개, 메시지 7건)
삭제: stream PAY
stream 0개
복원: stream PAY 메시지 7건 last_seq=7
  state: messages=7 bytes=334 first_seq=1 last_seq=7 consumers=1
  ack_floor: stream_seq=2 consumer_seq=2
```

백업은 `$JS.API.STREAM.SNAPSHOT`으로 서버가 보내는 조각을 받아 파일에 쓰고, 복원은 `$JS.API.STREAM.RESTORE`로 조각을 돌려보냅니다. 메시지뿐 아니라 **소비자 settle의 처리 위치까지** 돌아왔습니다. 복원한 시점 이후 원래 스트림에 들어왔던 메시지는 백업에 없으므로, 복구 목표 시점(RPO)은 백업 주기로 정해집니다.

정리합니다. 다음 강의는 다시 단일 서버를 씁니다.

```bash
cluster_down
unset NATS_URL; export NATS_URL=nats://127.0.0.1:4222
```

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| R3 쓰기는 2대 이상 필요 | Raft 과반 | 서버를 가용 영역 3곳에 하나씩. 점검은 한 번에 한 대 |
| 복제본 수는 클러스터 서버 수 이하, 최대 5 | 같은 서버에 사본 둘을 두지 않음 | 3대면 R3까지. R5는 5대 이상 |
| R1 스트림은 그 서버가 죽으면 멈춤 | 사본이 없음 | 중요한 스트림은 R3 |
| 메타 그룹 과반 상실 시 관리 작업 정지 | 배치 결정 불가 | JetStream 서버를 홀수(3·5)로 |
| 복제는 삭제·잘못된 쓰기도 복제 | 같은 기록을 맞추는 것이 목적 | 정기 백업(스냅샷)을 다른 저장소에 |
| 짝수 클러스터(2·4대)는 이득이 적음 | 4대 과반은 3대 | 홀수로 |
| 스트림·소비자마다 Raft 그룹 | 그룹 수만큼 타이머·통신 | 수만 개의 R3 소비자는 부담. 일회성 읽기는 ephemeral·R1 소비자 |
| 한 컴퓨터 3노드는 장애 연습용 | 디스크·전원이 하나 | 운영은 서버 3대, 가능하면 가용 영역 3곳 |
| PubAck 시간 초과 = 저장 여부 모름 | 응답이 오기 전에 리더를 잃었을 수 있음 | 메시지 ID로 재시도 |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| `JetStream system temporarily unavailable` | 메타 그룹 리더가 아직 없음(기동 직후·과반 상실) | `mon /jsz '.meta_cluster'` |
| 스트림 정보에 `leader=없음` | 그 스트림 그룹 과반 상실 | `nt stream info 이름`의 팔로워 `offline` 개수 |
| 쓰기는 되는데 특정 노드에서 읽으면 옛 값 | 그 노드가 뒤처짐(`behind`) | `nt stream info`, 노드별 `mon /jsz '.messages'` |
| 라우트 수가 기대보다 적음 | 설정 `routes` 오타·방화벽 6222 | `mon /routez`, 서버 로그 `lab-workspaces/nats-run/n1.log` |
| `/healthz` 503 | JetStream이 준비되지 않음 | `mon /healthz`의 `error` |
| 복원 실패 `subjects overlap` | 같은 서브젝트의 스트림이 이미 있음 | `nt stream ls`. 다른 이름으로 복원하려면 서브젝트도 바꿔야 함 |

## 확인 문제

1. LAB 5-2에서 서버는 3대인데 Raft 그룹이 3개였습니다. 각각 무엇이고, 소비자를 하나 더 만들면 몇 개가 되나요?
2. R3 스트림 리더가 PubAck를 보내기 직전에 죽었습니다. 발행자는 무엇을 해야 하나요?
3. 서버 5대 클러스터에 R3 스트림이 있습니다. 서버 2대가 죽으면 그 스트림은 항상 쓸 수 있나요?
4. 복제본이 3개인데 왜 백업이 따로 필요한가요?

<details>
<summary>답 보기</summary>

1. 메타 그룹(`_meta_`), 스트림 PAY 그룹(`S-R3F-…`), 소비자 settle 그룹(`C-R3F-…`)입니다. R3 소비자를 하나 더 만들면 그룹이 하나 늘어 4개입니다.
2. 저장 여부를 모르므로 같은 `Nats-Msg-Id`로 재시도합니다. 이미 확정됐다면 중복 제거로 같은 순번과 `duplicate`를 받고, 아니면 새로 저장됩니다.
3. 아닙니다. 죽은 2대가 마침 그 스트림의 복제본 3개 중 2개라면 과반을 잃어 멈춥니다. 복제본이 없는 서버 2대가 죽었다면 계속 씁니다.
4. 복제는 모든 변경(삭제·잘못된 쓰기 포함)을 그대로 따라 하기 때문입니다. 사람의 실수나 애플리케이션 버그에서 되돌릴 지점은 백업에만 있습니다.

</details>
