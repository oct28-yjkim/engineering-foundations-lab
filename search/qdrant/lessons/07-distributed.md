# 07. 분산 딥다이브 — 피어·샤드·복제본·일관성, 노드 하나가 꺼지면

[← 06 운영 기능](06-operations-features.md) · [학습 순서](../learning-path.md) · [코스 첫 페이지 →](../README.md)

[용어 사전](../glossary.md) · [공식 문서: Distributed deployment](https://qdrant.tech/documentation/scaling/distributed_deployment/) · [Consistency guarantees](https://qdrant.tech/documentation/scaling/consistency-guarantees/)

Qdrant 서버가 여러 대라면 어느 서버가 데이터를 갖고 있는지부터 알아야 합니다. 서버들은 **Raft**로 샤드의 배치 정보를 맞추고, 실제 데이터는 복제본끼리 주고받습니다. 몇 개의 복제본이 응답해야 읽기와 쓰기가 성공하는지 각각 확인합니다.

이 강의를 마치면:

- 3노드의 `/cluster`에서 피어 수·Raft 리더를 읽고, 컬렉션의 샤드 9개 복제본 배치를 셉니다.
- 노드 하나를 끈 상태에서 `write_consistency_factor` 3과 2의 쓰기 결과를 비교합니다.
- 읽기 `consistency` `all`·`majority`·`quorum`의 성공·실패를 재현하고 소스 코드로 이유를 확인합니다.
- 노드가 돌아온 뒤 Dead 복제본이 Active로 복구되는 것을 기다려 검산합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| 피어(peer) | 회의 참석자 | 분산 모드의 Qdrant 노드 하나. uint64 피어 ID를 가짐 |
| Raft 합의 | 회의록 다수결 | 컬렉션 생성·설정·샤드 배치 같은 **메타데이터**를 과반 피어가 승인해야 확정. 포인트 데이터는 여기 안 거침 |
| 리더(leader) | 회의 진행자 | Raft에서 메타데이터 변경을 받아 퍼뜨리는 피어. term이 바뀌면 다시 뽑음 |
| 샤드(shard) | 상자를 나눈 칸 | 컬렉션을 `shard_number`개로 나눔. 포인트 ID 해시로 칸이 정해짐 |
| 복제본(replica) | 칸의 사본 | 하나의 샤드를 다른 서버에도 보관한 사본. `replication_factor`로 샤드마다 둘 사본 수를 정합니다. |
| `write_consistency_factor` | 몇 명이 받아 적어야 성공인가 | 쓰기가 성공으로 끝나려면 성공해야 하는 복제본 수 |
| 읽기 `consistency` | 몇 명에게 물어볼까 | 숫자(그 수만큼), `quorum`, `majority`, `all` |
| 복제본 상태 | 사본이 믿을 만한가 | `Active` 정상 · `Dead` 쓰기를 놓쳐 최신 아님 · `Partial` 복구 중 등 |
| 샤드 전송(shard transfer) | 사본 다시 베끼기 | Dead 복제본을 살아 있는 복제본에서 다시 채우는 작업 |
| `ordering` | 쓰기 줄 세우기 | `weak`(기본, 순서 바뀔 수 있음) · `medium` · `strong`(고정 리더 경유) |

## 2. 구조

### 2-1. 물리 구조

**그림 7-1. 물리 구조: 3노드 LAB 환경(compose.cluster.yaml)**

```mermaid
flowchart TB
    CLI["호스트 터미널"]
    subgraph HOST["호스트 (Docker, 프로젝트 engineering-foundations-qdrant-cluster-lab)"]
        subgraph N1["컨테이너 qdrant1 (1GiB · 1CPU)"]
            P1["qdrant<br/>REST :6333 · P2P :6335"]
            D1[("qdrant1-data")]
        end
        subgraph N2["컨테이너 qdrant2"]
            P2["qdrant<br/>REST :6333 · P2P :6335"]
            D2[("qdrant2-data")]
        end
        subgraph N3["컨테이너 qdrant3"]
            P3["qdrant<br/>REST :6333 · P2P :6335"]
            D3[("qdrant3-data")]
        end
    end
    CLI -->|"127.0.0.1:16343"| P1
    CLI -->|"127.0.0.1:16344"| P2
    CLI -->|"127.0.0.1:16345"| P3
    P2 -.->|"--bootstrap qdrant1:6335"| P1
    P3 -.->|"--bootstrap qdrant1:6335"| P1
    P1 -->|"저장"| D1
    P2 -->|"저장"| D2
    P3 -->|"저장"| D3
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class P1,P2,P3 proc
    class D1,D2,D3 store
    class CLI ext
```

| 구성 요소 | 하는 일 |
| --- | --- |
| `QDRANT__CLUSTER__ENABLED=true` | 분산 모드. 피어 통신 포트 6335(gRPC)를 엶 |
| `--uri http://qdrantN:6335` | 다른 피어가 나를 부를 주소 |
| `--bootstrap http://qdrant1:6335` | 처음 합류할 때 연락할 피어. 한 번 합류하면 Raft 상태(`raft_state.json`)로 기억 |
| 호스트 포트 16343~16345 | 관찰용 REST. 피어 포트 6335는 호스트에 공개하지 않음 |

같은 호스트의 컨테이너 3개라서 **프로세스 장애**만 흉내 냅니다. 가용 영역·디스크·네트워크 분단(partition) 장애는 이 LAB 밖입니다.

### 2-2. 논리 구조

**그림 7-2. 논리 구조: 메타데이터 합의와 데이터 복제의 분리**

```mermaid
flowchart LR
    subgraph META["메타데이터(Raft)"]
        RL["Raft 리더 피어"] -.->|"로그 복제"| RF["팔로워 피어 2개"]
        RL -->|"확정"| MD["컬렉션 설정 · 샤드 배치 · 복제본 상태"]
    end
    subgraph DATA["포인트 데이터(복제본 직접 전달)"]
        S0["샤드 0<br/>복제본 3개"]
        S1["샤드 1<br/>복제본 3개"]
        S2["샤드 2<br/>복제본 3개"]
    end
    MD -->|"어느 피어에 둘지"| S0
    MD -->|"배치"| S1
    MD -->|"배치"| S2
    W["쓰기 요청"] -->|"ID 해시로 샤드 선택"| S1
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class RL,RF,MD ctrl
```

- LAB 컬렉션은 `shard_number: 3`, `replication_factor: 3` → 복제본 9개. 피어 3개에 고르게 놓이면 피어마다 샤드 3개씩(각 샤드의 복제본 하나)을 가집니다.
- **메타데이터 변경**(설정 PATCH 등)은 Raft 과반(3개 중 2개)만 살아 있으면 됩니다. **포인트 쓰기**는 `write_consistency_factor`가 정합니다. 둘은 다른 질문입니다.

### 2-3. 읽기 consistency — 문서 설명과 실제 동작

| 값 | 실제로 묻는 복제본(1.19.1 소스) | 돌려주는 포인트 | 3개 중 1개가 꺼졌을 때(실측) |
| --- | --- | --- | --- |
| `1`(기본)·`2` | 그 수만큼 | 물은 복제본 모두에 있는 것 | 성공 |
| `quorum` | 과반(3개면 2개) | 물은 복제본 모두에 있는 것 | **성공** |
| `majority` | **전부** | 과반에 있는 것 | **실패** |
| `all` | 전부 | 전부에 있는 것 | 실패 |

[고정 소스 `execute_read_operation.rs` 89~95행](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/lib/collection/src/shards/replica_set/execute_read_operation.rs#L89-L95)에서 `Majority`는 필요한 응답 수를 `total_count`(전부)로, `Quorum`은 `total_count / 2 + 1`로 잡습니다. 그런데 같은 버전의 [`consistency_params.rs` 152~154행 주석](https://github.com/qdrant/qdrant/blob/6ab21cac18ebb6f4ae29102c7f8f5cc11affd5de/lib/collection/src/operations/consistency_params.rs#L152-L154)과 이것으로 만든 OpenAPI 설명은 반대로("majority = N/2+1개에 묻기, quorum = 전부에 묻기") 적혀 있습니다. LAB 7-3의 실측은 소스 코드 쪽과 같습니다. **이름이나 API 설명만 보고 고르지 말고 장애 상태에서 직접 확인합니다.**

## 3. 동작 흐름

### 3-1. 노드 하나가 꺼진 뒤의 쓰기

**그림 7-3. 동작 흐름: write_consistency_factor 3과 2**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant A as qdrant1 (요청 받은 피어)
    participant B as qdrant2
    participant X as qdrant3 (정지)
    Note over X: 프로세스 정지
    C->>A: upsert id=99 (wcf=3)
    A->>A: 로컬 복제본 적용
    A->>B: 복제본에 전달
    A-xX: 연결 실패
    A-->>C: 500 (성공 2 < 필요 3)
    Note over A,B: 이미 적용된 복제본은 되돌리지 않음 → id=99는 "알 수 없음"
    C->>A: PATCH write_consistency_factor=2 (Raft 2/3 승인)
    C->>A: upsert id=99 (wcf=2)
    A->>B: 전달
    A-->>C: completed (성공 2 ≥ 필요 2)
    A->>A: qdrant3의 복제본을 Dead로 표시(Raft)
```

1. 쓰기가 실패해도 **이미 성공한 복제본에 남을 수 있습니다**. 실패 응답 = 아무 데도 안 들어감이 아닙니다.
2. 조건을 낮춰 성공한 쓰기는 꺼진 피어의 복제본을 **Dead**로 만듭니다. 최신이 아니라는 표시입니다.

### 3-2. 복제본 상태 변화

**그림 7-4. 상태 변화: 샤드 복제본**

```mermaid
stateDiagram-v2
    state "Active: 정상, 읽기·쓰기" as ACTIVE
    state "Dead: 쓰기 놓침, 요청 안 받음" as DEAD
    state "Partial: 전송 받는 중" as PARTIAL
    [*] --> ACTIVE: 컬렉션 생성
    ACTIVE --> DEAD: 그 복제본 없이 쓰기가 확정됨
    DEAD --> PARTIAL: 피어 복귀 후 샤드 전송 시작
    PARTIAL --> ACTIVE: 전송 완료
    PARTIAL --> DEAD: 전송 실패
```

LAB 7-3처럼 쓰기가 아예 실패하면(조건 3을 못 채움) 확정된 쓰기가 없으므로 꺼진 피어의 복제본도 Dead가 되지 않고 Active로 보입니다. "피어가 꺼짐"과 "복제본이 Dead"는 다른 신호입니다.

## 4. 기능 한눈에

| 하고 싶은 것 | 요청 |
| --- | --- |
| 피어·Raft 상태 | `GET /cluster` (`peers`, `raft_info.leader`, `raft_info.term`) |
| 컬렉션의 샤드 배치·상태 | `GET /collections/C/cluster` (`local_shards`, `remote_shards`, `shard_transfers`) |
| 샤드·복제본 수 지정 | 생성 시 `"shard_number":3,"replication_factor":3,"write_consistency_factor":2` |
| 쓰기 조건 바꾸기 | `PATCH /collections/C` `{"params":{"write_consistency_factor":2}}` |
| 읽기 일관성 | 쿼리 URL에 `?consistency=quorum`(또는 `all`·`majority`·숫자) |
| 쓰기 순서 | 쓰기 URL에 `?ordering=strong` |
| 복제본 옮기기·추가·삭제 | `POST /collections/C/cluster` `{"move_shard":...}`·`{"replicate_shard":...}`·`{"drop_replica":...}` |
| 사용자 지정 샤드 키 | 생성 시 `"sharding_method":"custom"` + `PUT /collections/C/shards` |
| 피어 제거 | `DELETE /cluster/peer/{peer_id}` (샤드를 먼저 옮겨야 함) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　샤드와 복제본의 위치 → 노드별 접근 가능 여부

1. **Skydive에 요청** “이 실습에서 ‘샤드와 복제본의 위치’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. 3노드 띄우고 피어 확인’입니다.
3. **결과 확인** 쓰기 조건을 3에서 2로 바꿀 때 HTTP 응답과 ID 99의 값이 어떻게 달라지는지 비교하세요. Skydive에 “내 결과와 아래 재검증 기록을 비교하고, 차이가 있으면 처음 달라진 단계에서 멈춰 줘.”라고 요청하세요.

**마무리 질문** 3노드, replication&#95;factor: 3, write&#95;consistency&#95;factor: 2에서 노드 하나가 꺼졌습니다. 쓰기는 성공합니까? 꺼진 노드의 복제본은 어떻게 됩니까?

실행기 계획 · 출력 대조 7 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

3노드는 단일 노드와 **다른 Compose 프로젝트**(포트 16343~16345)입니다. 메모리 3GiB·CPU 3개가 컨테이너 한도이고, Docker·OS 여유가 더 필요합니다. 비용은 들지 않습니다. 단일 노드 서버는 켜 둔 채여도 됩니다.

### LAB 7-1. 3노드 띄우고 피어 확인

`cluster_up`은 qdrant1을 먼저 띄워 준비를 기다린 뒤 qdrant2·3을 붙이고, `/cluster`의 피어가 3개가 될 때까지 기다립니다. Compose의 `depends_on`은 시작 순서일 뿐 합류 완료를 기다려 주지 않기 때문입니다.

```bash
source search/qdrant/labs/env.sh
cluster_up > /dev/null 2>&1 && echo '3노드 준비'
for port in $QC_PORTS; do
  printf '%s readyz=%s ' "$port" "$(curl -sS --noproxy '*' -m 10 "http://127.0.0.1:$port/readyz")"
  qc GET /cluster '' "$port" | jq -c '.result | {peers: (.peers | length), has_leader: (.raft_info.leader != null), status}'
done
L1=$(qc GET /cluster '' 16343 | jq -r .result.raft_info.leader)
L3=$(qc GET /cluster '' 16345 | jq -r .result.raft_info.leader)
[ "$L1" = "$L3" ] && echo '세 피어가 같은 리더를 봄'
```

예상 출력:

<!-- lab: expect -->
```text
3노드 준비
16343 readyz=all shards are ready {"peers":3,"has_leader":true,"status":"enabled"}
16344 readyz=all shards are ready {"peers":3,"has_leader":true,"status":"enabled"}
16345 readyz=all shards are ready {"peers":3,"has_leader":true,"status":"enabled"}
세 피어가 같은 리더를 봄
```

피어 ID는 큰 정수(uint64)라 출력에서 뺐습니다. JavaScript의 `Number`로 바꾸면 끝자리가 틀어지니 문자열로 다룹니다.

### LAB 7-2. 샤드 3개 × 복제본 3개 컬렉션

```bash
QC=$(qd_new cluster)
qc PUT "/collections/$QC" '{"vectors":{"size":2,"distance":"Dot"},
  "shard_number":3,"replication_factor":3,"write_consistency_factor":3}' | jq -c .result
qc GET "/collections/$QC" | jq -c '.result.config.params | {shard_number, replication_factor, write_consistency_factor}'
qc_wait_active "$QC" 9 60
qc_states "$QC"
qc GET "/collections/$QC/cluster" | jq -c '{local: [.result.local_shards[].shard_id] | sort, remote: (.result.remote_shards | length)}'
```

예상 출력:

<!-- lab: expect -->
```text
true
{"shard_number":3,"replication_factor":3,"write_consistency_factor":3}
복제본 9개 모두 Active
16343 Active=9
16344 Active=9
16345 Active=9
{"local":[0,1,2],"remote":6}
```

- 피어마다 복제본 9개(자기 것 3 + 다른 피어 것 6)가 모두 `Active`로 보입니다.
- qdrant1은 샤드 0·1·2를 하나씩 직접(local) 가지고, 나머지 6개는 원격(remote)입니다. 노드 3개 × 복제본 3이라 모든 피어가 모든 샤드를 가집니다.

포인트 6개를 넣고 모든 복제본에 묻는 `consistency=all`로 읽습니다.

```bash
QC_POINTS=$(jq -nc '{points: [range(1; 7) | {id: ., vector: [., 1], payload: {seq: .}}]}')
qc PUT "/collections/$QC/points?wait=true" "$QC_POINTS" | jq -r .result.status
qc POST "/collections/$QC/points/count" '{"exact":true}' | jq -c .result
qc POST "/collections/$QC/points/query?consistency=all" '{"query":[1,0],"limit":6}' | jq -c '[.result.points[] | {id, score}]'
echo "16345에서: $(qc POST "/collections/$QC/points/query?consistency=all" '{"query":[1,0],"limit":6}' '' 16345 | jq -c '[.result.points[].id]')"
```

예상 출력:

<!-- lab: expect -->
```text
completed
{"count":6}
[{"id":6,"score":6.0},{"id":5,"score":5.0},{"id":4,"score":4.0},{"id":3,"score":3.0},{"id":2,"score":2.0},{"id":1,"score":1.0}]
16345에서: [6,5,4,3,2,1]
```

벡터 `[n, 1]`과 쿼리 `[1, 0]`의 Dot은 n이므로 6,5,4,3,2,1 순서입니다. 어느 피어로 물어도 같습니다.

<a id="lab-recheck"></a>

### LAB 7-3. 노드 하나 정지 — 엄격한 쓰기와 세 가지 읽기

> **재검증 통과 · 2026-12-27**　qdrant3 정지 후 쓰기 조건 3에서 HTTP 500을 받았습니다. `all`·`majority`는 읽기 실패를 반환했고 `quorum`은 ID 1을 읽었습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639601)

qdrant3만 정지합니다. 볼륨과 컬렉션은 그대로 둡니다. 이 Compose 환경에서는 피어 이름을 Docker 내부에서만 조회합니다. 응답 코드 `000`이나 빈 출력은 복제본의 거부를 확인한 결과가 아닙니다. 그때는 노드를 복구하고 네트워크와 DNS부터 확인합니다.

```bash
$QDCC stop qdrant3 > /dev/null 2>&1 && echo 'qdrant3 정지'
QC_CANARY='{"points":[{"id":99,"vector":[9,1],"payload":{"seq":99,"purpose":"canary"}}]}'
code=$(curl -sS --noproxy '*' -m 15 -o /tmp/qc-canary.json -w '%{http_code}' -X PUT \
  "http://127.0.0.1:16343/collections/$QC/points?wait=true&timeout=3" \
  -H 'Content-Type: application/json' -d "$QC_CANARY")
echo "쓰기(wcf=3): HTTP $code"
[ "$code" = 500 ] && jq -r '.status.error' /tmp/qc-canary.json | grep -qiE 'unavailable|dns|connect|transport' && echo '  원인: qdrant3 연결 실패'
rd() {
  jq -er 'if .status == "ok" and [.result[].id] == [1] then "성공"
          elif (.status.error // "" | contains("1 of 3 read operations failed")) then "3개 중 1개 읽기 실패"
          else error("읽기 응답을 확인하세요") end'
}
echo "읽기 all     : $(qc POST "/collections/$QC/points?consistency=all" '{"ids":[1]}' | rd)"
echo "읽기 majority: $(qc POST "/collections/$QC/points?consistency=majority" '{"ids":[1]}' | rd)"
echo "읽기 quorum  : $(qc POST "/collections/$QC/points?consistency=quorum" '{"ids":[1]}' | rd)"
qc_states "$QC"
```

예상 출력:

<!-- lab: expect -->
```text
qdrant3 정지
쓰기(wcf=3): HTTP 500
  원인: qdrant3 연결 실패
읽기 all     : 3개 중 1개 읽기 실패
읽기 majority: 3개 중 1개 읽기 실패
읽기 quorum  : 성공
16343 Active=9
16344 Active=9
16345 응답 없음
```

읽는 법:

- 쓰기는 500으로 실패합니다. 복제본 3개 모두 성공해야 하는데 qdrant3에 연결하지 못했습니다. 오류 문구는 정지 직후엔 `dns error`, 조금 뒤엔 `transport error`나 `service is currently unavailable`로 달라질 수 있어 위 명령은 원인만 분류합니다.
- 실패했지만 qdrant1·qdrant2에는 이미 적용됐을 수 있습니다. 포인트 99는 "알 수 없음"으로 기록하고, 다시 보낼 때는 **같은 ID·같은 값**으로 보냅니다. 새 ID로 재시도하면 중복이 생깁니다.
- `all`과 `majority`는 모든 복제본에 묻기 때문에 `1 of 3 read operations failed`로 실패하고, `quorum`만 2개에 물어 성공합니다(2-3 표).
- 꺼진 qdrant3의 복제본이 여전히 `Active=9`로 보입니다. 쓰기가 아예 실패해 "이 복제본 없이 확정된 쓰기"가 없기 때문입니다(그림 7-4).

### LAB 7-4. 쓰기 조건을 낮추고 같은 ID로 다시 쓰기

> **재검증 통과 · 2026-12-27**　쓰기 조건 2로 같은 ID를 다시 보내 `completed`를 받았습니다. `quorum`에서 ID 99의 벡터 `[9, 1]`을 읽었고 노드 복귀 후 복제본 9개, 포인트 7개를 확인했습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52044146569/job/160919639601)

학습용으로 일관성 조건을 낮춥니다. 운영에서 기본 대처로 쓰라는 뜻이 아닙니다. 설정 변경은 메타데이터라 Raft 과반(2/3)만 있으면 됩니다.

```bash
qc PATCH "/collections/$QC" '{"params":{"write_consistency_factor":2}}' | jq -c .result
qc PUT "/collections/$QC/points?wait=true&timeout=5" "$QC_CANARY" | jq -r .result.status
sleep 2
qc_states "$QC"
echo "읽기 all   : $(qc POST "/collections/$QC/points?consistency=all" '{"ids":[99]}' | jq -r '.status.error // "성공"' | grep -o 'does not have enough active replicas\|성공')"
echo "읽기 quorum: $(qc POST "/collections/$QC/points?consistency=quorum" '{"ids":[99],"with_vector":true}' | jq -c '[.result[] | {id, vector}]')"
qc POST "/collections/$QC/points/query?consistency=quorum" '{"query":[1,0],"limit":7}' | jq -c '[.result.points[].id]'
```

예상 출력:

<!-- lab: expect -->
```text
true
completed
16343 Active=8 Dead=1
16344 Active=8 Dead=1
16345 응답 없음
읽기 all   : does not have enough active replicas
읽기 quorum: [{"id":99,"vector":[9.0,1.0]}]
[99,6,5,4,3,2,1]
```

- 조건 2에서는 살아 있는 복제본 2개로 `completed`입니다.
- 포인트 99가 들어간 샤드 하나에서 qdrant3의 복제본이 **Dead**가 됐습니다(`Active=8 Dead=1`). 나머지 두 샤드는 이후 쓰기가 없어 Active로 남습니다.
- `all` 읽기는 Dead 복제본 때문에 묻기도 전에 거부됩니다. `quorum`은 99를 포함한 7개를 돌려줍니다.

### LAB 7-5. 노드 복귀와 복구 검산

qdrant3을 다시 켜면 Dead 복제본을 살아 있는 복제본에서 다시 채운(샤드 전송) 뒤 Active로 바꿉니다. 컨테이너가 시작돼도 `/readyz`가 잠시 `some shards are not ready`라서 9개가 모두 Active가 될 때까지 기다린 뒤 검산합니다.

```bash
$QDCC start qdrant3 > /dev/null 2>&1 && echo 'qdrant3 시작'
qc_wait_active "$QC" 9 90
qc_states "$QC"
qc POST "/collections/$QC/points/query?consistency=all" '{"query":[1,0],"limit":7}' | jq -c '[.result.points[].id]'
echo "qdrant3 직접: $(qc POST "/collections/$QC/points" '{"ids":[99],"with_vector":true}' '' 16345 | jq -c '[.result[] | {id, vector}]')"
qc PATCH "/collections/$QC" '{"params":{"write_consistency_factor":3}}' | jq -c .result
qc PUT "/collections/$QC/points?wait=true" "$QC_CANARY" | jq -r .result.status
qc POST "/collections/$QC/points/count?consistency=all" '{"exact":true}' | jq -c .result
```

예상 출력:

<!-- lab: expect -->
```text
qdrant3 시작
복제본 9개 모두 Active
16343 Active=9
16344 Active=9
16345 Active=9
[99,6,5,4,3,2,1]
qdrant3 직접: [{"id":99,"vector":[9.0,1.0]}]
true
completed
{"count":7}
```

- 9개 모두 Active로 돌아왔고, `all` 읽기가 다시 성공합니다.
- qdrant3에 직접 물어도 포인트 99가 있습니다. 꺼져 있는 동안 쓴 데이터를 전송받았습니다.
- 조건을 3으로 되돌린 뒤 같은 ID·같은 값으로 한 번 더 써서 3개 모두 성공하는지 확인했습니다. 최종 개수 7.

끝나면 3노드를 멈춥니다. `stop`은 볼륨을 남기고, `lab_down`은 단일·3노드 컨테이너와 볼륨을 모두 지웁니다.

```bash
$QDCC stop > /dev/null 2>&1 && echo '3노드 정지'
```

예상 출력:

<!-- lab: expect -->
```text
3노드 정지
```

<!-- lab: skip reason="러너는 마지막에 lab_down을 따로 실행" -->
```bash
lab_down
```

### LAB 7-6. 읽기·쓰기 프록시와 API 라우팅 (선택)

앞에서는 모든 피어가 모든 샤드를 가졌습니다. 이번에는 RF를 2로 두고 사본이 없는 피어에 직접 쓰기와 검색을 요청합니다. 일반 피어가 둘 다 처리할 수 있으므로 요청 분산만 필요하면 공용 로드 밸런서로 시작할 수 있습니다.

[실습 안내와 라우팅 규칙](../labs/proxy.md)에서 공용 주소, 읽기·쓰기 전용 주소 두 개, 한 주소에서 API별로 분기하는 구성을 비교합니다. 첫 요청을 받은 피어와 실제 데이터를 보관하는 피어를 구분하고, 읽기와 삭제가 모두 `POST`일 때 올바른 경로를 확인합니다. 마지막으로 피어와 각 프록시를 따로 정지해 장애 범위를 비교합니다.

07강의 3노드가 정지한 상태에서 저장소 루트의 `python3 search/qdrant/labs/proxy/run.py`로 실행합니다. 기본 러너와 별도로 새 프로젝트를 만들고 정리합니다.

## 6. 제약사항과 주의점

| 제약 | 이유 | 대처 |
| --- | --- | --- |
| 노드 추가만으로 기존 샤드가 옮겨지지 않음(오픈소스) | 자동 재배치·리샤딩은 Qdrant Cloud 기능 | `move_shard`·`replicate_shard`로 직접 옮기고 전송 완료 확인 |
| `shard_number`는 생성 후 못 바꿈(오픈소스) | 포인트 → 샤드 해시가 샤드 수에 묶임 | 처음에 노드 증설을 고려해 넉넉히(노드 수의 배수) |
| 쓰기 실패 ≠ 미적용 | 이미 성공한 복제본은 되돌리지 않음 | 같은 ID·같은 값으로 재시도, 결과를 다시 읽어 확인 |
| 읽기 `majority`는 전부에게 물음 | 1.19.1 구현(문서 설명과 반대) | 장애 중 읽기는 `quorum`이나 숫자. 직접 장애 실험으로 확인 |
| `write_consistency_factor`를 2로 바꿔 쓴 뒤 일부 사본이 Dead | 중단된 사본이 갱신을 놓쳤고 나머지 둘로 쓰기가 확정됨 | 복귀 후 Active까지 기다리고 검산 |
| Raft는 과반이 필요 | 3노드에서 2개가 꺼지면 메타데이터 변경 불가 | 노드는 홀수(3·5), 서로 다른 장애 영역에 |
| 피어 포트 6335는 인증 없음 | 노드 간 내부 통신 | 외부 미공개, 네트워크 정책으로 격리 |
| 같은 호스트의 컨테이너 3개 | LAB 편의 | 운영은 노드를 다른 호스트·가용 영역에. 쿠버네티스는 공식 Helm 차트 |
| 컬렉션 스냅샷은 노드별 | 각 노드는 자기 샤드만 | 모든 노드에서 만들거나 샤드 스냅샷 API |

## 7. 문제 해결

| 증상 | 원인 | 확인 명령 |
| --- | --- | --- |
| 피어가 3개로 모이지 않음 | bootstrap 주소·순서, 이전 볼륨의 다른 Raft 상태 | `qc GET /cluster`, `$QDCC logs --tail 80 qdrant2` |
| 쓰기 500 `Tonic status error`·`transport error` | 복제본 피어에 연결 실패 + 조건 미달 | `qc_states`, `qc GET /cluster`의 피어 수 |
| `1 of 3 read operations failed` | `all`·`majority` 읽기 중 피어 하나 다운 | 읽기를 `quorum`으로, 피어 복구 |
| `does not have enough active replicas` | Dead 복제본 때문에 `all` 불가 | `qc GET /collections/C/cluster`의 상태, 복귀 대기 |
| 재시작 후 `/readyz`가 `some shards are not ready` | 샤드 전송·복구 중 | `qc_wait_active C 9 90`, `shard_transfers` |
| 노드를 추가했는데 부하가 그대로 | 샤드가 옮겨지지 않음 | `GET /collections/C/cluster`로 배치 확인 후 `move_shard` |

## 확인 문제

1. 3노드, `replication_factor: 3`, `write_consistency_factor: 2`에서 노드 하나가 꺼졌습니다. 쓰기는 성공합니까? 꺼진 노드의 복제본은 어떻게 됩니까?

<details><summary>답</summary>

성공합니다(2개 성공 ≥ 2). 그 쓰기를 놓친 복제본은 Dead가 되고, 노드가 돌아오면 샤드 전송으로 채워진 뒤 Active가 됩니다.

</details>

2. 같은 상황에서 읽기 `majority`와 `quorum` 중 성공하는 것은? 근거는?

<details><summary>답</summary>

`quorum`입니다. 1.19.1 소스에서 `quorum`은 과반(2개)에 묻고, `majority`는 전부(3개)에 묻습니다. API 설명과 반대이므로 실측과 소스로 확인했습니다.

</details>

3. 쓰기가 500으로 실패했습니다. 그 포인트는 어디에도 없다고 볼 수 있습니까?

<details><summary>답</summary>

아니요. 일부 복제본에는 이미 적용됐을 수 있습니다. 같은 ID·같은 값으로 다시 쓰고, 다시 읽어 확인합니다.

</details>

4. 노드가 하나 꺼진 상태에서 컬렉션 설정(PATCH)을 바꿀 수 있었던 이유는?

<details><summary>답</summary>

설정은 메타데이터라 Raft 합의로 확정되는데, 3개 중 2개가 살아 있어 과반이 되기 때문입니다. 포인트 쓰기 조건과는 별개입니다.

</details>

5. 오픈소스 Qdrant에서 노드를 4개로 늘렸는데 새 노드에 데이터가 없습니다. 왜입니까?

<details><summary>답</summary>

오픈소스는 기존 샤드를 자동으로 옮기지 않습니다. `move_shard`·`replicate_shard`로 직접 배치를 바꿔야 합니다. 샤드 수가 노드 수보다 적으면 옮길 샤드도 부족하니 처음에 샤드 수를 넉넉히 잡습니다.

</details>

다음 강의는 [네 번째 피어를 추가했는데 사본은 왜 그대로일까?](08-placement-and-transfer.md)입니다.
