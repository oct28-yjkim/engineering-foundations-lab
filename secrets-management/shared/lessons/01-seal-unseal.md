# 01. Seal·Unseal 딥다이브 — 금고 문은 누가, 어떻게 여나

[← 00 개요](00-overview-first-secret.md) · [코스 홈](../../README.md) · [다음: 02 인증·정책·토큰 →](02-auth-policy-token.md)

[용어 사전](glossary.md) · [OpenBao seal 문서](https://openbao.org/docs/concepts/seal/) · [Vault seal 문서](https://developer.hashicorp.com/vault/docs/concepts/seal)

서버가 실행 중이어도 저장된 비밀 값을 읽을 수 없는 상태를 **봉인(sealed)**이라고 합니다. 이 실습에서는 복호화에 필요한 키를 여러 조각으로 나눕니다. 서버를 재시작하고 정해진 수만큼 조각을 모았을 때 봉인이 풀리는지 확인합니다.

이 강의를 마치면:

- 저장소(storage), 암호화 벽(barrier), 루트 키, 열쇠 조각의 관계를 그림으로 설명합니다.
- dev 모드가 아닌 실제 서버를 띄워 초기화(init) → unseal → seal → 재시작을 직접 해 봅니다.
- 열쇠 조각이 모자라거나 틀렸을 때 어떤 일이 생기는지 확인하고, 암호화 키 교체(rotate)와 열쇠 조각 재발급(rekey)을 실행합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Storage | 창고 | 암호화한 데이터를 보관하는 곳입니다. 이 실습에서는 내장 Raft 저장소를 사용합니다. |
| Barrier | 창고 문 앞의 암호화 벽 | 저장소에 데이터를 쓸 때 암호화하고 읽을 때 복호화하는 구성 요소입니다. |
| Encryption key (keyring) | 벽이 쓰는 자물쇠 | 실제 데이터를 암호화하는 키. 교체(rotate)하면 새 키가 추가되고 옛 키는 옛 데이터 읽기용으로 남음 |
| Root key | 자물쇠 보관함 열쇠 | keyring을 암호화하는 키. 이 키가 메모리에 있어야 서버가 일을 함 |
| Unseal key (key share) | 보관함 열쇠를 쪼갠 조각 | 루트 키를 Shamir 방식으로 나눈 조각. 5개 중 3개처럼 정해진 수(threshold)만 모으면 복원 |
| Sealed | 문이 잠긴 상태 | 루트 키가 메모리에 없어 저장된 값을 읽을 수 없는 상태입니다. 상태 조회 등을 제외한 대부분의 API가 `503`으로 응답합니다. |
| Unsealed | 문이 열린 상태 | 루트 키를 복원해 메모리에 들고 있음. 정상 요청 처리 |
| Init | 금고 처음 만들기 | 한 번만 실행. 루트 키·열쇠 조각·첫 root token을 만들어 돌려줌 |
| Auto-unseal | 열쇠를 은행 금고(KMS)에 맡김 | 사람 대신 클라우드 KMS·HSM·Transit이 루트 키를 풀어 줌. 이때 조각은 recovery key가 됨 |

핵심은 **암호화 키와 열쇠 조각은 서로 다른 물건**이라는 점입니다. 데이터는 keyring으로 암호화되고, keyring은 루트 키로 잠기며, 루트 키는 조각으로 나뉘어 사람들에게 흩어져 있습니다.

**그림 1-1. 논리 구조: 조각 → 루트 키 → keyring → barrier**

```mermaid
flowchart LR
    subgraph People["열쇠 보관자 5명"]
        K1["조각 1"]
        K2["조각 2"]
        K3["조각 3"]
        K4["조각 4"]
        K5["조각 5"]
    end
    K1 & K2 & K3 -- "3개 모이면" --> RK["루트 키 (메모리에만)"]
    RK -- "복호화" --> KR["keyring (암호화 키 묶음)"]
    KR -- "암호화·복호화" --> B["Barrier"]
    B <--> S[("Storage: Raft 파일\n(전부 암호문)")]
```

**그림 1-2. 물리 구조: 키가 실제로 놓이는 곳**

```mermaid
flowchart TB
    subgraph PEOPLE["보관자 5명 (오프라인)"]
        SH[("unseal 조각 5개<br/>각자 따로 보관")]
    end
    subgraph CT["컨테이너 seclab-seal"]
        SRV["서버 프로세스"]
        RAM[("메모리<br/>루트 키 · keyring 평문")]
    end
    VOL[("docker 볼륨 seclab-seal-data<br/>Raft 파일 = 암호문만")]
    KMS["클라우드 KMS<br/>auto-unseal 쓸 때"]
    SH -->|"unseal 3번 입력"| SRV
    SRV -->|"재시작하면 사라짐"| RAM
    SRV -->|"암호문 쓰기"| VOL
    KMS -.->|"루트 키 복호화 (자동)"| SRV
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class SRV proc
    class SH,RAM,VOL store
    class KMS ext
```

## 2. 구조: 서버 안에서 무엇이 잠기고 풀리나

| 구성 | 하는 일 | 잠긴 상태에서 |
| --- | --- | --- |
| HTTP listener | `:8200`에서 API 요청을 받음 | 동작. `sys/health`, `sys/seal-status`, `sys/unseal`, `sys/init`만 쓸모 있음 |
| Core | 요청을 받아 인증·정책·엔진으로 보냄 | 대부분 요청에 `503 Vault is sealed` |
| Barrier | 모든 저장 데이터를 AES-GCM으로 암호화 | keyring을 못 풀어 읽기·쓰기 불가 |
| Seal (shamir) | 루트 키를 조각에서 복원하거나 KMS에 맡김 | 조각 입력을 기다림 (`Unseal Progress 1/3`) |
| Storage (raft) | 암호문을 디스크(`/openbao/file` 또는 `/vault/file`)에 저장 | 파일은 그대로 있음. 읽어도 암호문 |
| Cluster listener | 노드끼리 `:8201`로 통신 (08강) | 잠긴 노드는 클러스터 일을 못 함 |

상태 확인은 두 가지로 합니다. `status`(CLI) 또는 `GET /v1/sys/seal-status`(API)는 잠금 여부와 진행률을, `GET /v1/sys/health`는 응답 코드로 상태를 알려 줍니다.

| `sys/health` 코드 | 뜻 |
| --- | --- |
| 200 | 초기화됨, 열림, active 노드 |
| 429 | 열려 있지만 standby 노드 (08강) |
| 501 | 아직 초기화 안 됨 |
| 503 | 잠김 (sealed) |

## 3. 동작 흐름: init부터 요청 처리까지

**그림 1-3a. 동작 흐름: 초기화와 키 조각 발급**

```mermaid
sequenceDiagram
    autonumber
    participant Op as 운영자
    participant S as 서버 (Core)
    participant St as Storage (Raft)
    Op->>S: operator init (조각 5, 필요 3)
    S->>S: keyring·루트 키 생성, 루트 키를 5조각으로 나눔
    S->>St: 루트 키로 잠근 keyring 저장 (암호문)
    S-->>Op: 조각 5개 + root token (이때 한 번만 보여 줌)
    Note over S: 아직 sealed
```

초기화가 끝나도 저장소는 아직 봉인된 상태입니다.

**그림 1-3b. 동작 흐름: 키 조각을 모아 봉인 해제**

```mermaid
sequenceDiagram
    autonumber
    participant Op as 운영자
    participant S as 서버 (Core)
    participant St as Storage (Raft)
    Op->>S: operator unseal 조각1 → 1/3
    Op->>S: operator unseal 조각2 → 2/3
    Op->>S: operator unseal 조각3 → 3/3
    S->>S: 조각 3개로 루트 키 복원
    S->>St: 잠긴 keyring 읽기 → 루트 키로 풀기
    S-->>Op: Sealed false
```

봉인이 풀리면 첫 값을 암호화해 저장할 수 있습니다.

**그림 1-3c. 동작 흐름: 첫 데이터 암호화와 저장**

```mermaid
sequenceDiagram
    autonumber
    participant Op as 운영자
    participant S as 서버 (Core)
    participant St as Storage (Raft)
    Op->>S: kv put secret/app (token)
    S->>St: keyring으로 암호화해 저장
    Note over S: 재시작·operator seal 하면 루트 키가 메모리에서 사라짐 → 다시 sealed
```

틀린 조각이 섞이면 3번째 조각을 넣는 순간 루트 키로 keyring을 풀다가 실패합니다. **조각 하나하나는 맞는지 미리 검사할 수 없어서** 오류는 threshold를 채운 순간에 납니다.

## 4. 기능 한눈에

| 기능 | CLI | API |
| --- | --- | --- |
| 초기화 | `operator init -key-shares=5 -key-threshold=3` | `PUT sys/init` |
| 조각 입력 | `operator unseal <조각>` | `PUT sys/unseal` |
| 입력 진행 취소 | `operator unseal -reset` | `PUT sys/unseal` (`{"reset":true}`) |
| 잠그기 | `operator seal` | `PUT sys/seal` |
| 상태 | `status` | `GET sys/seal-status`, `GET sys/health` |
| 암호화 키 교체 | `operator rotate` | Vault `POST sys/rotate`, OpenBao `POST sys/rotate/keyring` |
| keyring 상태 | `operator key-status` | `GET sys/key-status` |
| 조각 재발급 | Vault `operator rekey`, OpenBao `operator rotate-keys` | Vault `sys/rekey/*`, OpenBao `sys/rotate/root/*` |
| root token 재발급 | `operator generate-root` | `sys/generate-root/*` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　봉인 여부와 해제 조건 → 서버 응답과 실제 읽기 가능 여부

1. **Skydive에 요청** “이 실습에서 ‘봉인 여부와 해제 조건’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 1-1. 실제 서버 띄우기 (dev 모드 아님)’입니다.
3. **결과 확인** **서버 응답과 실제 읽기 가능 여부**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 서버가 unseal된 상태에서 디스크의 Raft 파일을 통째로 복사해 갔습니다. 공격자가 이 파일만으로 secret/app 값을 읽을 수 있나요? 서버 메모리를 덤프했다면요?

실행기 계획 · 출력 대조 9 / 실행 후 직접 확인 3 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 bash로 진행합니다(Ubuntu·Amazon Linux, Windows는 WSL2). docker, curl, jq가 필요합니다. 두 제품 모두 같은 명령으로 동작하며, 차이는 `env.sh`가 정해 주는 `$CLI`(bao·vault), `$PREFIX`(BAO·VAULT), `$IMAGE`입니다.

### LAB 1-1. 실제 서버 띄우기 (dev 모드 아님)

```bash
export PRODUCT=openbao   # 또는 vault
source secrets-management/shared/labs/env.sh
# 이미지 안의 openbao·vault 사용자가 쓸 수 있는 폴더를 데이터 경로로 씁니다
DATA=/$([ "$PRODUCT" = vault ] && echo vault || echo openbao)/file
mkdir -p "$HOME/seclab-seal"
cat > "$HOME/seclab-seal/config.hcl" <<HCL
storage "raft" {
  path    = "$DATA"
  node_id = "node1"
}
listener "tcp" {
  address     = "0.0.0.0:8200"
  tls_disable = true
}
api_addr      = "http://seclab-seal:8200"
cluster_addr  = "http://seclab-seal:8201"
disable_mlock = true
HCL
docker network create seclab-seal >/dev/null 2>&1
docker rm -f seclab-seal >/dev/null 2>&1; docker volume rm seclab-seal-data >/dev/null 2>&1
docker run -d --name seclab-seal --network seclab-seal -p 127.0.0.1:8220:8200 \
  -v "$HOME/seclab-seal/config.hcl:/lab/config.hcl:ro" -v seclab-seal-data:"$DATA" \
  "$IMAGE" server -config=/lab/config.hcl >/dev/null
sleep 3
# 컨테이너 안 CLI를 부르는 짧은 함수. T에 토큰이 있으면 같이 넘깁니다
unset T
s() { docker exec -e "${PREFIX}_ADDR=http://127.0.0.1:8200" ${T:+-e "${PREFIX}_TOKEN=$T"} seclab-seal "$CLI" "$@"; }
curl -s --noproxy '*' -o /dev/null -w 'health=%{http_code}\n' http://127.0.0.1:8220/v1/sys/health
curl -s --noproxy '*' http://127.0.0.1:8220/v1/sys/seal-status | jq -c '{initialized, sealed, type}'
```

예상 출력:

<!-- lab: expect -->
```text
health=501
{"initialized":false,"sealed":true,"type":"shamir"}
```

`501`은 "아직 금고를 만들지 않았다"는 뜻입니다. `docker logs seclab-seal`에서 `Storage: raft (HA available)`를 확인합니다. 데이터 폴더를 named volume(`seclab-seal-data`)으로 연결했기 때문에 컨테이너를 재시작해도 데이터가 남습니다. 이미지가 root가 아닌 `openbao`·`vault` 사용자로 실행되므로, 이미지에 원래 있는 `/openbao/file`·`/vault/file`을 쓰면 권한 문제가 없습니다.

### LAB 1-2. 초기화: 조각 5개, 필요 3개

<!-- lab: allow-fail -->
```bash
s operator init -key-shares=5 -key-threshold=3 -format=json > "$HOME/seclab-seal/init.json"
chmod 600 "$HOME/seclab-seal/init.json"
jq '{keys: (.unseal_keys_b64|length), threshold: .unseal_threshold, root_token: (.root_token[0:6]+"...")}' "$HOME/seclab-seal/init.json"
s status
```

예상 출력 (OpenBao):

<!-- lab: expect -->
```text
{
  "keys": 5,
  "threshold": 3,
  "root_token": "s.UYto..."
}
Key                Value
---                -----
Seal Type          shamir
Initialized        true
Sealed             true
Total Shares       5
Threshold          3
Unseal Progress    0/3
Unseal Nonce       n/a
Version            2.7.3
Commit Date        2026-11-19T20:06:41Z
Storage Type       raft
HA Enabled         true
```

Vault는 root token이 `hvs.`로 시작하고, status에 `Build Date`, `Removed From Cluster false` 줄이 더 있습니다. `status`는 sealed일 때 종료 코드 `2`를 돌려주므로 스크립트에서 잠금 여부 검사에 쓸 수 있습니다.

> 실습에서는 조각 5개를 한 파일에 모았습니다. 실제로는 init 결과를 **5명에게 나눠 주고 한 곳에 모아 두지 않는 것**이 이 기능의 목적입니다. `-pgp-keys`로 조각마다 받는 사람의 공개키로 암호화해 내줄 수도 있습니다.

### LAB 1-3. 조각 3개로 열기

```bash
K() { jq -r ".unseal_keys_b64[$1]" "$HOME/seclab-seal/init.json"; }
for i in 0 1 2; do s operator unseal "$(K $i)" | grep -E "^Sealed|Unseal Progress"; done
s status | grep -E "^Sealed|HA Mode"
```

예상 출력:

<!-- lab: expect -->
```text
Sealed             true
Unseal Progress    1/3
Sealed             true
Unseal Progress    2/3
Sealed                  false
Sealed                  false
HA Mode                 active
```

세 번째 조각에서 `Sealed false`가 되고 진행률 줄은 사라집니다. 이제 비밀을 하나 저장합니다.

```bash
T=$(jq -r .root_token "$HOME/seclab-seal/init.json")
s secrets enable -version=2 -path=secret kv
s kv put secret/app db_pass=demo123 | grep version
```

예상: `Success! Enabled the kv secrets engine at: secret/`, `version            1`.

### LAB 1-4. 잠그면 무엇이 막히나

```bash
s operator seal
s kv get secret/app; echo "exit=$?"
curl -s --noproxy '*' -H "X-Vault-Token: $T" http://127.0.0.1:8220/v1/secret/data/app; echo
curl -s --noproxy '*' -o /dev/null -w 'health=%{http_code}\n' http://127.0.0.1:8220/v1/sys/health
```

예상 출력:

<!-- lab: expect -->
```text
Success! Vault is sealed.
Error making API request.

URL: GET http://127.0.0.1:8200/v1/sys/internal/ui/mounts/secret/app
Code: 503. Errors:

* Vault is sealed
exit=2
{"errors":["Vault is sealed"]}

health=503
```

root token을 갖고 있어도 읽을 수 없습니다. 잠긴 상태에서는 **토큰 검사 이전에** 루트 키가 없어서 아무 데이터도 풀 수 없기 때문입니다. OpenBao도 오류 문구는 `Vault is sealed`를 그대로 씁니다(API 호환을 위해 유지).

### LAB 1-5. 재시작하면 다시 잠긴다 · 조각이 모자라면

```bash
docker restart seclab-seal >/dev/null; sleep 3
curl -s --noproxy '*' -o /dev/null -w 'health=%{http_code}\n' http://127.0.0.1:8220/v1/sys/health
s operator unseal "$(K 3)" | grep Progress
s operator unseal "$(K 4)" | grep Progress
s operator unseal -reset | grep Progress
```

예상 출력:

<!-- lab: expect -->
```text
health=503
Unseal Progress    1/3
Unseal Progress    2/3
Unseal Progress    0/3
```

재시작하면 메모리의 루트 키가 사라지므로 **항상 sealed로 시작**합니다. 조각 2개로는 영원히 2/3에 머뭅니다. `-reset`은 입력하던 조각을 버리고 처음부터 다시 받습니다.

### LAB 1-6. 틀린 조각이 섞이면

```bash
BAD="AAAA$(K 1 | cut -c5-)"          # 조각 2번의 앞 4글자를 망가뜨림
s operator unseal "$BAD" | grep Progress
s operator unseal "$(K 0)" | grep Progress
s operator unseal "$(K 2)" 2>&1 | tail -2
s status | grep -E "^Sealed|Progress"
```

예상 출력 (OpenBao):

<!-- lab: expect -->
```text
Unseal Progress    1/3
Unseal Progress    2/3

* unable to retrieve stored keys: invalid key: failed to decrypt keys from storage: cipher: message authentication failed
Sealed             true
Unseal Progress    0/3
```

Vault는 마지막 줄이 `... error decrypting seal wrapped value` / `error decrypting using seal shamir: cipher: message authentication failed`로 조금 다릅니다. 망가진 조각도 **진행률은 올라갑니다.** 3개를 모아 계산한 루트 키로 keyring을 풀어 보는 순간 인증 태그(GCM)가 맞지 않아 실패하고, 진행률은 0으로 돌아갑니다. 이제 올바른 조각으로 엽니다.

```bash
for i in 0 2 4; do s operator unseal "$(K $i)" >/dev/null; done
s status | grep -E "^Sealed"
s kv get -field=db_pass secret/app; echo
```

예상: `Sealed                  false`, `demo123`. 조각은 아무 3개나 됩니다(1·3·5번).

### LAB 1-7. 암호화 키 교체 (rotate)

```bash
s operator key-status
s operator rotate
s operator key-status | grep Term
s kv get -field=db_pass secret/app; echo
```

예상 출력:

<!-- lab: expect -->
```text
Key Term            1
Install Time        06 Dec 26 08:31 UTC
Encryption Count    1
Success! Rotated key

Key Term            2
Install Time        06 Dec 26 08:31 UTC
Encryption Count    1
Key Term            2
demo123
```

`rotate`는 keyring에 **새 암호화 키(Term 2)를 추가**합니다. 이후 새로 쓰는 데이터는 Term 2로 암호화되고, 옛 데이터는 Term 1로 계속 읽힙니다. 서비스 중단도, 조각 입력도 필요 없습니다. 조각(루트 키)은 바뀌지 않습니다.

### LAB 1-8. 열쇠 조각 재발급 (rekey): 5개/3개 → 3개/2개

보관자가 퇴사했거나 조각이 유출된 것 같을 때 조각을 새로 만듭니다. 명령 이름이 제품마다 다릅니다.

```bash
REKEY=$([ "$PRODUCT" = vault ] && echo rekey || echo rotate-keys)
NONCE=$(s operator $REKEY -init -key-shares=3 -key-threshold=2 -format=json | jq -r .nonce)
echo "nonce=${NONCE:0:8}..."
s operator $REKEY -nonce="$NONCE" -format=json "$(K 0)" | jq -c '{progress,required,complete}'
s operator $REKEY -nonce="$NONCE" -format=json "$(K 1)" | jq -c '{progress,required,complete}'
s operator $REKEY -nonce="$NONCE" -format=json "$(K 2)" > "$HOME/seclab-seal/rekey.json"
jq -c '{complete, new_keys: (.keys_base64|length)}' "$HOME/seclab-seal/rekey.json"
```

예상 출력:

<!-- lab: expect -->
```text
nonce=6ae5a371...
{"progress":1,"required":3,"complete":null}
{"progress":2,"required":3,"complete":null}
{"complete":true,"new_keys":3}
```

재발급에도 **옛 조각 3개(옛 threshold)**가 필요합니다. 새 조각으로만 열리는지 확인합니다.

```bash
s operator seal
s operator unseal "$(K 0)" | grep Progress
s operator unseal "$(K 1)" 2>&1 | tail -1
for i in 0 1; do s operator unseal "$(jq -r ".keys_base64[$i]" "$HOME/seclab-seal/rekey.json")" | grep -E "^Sealed|^Threshold"; done
```

예상 출력:

<!-- lab: expect -->
```text
Success! Vault is sealed.
Unseal Progress    1/2
* unable to retrieve stored keys: invalid key: failed to decrypt keys from storage: cipher: message authentication failed
Sealed             true
Threshold          2
Sealed                  false
Threshold               2
```

옛 조각은 이제 threshold가 2인 새 진행에 섞여 들어가지만 루트 키를 만들지 못합니다(Vault는 `... error decrypting using seal shamir ...`). 새 조각 2개면 열립니다.

### 정리

```bash
docker rm -f seclab-seal >/dev/null; docker volume rm seclab-seal-data >/dev/null
docker network rm seclab-seal >/dev/null
rm -rf "$HOME/seclab-seal"
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 재시작·장애 후 항상 sealed | 사람이 조각을 넣기 전까지 서비스 전체 중단. 새벽 장애에 보관자 3명이 깨어나야 함 | 운영은 auto-unseal(KMS·HSM·Transit)을 씀. 조각 보관자 연락망·순번 정리 |
| init 결과는 한 번만 보여 줌 | 조각·root token을 잃으면 다시 받을 방법이 없음 | init 직후 보관자에게 나눠 주고 수령 확인. `-pgp-keys`로 암호화 전달 |
| threshold 이상 조각을 잃으면 복구 불가 | 데이터는 남아 있지만 영원히 못 엶. 백업 스냅샷도 같은 루트 키가 필요 | 조각 수에 여유를 둠(5/3). 보관자 변경 시 즉시 rekey |
| 조각 하나하나는 검증할 수 없음 | 틀린 조각은 threshold를 채울 때 한꺼번에 실패. 어느 조각이 틀렸는지 알려 주지 않음 | 보관자별로 조각 지문을 따로 기록해 두거나 rekey 후 시험 unseal |
| unseal된 서버의 메모리에는 루트 키가 있음 | 서버(host·컨테이너) 관리자를 장악당하면 barrier로는 막지 못함 | 서버 접근 권한을 분리, 메모리 덤프·core dump 금지(이미지는 `ulimit -c 0`) |
| rotate는 루트 키를 바꾸지 않음 | 조각 유출 의심 상황에 rotate만 하면 소용 없음 | 조각 유출 → rekey, 데이터 키 주기 교체 → rotate |
| OpenBao는 인증 없는 rekey가 기본 차단(2.5부터) | `operator rekey`가 `405 unsupported operation` | OpenBao는 토큰이 필요한 `operator rotate-keys`를 씀 |
| `disable_mlock` | Vault는 mlock 설정을 확인, OpenBao는 mlock 기능 자체를 제거해 `unknown or unsupported field` 경고 | 두 제품 공용 설정에 남겨도 OpenBao는 경고만 하고 무시. swap은 OS에서 끔 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 모든 API가 `503 Vault is sealed` | `status` 또는 `GET sys/seal-status`. 재시작 후 unseal을 안 했는지 |
| `health`가 `501` | 아직 init 안 됨. 엉뚱한 노드·빈 데이터 폴더로 띄우지 않았는지 (volume 연결 확인) |
| 3번째 조각에서 `message authentication failed` | 틀린 조각이 섞임 또는 rekey 전 옛 조각. `operator unseal -reset` 후 다른 조합 시도 |
| `Unseal Progress`가 다른 사람 입력과 섞임 | 여러 사람이 동시에 넣는 중. `Unseal Nonce`가 같은지 확인, 필요하면 `-reset` |
| 컨테이너가 바로 종료, `permission denied` | 데이터 경로가 이미지 사용자 소유가 아님. `/openbao/file`·`/vault/file` 사용 또는 bind mount 폴더 소유자 변경 |
| Vault가 `Failed to lock memory` | `disable_mlock = true` 또는 `--cap-add IPC_LOCK` |
| OpenBao `operator rekey`가 `405` | `operator rotate-keys` 사용 (토큰 필요) |

## 8. Vault와 OpenBao 차이

| 항목 | OpenBao 2.7.3 | Vault 2.2.2 |
| --- | --- | --- |
| CLI·환경 변수 | `bao`, `BAO_ADDR`·`BAO_TOKEN` | `vault`, `VAULT_ADDR`·`VAULT_TOKEN` |
| root token 모양 | `s.` 로 시작 | `hvs.` 로 시작 |
| 조각 재발급 | `operator rotate-keys` (인증 필요). 옛 `rekey`는 기본 차단 | `operator rekey` (인증 없이 조각으로 진행) |
| mlock | 기능 제거. `disable_mlock` 줄에 경고 | 지원. 컨테이너는 `disable_mlock = true` 또는 `IPC_LOCK` |
| auto-unseal 방식 | AWS·Azure·GCP KMS·PKCS#11 등은 2.7부터 **외부 플러그인**으로 설치. Transit seal 기본 포함 | AWS·Azure·GCP KMS·Transit 내장. HSM(PKCS#11)·seal 이중화는 Enterprise |
| 틀린 조각 오류 문구 | `cipher: message authentication failed` | 앞에 `error decrypting seal wrapped value` 추가 |
| 데이터 경로(이미지) | `/openbao/file` | `/vault/file` (이미지에 VOLUME 선언) |

## 9. 더 보기

- [OpenBao: Seal/Unseal 개념](https://openbao.org/docs/concepts/seal/)
- [OpenBao: operator rotate-keys](https://openbao.org/docs/commands/operator/rotate-keys/) · [인증 없는 rekey 기본 차단 공지](https://openbao.org/community/deprecation/unauthed-rekey/)
- [Vault: Seal/Unseal 개념](https://developer.hashicorp.com/vault/docs/concepts/seal)
- [Vault: operator rekey](https://developer.hashicorp.com/vault/docs/commands/operator/rekey) · [operator rotate](https://developer.hashicorp.com/vault/docs/commands/operator/rotate)

## 확인 문제

1. 서버가 unseal된 상태에서 디스크의 Raft 파일을 통째로 복사해 갔습니다. 공격자가 이 파일만으로 `secret/app` 값을 읽을 수 있나요? 서버 메모리를 덤프했다면요?
2. 조각 보관자 한 명이 노트북을 잃어버렸습니다. `operator rotate`와 rekey 중 무엇을 해야 하나요?
3. 조각 5개/필요 3개에서 보관자 3명이 동시에 휴가를 갔습니다. 새벽에 서버가 재시작되면 어떻게 되나요? 이 문제를 줄이는 기능은?
4. 틀린 조각을 넣었는데 왜 그 자리에서 오류가 나지 않았나요?

<details><summary>답 보기</summary>

1. 파일만으로는 못 읽습니다. 파일 안 데이터는 keyring으로 암호화돼 있고 keyring은 루트 키로 잠겨 있으며, 루트 키는 조각 3개가 있어야 복원됩니다. 하지만 unseal된 서버의 메모리에는 루트 키와 keyring이 있으므로 메모리 덤프를 얻었다면 읽을 수 있습니다. 그래서 서버 관리자 권한 보호가 별도로 필요합니다.
2. rekey(OpenBao `operator rotate-keys`, Vault `operator rekey`)입니다. 잃어버린 것은 루트 키 조각이므로 조각을 새로 발급해 옛 조각을 쓸모없게 만들어야 합니다. rotate는 데이터 암호화 키만 추가하고 루트 키는 그대로 둡니다.
3. 조각을 2개까지만 모을 수 있으므로 서버는 계속 sealed이고 모든 API가 503입니다. auto-unseal(KMS·HSM·Transit seal)을 쓰면 재시작 때 사람 없이 열립니다. 이때 조각은 recovery key가 되어 rekey·generate-root 같은 관리 작업에만 쓰입니다.
4. Shamir 조각은 각각 그냥 숫자 조각이어서 하나만 보고 맞는지 판단할 정보가 없습니다. threshold만큼 모아 루트 키를 계산하고, 그 키로 저장된 keyring을 풀 때 AES-GCM 인증 태그가 맞지 않아 그때 실패합니다.

</details>
