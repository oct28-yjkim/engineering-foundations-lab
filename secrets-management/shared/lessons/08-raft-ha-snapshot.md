# 08. Raft·HA·스냅샷 딥다이브 — 서버 한 대가 죽어도 금고가 열려 있으려면

[← 07 감사 로그·Agent](07-audit-agent.md) · [코스 홈](../../README.md)

[용어 사전](glossary.md) · [OpenBao Raft 문서](https://openbao.org/docs/configuration/storage/raft/) · [Vault Raft 문서](https://developer.hashicorp.com/vault/docs/configuration/storage/raft)

서버 3대 중 1대가 멈춰도 나머지 2대가 합의하면 Raft는 쓰기를 계속할 수 있습니다. 반면 사람이 실수로 데이터를 지우면 그 삭제도 복제됩니다. 서버 장애 때는 리더를 교체하고, 지운 데이터는 스냅샷에서 복구하는 과정을 비교합니다.

이 강의를 마치면:

- 리더·팔로워·voter·quorum(과반)의 관계를 그림으로 설명합니다.
- 3노드 클러스터를 `retry_join`으로 묶고 `list-peers`, autopilot 상태를 읽습니다.
- 리더를 강제로 죽여 새 리더가 뽑히는 시간을 재고, 과반이 무너졌을 때 쓰기가 실패하는 것을 확인합니다.
- 스냅샷을 저장하고, 지워진 비밀을 스냅샷 복원으로 되살립니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Node | 지점 | 클러스터를 구성하는 서버 프로세스 하나입니다. 각자 디스크에 데이터 사본을 보관합니다. |
| Leader (active) | 본점 | 쓰기 요청을 받아 다른 노드에 변경 기록을 복제합니다. 클러스터에 한 대만 있습니다. |
| Follower (standby) | 지점 | 리더의 변경 기록을 복제합니다. Vault에서는 요청을 리더에 전달하고, OpenBao에서는 설정에 따라 일부 읽기 요청을 직접 처리합니다. |
| Voter | 투표권 있는 지점 | 리더 선출·쓰기 확정 투표에 참여. 새로 들어온 노드는 잠시 non-voter |
| Quorum | 과반수 | 3대면 2대, 5대면 3대. 과반이 기록해야 쓰기가 확정됨 |
| Failure tolerance | 버틸 수 있는 고장 수 | 3대면 1대, 5대면 2대 |
| Election | 본점 다시 뽑기 | 리더의 신호(heartbeat)가 끊기면 남은 voter끼리 투표 |
| retry_join | 자동 합류 | 새 노드가 설정에 적힌 주소들로 계속 합류를 시도 |
| Autopilot | 자동 관리인 | 노드 건강 확인, 새 노드를 안정되면 voter로 승격, 죽은 노드 정리 |
| Snapshot | 통째 사진 | 그 순간의 전체 데이터(암호문)를 파일 하나로 저장 |

**그림 8-1. 물리 구조: Raft 3노드와 노드별 raft.db**

```mermaid
flowchart LR
    C["클라이언트"] -- "쓰기" --> L
    subgraph Cluster["Raft 클러스터 (3 voter, 과반 2)"]
        L["node1: leader / active"]
        F2["node2: follower / standby"]
        F3["node3: follower / standby"]
    end
    L -- "로그 복제 :8201" --> F2
    L -- "로그 복제 :8201" --> F3
    F2 -. "요청을 리더로 전달" .-> L
    L --> D1[("raft.db")]
    F2 --> D2[("raft.db")]
    F3 --> D3[("raft.db")]
```

**그림 8-2. 논리 구조: Raft 로그·확정·스냅샷**

```mermaid
flowchart LR
    TERM["term (임기 번호)"] -->|"선거마다 증가"| LEADER["리더 1명"]
    LEADER -->|"append"| LOG["Raft 로그<br/>index · term · 명령"]
    LOG -->|"과반(2/3) 복제되면"| COMMIT["commit index"]
    COMMIT -->|"적용"| FSM["FSM = 키·값 저장소"]
    FSM -->|"주기적"| SNAP["내부 스냅샷<br/>로그 앞부분 삭제"]
    FSM -->|"operator raft snapshot save"| BACKUP["백업 스냅샷 파일"]
    VOTER["voter 3 · non-voter"] -.->|"과반 계산"| COMMIT
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class VOTER ctrl
```

## 2. 구조: 노드 하나 안에는 무엇이 있나

| 구성 | 하는 일 | 설정·위치 |
| --- | --- | --- |
| API listener `:8200` | 클라이언트 요청. standby는 리더로 넘기거나 307 redirect | `listener "tcp"`, `api_addr` |
| Cluster listener `:8201` | 노드끼리 Raft 로그 복제·요청 전달 (항상 TLS, 인증서는 자동 생성) | `cluster_addr` |
| Raft storage | 로그(`raft/raft.db`)와 데이터(`vault.db`)를 디스크에 저장 | `storage "raft" { path, node_id }` |
| retry_join | 시작할 때 리더를 찾아 합류 요청 | `retry_join { leader_api_addr }` |
| Autopilot | voter 승격(기본 10초 안정화), 건강 판정, 죽은 노드 정리(옵션) | `operator raft autopilot get-config` |
| Seal | **노드마다 따로** unseal 필요 (Shamir일 때) | 01강 |

알아 둘 점: Raft는 **데이터 복제** 장치이고, 금고 문(seal)은 노드마다 따로 있습니다. 노드가 재시작되면 그 노드만 다시 sealed가 되므로, Shamir 방식에서는 재시작된 노드마다 조각을 넣어야 합니다.

## 3. 동작 흐름: 쓰기 확정과 리더 교체

**그림 8-3. 동작 흐름: 쓰기 확정과 리더 교체**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant L as node1 (leader)
    participant F2 as node2
    participant F3 as node3
    C->>L: PUT secret/data/app
    L->>L: 로그에 추가 (아직 미확정)
    L->>F2: 로그 복제
    L->>F3: 로그 복제
    F2-->>L: 기록 완료
    Note over L: 자신 + node2 = 과반(2/3) → 확정
    L-->>C: 200 OK
    Note over L: node1 장애 (kill)
    F2->>F2: heartbeat 끊김 감지 → 후보가 됨
    F2->>F3: 투표 요청 (term +1)
    F3-->>F2: 찬성
    Note over F2: 과반 득표 → 새 leader, HA lock 획득 → active
    C->>F2: 다음 요청부터 node2가 처리
```

과반이 없으면 4번(확정)과 11번(선출)이 모두 불가능합니다. 그래서 3대 중 2대가 죽으면 남은 1대는 데이터를 갖고 있어도 쓰기를 받지 못합니다.

## 4. 기능 한눈에

| 기능 | CLI | API |
| --- | --- | --- |
| 노드 목록·역할 | `operator raft list-peers` | `GET sys/storage/raft/configuration` |
| 클러스터 건강 | `operator raft autopilot state` | `GET sys/storage/raft/autopilot/state` |
| 수동 합류 | `operator raft join <리더 주소>` | `POST sys/storage/raft/join` |
| 노드 제거 | `operator raft remove-peer <node_id>` | `POST sys/storage/raft/remove-peer` |
| 리더 양보 | `operator step-down` | `PUT sys/step-down` |
| 스냅샷 저장 | `operator raft snapshot save <파일>` | `GET sys/storage/raft/snapshot` |
| 스냅샷 복원 | `operator raft snapshot restore <파일>` | `POST sys/storage/raft/snapshot` |
| 노드 상태 (LB용) | — | `GET sys/health` (200 active, 429 standby, 503 sealed) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　리더 상태와 스냅샷 시점 → 복원 뒤 접근 가능한 데이터의 범위

1. **Skydive에 요청** “이 실습에서 ‘리더 상태와 스냅샷 시점’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 8-1. 노드 3대 설정과 시작’입니다.
3. **결과 확인** **복원 뒤 접근 가능한 데이터의 범위**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 5노드 클러스터에서 동시에 몇 대까지 죽어도 쓰기가 계속되나요? 4노드라면요?

실행기 계획 · 출력 대조 7 / 실행 후 직접 확인 2 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 bash로 진행합니다(Ubuntu·Amazon Linux, Windows는 WSL2). docker, curl, jq, bc가 필요합니다. 메모리는 노드당 약 100MB면 충분합니다.

### LAB 8-1. 노드 3대 설정과 시작

```bash
export PRODUCT=openbao   # 또는 vault
source secrets-management/shared/labs/env.sh
DATA=/$([ "$PRODUCT" = vault ] && echo vault || echo openbao)/file
mkdir -p "$HOME/seclab-raft"
for n in 1 2 3; do
cat > "$HOME/seclab-raft/node$n.hcl" <<HCL
storage "raft" {
  path    = "$DATA"
  node_id = "node$n"
  retry_join { leader_api_addr = "http://seclab-raft-1:8200" }
  retry_join { leader_api_addr = "http://seclab-raft-2:8200" }
  retry_join { leader_api_addr = "http://seclab-raft-3:8200" }
}
listener "tcp" {
  address     = "0.0.0.0:8200"
  tls_disable = true
}
api_addr      = "http://seclab-raft-$n:8200"
cluster_addr  = "http://seclab-raft-$n:8201"
disable_mlock = true
HCL
done
docker network create seclab-raft >/dev/null 2>&1
for n in 1 2 3; do
  docker rm -f seclab-raft-$n >/dev/null 2>&1; docker volume rm seclab-raft-data$n >/dev/null 2>&1
  docker run -d --name seclab-raft-$n --network seclab-raft -p 127.0.0.1:822$n:8200 \
    -v "$HOME/seclab-raft/node$n.hcl:/lab/config.hcl:ro" -v seclab-raft-data$n:"$DATA" \
    "$IMAGE" server -config=/lab/config.hcl >/dev/null
done
sleep 3
# n <번호> <CLI 명령...> : 그 노드 안에서 CLI 실행
unset T
n() { local i=$1; shift; docker exec -e "${PREFIX}_ADDR=http://127.0.0.1:8200" ${T:+-e "${PREFIX}_TOKEN=$T"} seclab-raft-$i "$CLI" "$@"; }
# 지금 active(health 200)인 노드 번호
leader() { for i in 1 2 3; do [ "$(curl -s --noproxy '*' -m 2 -o /dev/null -w '%{http_code}' http://127.0.0.1:822$i/v1/sys/health)" = 200 ] && { echo $i; return; }; done; echo none; }
for i in 1 2 3; do curl -s --noproxy '*' -o /dev/null -w "node$i health=%{http_code}\n" http://127.0.0.1:822$i/v1/sys/health; done
```

예상 출력:

<!-- lab: expect -->
```text
node1 health=501
node2 health=501
node3 health=501
```

세 노드 모두 빈 상태입니다. `retry_join` 때문에 node2·node3은 로그에 `attempting to join possible raft leader node`를 반복하며 리더가 생기기를 기다립니다.

### LAB 8-2. node1 초기화 → 나머지 합류

실습을 짧게 하려고 조각을 1개/필요 1개로 만듭니다(조각의 의미는 01강).

```bash
n 1 operator init -key-shares=1 -key-threshold=1 -format=json > "$HOME/seclab-raft/init.json"
chmod 600 "$HOME/seclab-raft/init.json"
KEY=$(jq -r '.unseal_keys_b64[0]' "$HOME/seclab-raft/init.json"); T=$(jq -r .root_token "$HOME/seclab-raft/init.json")
n 1 operator unseal "$KEY" >/dev/null
sleep 5
for i in 2 3; do n $i operator unseal "$KEY" >/dev/null; done   # 합류한 노드도 각자 unseal
sleep 5
n 1 operator raft list-peers
```

예상 출력:

<!-- lab: expect -->
```text
Node     Address               State       Voter
----     -------               -----       -----
node1    seclab-raft-1:8201    leader      true
node2    seclab-raft-2:8201    follower    false
node3    seclab-raft-3:8201    follower    false
```

새 노드는 처음에 `Voter false`입니다. autopilot이 일정 시간(기본 10초) 건강한 것을 확인한 뒤 voter로 올립니다. 잠시 기다렸다 다시 봅니다.

```bash
sleep 12
n 1 operator raft list-peers
n 1 operator raft autopilot state | head -8
for i in 1 2 3; do curl -s --noproxy '*' -o /dev/null -w "node$i health=%{http_code}\n" http://127.0.0.1:822$i/v1/sys/health; done
```

예상 출력:

<!-- lab: expect -->
```text
Node     Address               State       Voter
----     -------               -----       -----
node1    seclab-raft-1:8201    leader      true
node2    seclab-raft-2:8201    follower    true
node3    seclab-raft-3:8201    follower    true
Healthy:                         true
Failure Tolerance:               1
Leader:                          node1
Voters:
   node1
   node2
   node3
Servers:
node1 health=200
node2 health=429
node3 health=429
```

`Failure Tolerance: 1` = 1대까지 죽어도 됩니다. 로드 밸런서는 `sys/health`가 200인 노드만 active로 보면 됩니다(429는 standby).

### LAB 8-3. 데이터 쓰고 standby에서 읽기·쓰기

```bash
n 1 secrets enable -path=secret kv-v2 >/dev/null; sleep 3
n 1 kv put secret/app db_pass=v1 >/dev/null
n 2 kv get -field=db_pass secret/app; echo
curl -s --noproxy '*' -o /dev/null -w 'standby(node2) write: %{http_code}\n' -X POST \
  -H "X-Vault-Token: $T" -d '{"data":{"y":"2"}}' http://127.0.0.1:8222/v1/secret/data/from-standby
```

예상 출력:

<!-- lab: expect -->
```text
v1
standby(node2) write: 200
```

standby에 보낸 쓰기도 성공합니다. standby가 클러스터 포트(8201)로 리더에게 요청을 **대신 전달(forwarding)**하기 때문입니다. 읽기는 제품마다 다릅니다: Vault Community는 리더에게 넘기고, OpenBao는 standby가 자기 사본에서 직접 답합니다(8절).

### LAB 8-4. 리더를 강제로 죽이고 새 리더 선출 시간 재기

`docker kill`은 전원을 뽑는 것과 같습니다(`docker stop`은 정상 종료라 리더가 미리 양보해서 훨씬 빠릅니다).

```bash
L=$(leader); echo "leader=node$L"
docker kill seclab-raft-$L >/dev/null; t0=$(date +%s.%N)
while [ "$(leader)" = none ]; do sleep 0.2; done
echo "new leader=node$(leader), 걸린 시간 $(echo "$(date +%s.%N) - $t0" | bc | cut -c1-5)초"
NL=$(leader)
n $NL operator raft list-peers
n $NL kv get -field=db_pass secret/app; echo
n $NL kv put secret/app db_pass=v2 | grep version
n $NL operator raft autopilot state | head -3
```

예상 출력 (리더 번호와 걸린 시간은 실행마다 다름):

<!-- lab: expect -->
```text
leader=node
new leader=node
Node     Address               State       Voter
...
v1
version            2
Healthy:                         false
Failure Tolerance:               0
```

실측값은 OpenBao 9.1~14.6초, Vault 8.6~13.5초였습니다(여러 번 실행). 이 시간 동안 쓰기는 실패하거나 대기합니다. 클라이언트는 재시도해야 합니다. node1은 죽었지만 목록에는 남아 있고(`follower`로 표시), autopilot이 `Healthy: false`, `Failure Tolerance: 0`으로 "이제 한 대만 더 죽으면 끝"이라고 알려 줍니다.

### LAB 8-5. 과반이 무너지면

남은 두 대 중 리더를 하나 더 죽입니다.

```bash
L=$(leader); A=$(for i in 1 2 3; do [ "$i" != "$L" ] && docker ps --format '{{.Names}}' | grep -qx seclab-raft-$i && echo $i; done | head -1)
echo "leader=node$L, 살아남을 노드=node$A"
docker kill seclab-raft-$L >/dev/null; sleep 20
curl -s --noproxy '*' -o /dev/null -w "node$A health=%{http_code}\n" http://127.0.0.1:822$A/v1/sys/health
curl -s --noproxy '*' -m 10 -o /dev/null -w "node$A write=%{http_code}\n" -X POST \
  -H "X-Vault-Token: $T" -d '{"data":{"db_pass":"v3"}}' http://127.0.0.1:822$A/v1/secret/data/app
curl -s --noproxy '*' -m 10 -o /dev/null -w "node$A read=%{http_code}\n" \
  -H "X-Vault-Token: $T" http://127.0.0.1:822$A/v1/secret/data/app
```

예상 출력:

| 줄 | OpenBao | Vault |
| --- | --- | --- |
| health | `429` (standby) | `474` (standby인데 active에 연결 못 함) |
| write | `307` (죽은 옛 리더 주소로 redirect) | `307` |
| read | `200` (자기 사본에서 응답, 최신이 아닐 수 있음) | `307` |

남은 한 대는 혼자서는 과반(2)을 만들 수 없어 리더가 되지 못합니다. 쓰기는 죽은 리더 주소로 redirect될 뿐 성공하지 않습니다. CLI로 쓰면 `dial tcp: lookup seclab-raft-N ... no such host`처럼 redirect를 따라가다 실패합니다.

### LAB 8-6. 노드를 되살리고 다시 unseal

```bash
for i in 1 2 3; do docker start seclab-raft-$i >/dev/null 2>&1; done; sleep 3
for i in 1 2 3; do n $i status -format=json | jq -r --arg i $i '"node\($i) sealed=\(.sealed)"'; done
for i in 1 2 3; do n $i operator unseal "$KEY" >/dev/null 2>&1; done
sleep 15
NL=$(leader); echo "leader=node$NL"
n $NL operator raft list-peers
n $NL kv get -field=db_pass secret/app; echo
```

예상 출력:

<!-- lab: expect -->
```text
node1 sealed=
node2 sealed=
node3 sealed=
leader=node
Node     Address               State       Voter
----     -------               -----       -----
...
v2
```

재시작한 두 노드는 `sealed=true`로 돌아오고, 계속 살아 있던 한 대만 `sealed=false`입니다(어느 노드인지는 실행마다 다름). unseal하면 다시 과반이 생겨 리더가 선출되고 `list-peers`에 세 노드가 모두 보입니다. 쓰다 만 `v3`는 확정되지 않았으므로 값은 `v2`입니다.

### LAB 8-7. 스냅샷 저장 → 실수로 삭제 → 복원

스냅샷은 API로 받으면 파일 권한 문제 없이 호스트에 바로 저장됩니다.

```bash
L=$(leader); LADDR=http://127.0.0.1:822$L
curl -s --noproxy '*' -H "X-Vault-Token: $T" -o "$HOME/seclab-raft/backup.snap" \
  -w 'save: %{http_code}\n' $LADDR/v1/sys/storage/raft/snapshot
ls -l "$HOME/seclab-raft/backup.snap" | awk '{print $5" bytes"}'
n $L kv metadata delete secret/app                # 실수로 전부 삭제
n $L kv get secret/app 2>&1 | tail -1
curl -s --noproxy '*' -H "X-Vault-Token: $T" -X POST --data-binary @"$HOME/seclab-raft/backup.snap" \
  -w 'restore: %{http_code}\n' $LADDR/v1/sys/storage/raft/snapshot
sleep 5
for i in 1 2 3; do echo "node$i: $(n $i kv get -field=db_pass secret/app 2>&1)"; done
```

예상 출력:

<!-- lab: expect -->
```text
save: 200
20505 bytes
Success! Data deleted (if it existed) at: secret/metadata/app
No value found at secret/data/app
restore: 204
node1: v2
node2: v2
node3: v2
```

Vault 스냅샷은 약 15~16KB, OpenBao는 약 20KB였습니다. 복원은 리더에 적용된 뒤 Raft로 모든 노드에 퍼집니다. 스냅샷 안의 데이터는 **암호문**이라 같은 루트 키(같은 조각)가 있어야 열 수 있습니다. 다른 클러스터에 복원할 때는 `-force`가 필요하고, 그 클러스터는 스냅샷 쪽 조각으로 unseal해야 합니다.

`docker exec`로 CLI 스냅샷(`operator raft snapshot save /tmp/x.snap`)을 쓰면 파일이 컨테이너 안에 생기고, `docker cp`로 넣은 파일은 이미지 사용자(openbao·vault)가 읽지 못해 `permission denied`가 날 수 있습니다. 그래서 위처럼 API를 쓰는 편이 간단합니다.

### 정리

```bash
for i in 1 2 3; do docker rm -f seclab-raft-$i >/dev/null 2>&1; docker volume rm seclab-raft-data$i >/dev/null 2>&1; done
docker network rm seclab-raft >/dev/null
rm -rf "$HOME/seclab-raft"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 과반이 없으면 쓰기 불가 | 3대 중 2대 장애 → 서비스 쓰기 중단 | 3대(1대 허용) 또는 5대(2대 허용). 서로 다른 가용 영역에 분산 |
| 짝수 노드는 이득이 없음 | 4대도 과반이 3이라 1대만 허용 → 3대와 같음 | 홀수 개로 구성 |
| 리더 교체 동안 요청 실패 | 실측 약 10~15초 쓰기 불가 | 클라이언트 재시도·타임아웃, LB는 `sys/health` 200만 active |
| 재시작한 노드는 sealed (Shamir) | 노드마다 조각 입력이 필요, 사람이 없으면 클러스터가 점점 줄어듦 | 운영은 auto-unseal |
| 죽은 노드가 목록에 남음 | `list-peers`에 남아 과반 계산에 포함 → 내결함성 저하 | 복구 불가면 `operator raft remove-peer`. autopilot `cleanup_dead_servers` 옵션 |
| 스냅샷은 같은 루트 키가 있어야 열림 | 조각·KMS 키를 잃으면 백업도 쓸모없음 | 조각·KMS 키 보관을 백업 계획에 포함, 정기 복원 시험 |
| 복원은 클러스터 전체를 그 시점으로 되돌림 | 스냅샷 이후의 모든 쓰기(다른 비밀, 발급한 lease)가 사라짐 | 복원 전 현재 상태 스냅샷을 하나 더 저장. 단일 비밀 복구는 KV 버전 기능(03강) 먼저 |
| 노드 간 시간·네트워크 지연 | 지연이 크면 heartbeat 실패로 리더가 자주 바뀜 | 같은 리전 안에서 구성. 지역 간 복제는 별도 기능(Vault Enterprise) |
| 클러스터 포트 8201 | 막히면 합류·복제·요청 전달이 실패 | 노드 간 8200·8201 모두 허용 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 새 노드가 계속 `Voter false` | 10초 이상 기다렸는지, `autopilot state`의 그 노드 `Healthy` |
| 합류가 안 됨 (`attempting to join` 반복) | 리더가 unseal 됐는지, `leader_api_addr` 이름이 컨테이너 DNS로 풀리는지, 8201 포트 |
| 합류한 노드가 `sealed` | Shamir에서는 노드마다 unseal 필요 |
| standby 쓰기가 `307` | 리더가 없음(과반 붕괴) 또는 클라이언트가 forwarding 대신 redirect를 받음. `autopilot state`의 Leader |
| health `474` (Vault) | standby가 active에 연결 못 함. 리더 장애·네트워크 확인 |
| `Failure Tolerance: 0` | 이미 한 대가 죽었음. 복구하거나 `remove-peer` 후 새 노드 추가 |
| 스냅샷 복원 후 unseal 안 됨 | 다른 클러스터의 스냅샷을 `-force`로 넣었음. 스냅샷을 만든 클러스터의 조각 사용 |
| CLI 스냅샷 `permission denied` | 컨테이너 사용자 권한. API(`sys/storage/raft/snapshot`)로 저장·복원 |

## 8. Vault와 OpenBao 차이

| 항목 | OpenBao 2.7.3 | Vault 2.2.2 (Community) |
| --- | --- | --- |
| standby 읽기 | standby가 자기 사본으로 직접 응답 (읽기 확장). 리더가 없어도 읽기 `200` | 모든 요청을 active로 전달. 리더 없으면 `307` |
| 일관성 제어 | 2.7부터 `X-Vault-Index`·`X-Vault-Inconsistent` 헤더로 "방금 쓴 값 읽기" 보장 | Community는 standby가 읽지 않으므로 해당 없음 (Enterprise performance standby는 별도) |
| 리더 없는 standby의 health | `429` | `474` |
| 리더 선출 실측 (kill 후) | 9.1~14.6초 | 8.6~13.5초 |
| 스냅샷 크기 (같은 데이터) | 약 20KB | 약 15~16KB |
| 자동 스냅샷·DR 복제·지역 간 복제 | 내장 자동 스냅샷 없음. 공식 문서도 [CronJob + API 예시](https://openbao.org/docs/platform/k8s/helm/examples/snapshot-cronjob/)로 안내 | 자동 스냅샷·DR·performance replication은 Enterprise |
| 저장소 선택지 | raft 외 PostgreSQL(2.7부터 standby 읽기 확장), PebbleDB(비HA). file 저장소 제거 | raft, consul 등 (file은 단일 노드용으로 남음) |

## 9. 더 보기

- [OpenBao: Integrated storage (Raft) 설정](https://openbao.org/docs/configuration/storage/raft/) · [operator raft 명령](https://openbao.org/docs/commands/operator/raft/)
- [OpenBao 2.7 릴리스 노트 (일관성 헤더, PostgreSQL 읽기 확장)](https://openbao.org/community/release-notes/2-7-0/)
- [Vault: Integrated storage](https://developer.hashicorp.com/vault/docs/concepts/integrated-storage) · [Autopilot](https://developer.hashicorp.com/vault/docs/concepts/integrated-storage/autopilot)
- [Vault: sys/health 응답 코드](https://developer.hashicorp.com/vault/api-docs/system/health)

## 확인 문제

1. 5노드 클러스터에서 동시에 몇 대까지 죽어도 쓰기가 계속되나요? 4노드라면요?
2. LAB 8-5에서 남은 노드는 데이터를 다 갖고 있는데 왜 리더가 되지 못하나요?
3. 운영자가 실수로 `secret/` 아래 비밀 하나를 지웠습니다. 바로 스냅샷 복원을 하면 어떤 부작용이 있나요? 더 나은 방법은?
4. OpenBao standby에서 읽은 값이 방금 리더에 쓴 값과 다를 수 있는 이유와, 이를 막는 방법은?

<details><summary>답 보기</summary>

1. 5노드는 과반이 3이므로 2대까지 죽어도 됩니다. 4노드는 과반이 3이라 1대만 허용되어 3노드와 같습니다. 그래서 홀수로 구성합니다.
2. 리더가 되려면 voter 과반(3대 중 2대)의 표가 필요한데 혼자서는 1표뿐입니다. 혼자 리더가 될 수 있다면 네트워크가 끊겨 나뉜 양쪽이 각자 리더가 되는 split-brain이 생기기 때문에 Raft는 이를 막습니다.
3. 스냅샷 시점 이후의 모든 변경(다른 비밀 수정, 새 정책, 발급된 토큰·lease)이 함께 사라집니다. KV v2라면 `kv undelete`나 이전 버전 읽기(03강)로 그 비밀만 되살리는 것이 먼저입니다. `kv metadata delete`처럼 버전까지 지웠다면 스냅샷을 별도 클러스터에 복원해 그 값만 꺼내 오는 방법을 씁니다.
4. standby는 리더의 로그를 비동기로 받아 적용하므로 방금 쓴 기록이 아직 도착하지 않았을 수 있습니다. 2.7의 `X-Vault-Index` 헤더로 "이 인덱스 이후 상태를 보여 달라"고 요청하거나, 일관성이 중요한 읽기는 active 노드(health 200)로 보냅니다.

</details>
