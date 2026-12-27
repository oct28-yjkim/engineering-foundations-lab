# 02. 인증·정책·토큰 딥다이브: 누가, 어느 경로에서, 무엇을 할 수 있나

[← 01 Seal·Unseal](01-seal-unseal.md) · [코스 홈](../../README.md) · [다음: 03 KV v2 →](03-kv-v2.md)

[용어 사전](glossary.md) · [OpenBao 정책 문서](https://openbao.org/docs/concepts/policies/) · [Vault 정책 문서](https://developer.hashicorp.com/vault/docs/concepts/policies)

로그인이 성공해도 비밀번호를 읽거나 바꿀 권한이 없을 수 있습니다. Vault와 OpenBao는 로그인한 사용자에게 **토큰**을 발급하고, 토큰에 연결된 **정책**으로 경로마다 허용할 작업을 정합니다. 같은 토큰으로 읽기와 쓰기를 시도해 결과를 비교합니다.

이 강의를 마치면:

- auth method, 토큰, 정책, entity의 관계를 그림으로 설명합니다.
- 정책 HCL을 직접 써서 같은 사용자의 허용(200)과 거부(403)를 경로별로 확인합니다.
- 부모 토큰을 폐기하면 자식 토큰이 함께 사라지는 것을 실측합니다.
- 사람용 로그인(userpass)과 프로그램용 로그인(AppRole)을 구분해서 씁니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Auth method | 출입 심사대 | 사용자나 프로그램의 신원을 확인합니다. `auth/<이름>/`에 `userpass`, `approle`, `kubernetes`, `jwt`/`oidc` 등을 연결합니다. |
| Token | 출입증 | 로그인 후 발급받아 권한이 필요한 API 요청의 `X-Vault-Token` 헤더에 넣는 값입니다. |
| Policy | 출입 가능 구역표 | 각 경로에서 허용할 작업과 거부할 작업을 HCL로 작성한 규칙입니다. |
| Capability | 할 수 있는 동작 | `create`, `read`, `update`, `patch`, `delete`, `list`, `sudo`, `deny` |
| TTL | 출입증 유효시간 | 지나면 토큰이 자동 폐기. 갱신(renew)하면 연장 |
| Max TTL | 연장 한도 | 아무리 갱신해도 이 시간을 넘지 못함 |
| 부모·자식 토큰 | 보증인 관계 | 토큰으로 만든 토큰은 자식. 부모가 폐기되면 자식도 폐기 |
| Orphan 토큰 | 보증인 없는 출입증 | 부모가 없는 토큰. 로그인으로 받은 토큰은 기본이 orphan |
| Accessor | 출입증 일련번호 | 토큰 값 없이 조회·폐기만 할 수 있는 별도 ID. 관리자가 토큰 원문을 몰라도 회수 가능 |
| Entity | 사람 한 명의 신원 카드 | 여러 로그인 방법(alias)을 한 사람으로 묶는 identity 객체 |

핵심은 **권한은 토큰이 아니라 정책에 있다**는 점입니다. 토큰은 "어떤 정책 묶음을 들고 있는가"만 알고, 판단은 매 요청마다 정책으로 다시 합니다.

**그림 2-1. 논리 구조: 로그인 방법·토큰·정책·경로**

```mermaid
flowchart LR
    U["사용자 alice"] -- "아이디·비밀번호" --> UP["auth/userpass"]
    APP["CI 프로그램"] -- "role_id + secret_id" --> AR["auth/approle"]
    UP --> T1["토큰 (정책: default, team-a-read)"]
    AR --> T2["토큰 (정책: default, team-a-read)"]
    UP -. "alias" .-> E["Entity (신원 카드)"]
    T1 --> P["정책 team-a-read"]
    T2 --> P
    P --> S1["secret/data/team-a/* : read"]
    P --> S2["secret/data/team-a/admin : deny"]
```

**그림 2-2. 물리 구조: 자격 증명이 놓이는 곳**

```mermaid
flowchart TB
    subgraph PC["사용자 PC"]
        CLI["CLI"]
        TF[("~/.vault-token 등<br/>토큰 파일")]
    end
    subgraph CI["CI 러너"]
        JOB["작업"]
        RID[("role_id (설정) · secret_id (주입)")]
    end
    subgraph CT["서버 컨테이너 :8200"]
        SRV["서버 프로세스<br/>auth/ · 정책 검사"]
        ST[("저장소<br/>토큰 해시 · 정책 · userpass 해시")]
    end
    CLI -->|"userpass 로그인"| SRV
    SRV -->|"토큰 반환"| TF
    JOB -->|"approle 로그인"| SRV
    JOB -->|"읽기"| RID
    SRV -->|"읽기·쓰기"| ST
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    class CLI,JOB,SRV proc
    class TF,RID,ST store
```

## 2. 구조: 요청 하나가 거치는 부품

| 구성 | 하는 일 | 확인 명령 |
| --- | --- | --- |
| Auth method (`auth/…`) | 신분 확인 후 토큰 발급 요청 | `cli auth list` |
| Token store (`auth/token/`) | 토큰 생성·조회·갱신·폐기. 항상 켜져 있음 | `cli token lookup` |
| Policy store (`sys/policy/`) | 정책 HCL 저장 | `cli policy list` |
| ACL 판정기 (core 안) | 요청 경로·동작을 정책과 대조. 기본은 **거부** | `sys/capabilities-self` |
| Identity store (`identity/`) | entity·alias·group 저장. 사람 단위로 정책을 붙일 때 사용 | `cli list identity/entity/id` |
| Lease 관리자 | 토큰·동적 비밀의 만료 시각을 추적하고 만료 시 폐기 | 04강에서 자세히 |

정책 HCL의 경로 규칙은 다음 네 가지만 기억하면 됩니다.

| 규칙 | 예 | 뜻 |
| --- | --- | --- |
| 정확한 경로 | `secret/data/team-a/db` | 그 경로 하나 |
| 끝의 `*` | `secret/data/team-a/*` | 그 아래 **모든 깊이**의 경로(접두사 일치) |
| 중간의 `+` | `secret/metadata/+/db` | 정확히 **한 단계**만 아무 이름 |
| `deny` | `capabilities = ["deny"]` | 다른 어떤 허용보다 우선. 여러 정책 중 하나라도 deny면 거부 |

여러 경로 규칙이 겹치면 **가장 구체적인 경로 하나**가 적용되고, 같은 경로가 여러 정책에 있으면 capability를 **합칩니다**(deny는 항상 이김). KV v2는 데이터가 `secret/data/…`, 목록·버전 정보가 `secret/metadata/…`에 있으므로 정책에 둘을 따로 적습니다.

## 3. 동작 흐름: 로그인부터 허용·거부까지

**그림 2-3a. 동작 흐름: 로그인 후 정책이 연결된 토큰 받기**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant A as auth/userpass
    participant TS as Token store
    participant ID as Identity store
    C->>A: POST /v1/auth/userpass/login/alice {password}
    A->>A: 비밀번호 해시 비교
    A->>ID: alias(alice@userpass) → entity 조회·생성
    A->>TS: 토큰 생성 (정책 default+team-a-read, TTL 1h)
    TS-->>C: auth.client_token, lease_duration=3600
```

로그인으로 받은 같은 토큰을 두 경로에 보내 권한 차이를 확인합니다.

**그림 2-3b. 동작 흐름: 같은 토큰으로 두 경로를 읽은 결과**

```mermaid
sequenceDiagram
    autonumber
    participant C as 클라이언트
    participant TS as Token store
    participant ACL as ACL 판정
    participant KV as secret/ (KV v2)
    C->>KV: GET /v1/secret/data/team-a/db (X-Vault-Token)
    KV->>TS: 토큰 유효? 정책 목록?
    KV->>ACL: read secret/data/team-a/db 허용?
    ACL-->>KV: team-a/* 에 read 있음 → 허용
    KV-->>C: 200 + 데이터
    C->>KV: GET /v1/secret/data/team-b/db
    ACL-->>C: 403 permission denied
```

응답 코드로 어디서 막혔는지 구분합니다.

| 코드 | 뜻 | 대표 원인 |
| --- | --- | --- |
| 200 / 204 | 허용 | 정책에 해당 capability 있음 |
| 400 | 요청 자체가 잘못됨 | 로그인 정보 불일치(AppRole `invalid role or secret ID`), 자식 정책이 부모보다 넓음 |
| 403 | 권한 없음 **또는** 토큰이 무효·만료 | 정책에 없음, deny, 폐기된 토큰. 두 경우 모두 `permission denied` |
| 404 | 경로에 데이터 없음 | 권한은 있지만 비밀이 없음 |

## 4. 기능 한눈에

| 기능 | CLI 예 | API |
| --- | --- | --- |
| auth method 켜기 | `cli auth enable userpass` | `POST sys/auth/userpass` |
| 정책 쓰기·읽기 | `cli policy write <이름> <파일>` | `PUT sys/policy/<이름>` |
| 사용자 만들기 | `cli write auth/userpass/users/alice password=… policies=…` | `POST auth/userpass/users/alice` |
| 로그인 | `cli login -method=userpass username=alice` | `POST auth/userpass/login/alice` |
| 토큰 생성 | `cli token create -policy=… -ttl=30m` | `POST auth/token/create` |
| 토큰 조회·갱신·폐기 | `cli token lookup`, `renew`, `revoke` | `auth/token/lookup-self`, `renew-self`, `revoke` |
| 내 권한 확인 | `cli token capabilities <경로>` | `POST sys/capabilities-self` |
| AppRole 로그인 | `cli write auth/approle/login role_id=… secret_id=…` | `POST auth/approle/login` |
| entity 조회 | `cli list identity/entity/id` | `LIST identity/entity/id` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　인증 방식과 경로 정책 → 작업별 접근 허용 범위

1. **Skydive에 요청** “이 실습에서 ‘인증 방식과 경로 정책’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 2-1. auth method 켜기’입니다.
3. **결과 확인** 발급 TTL과 남은 TTL을 구분하고 부모 폐기 후 세 토큰의 HTTP 상태를 대조하세요. Skydive에 “내 결과와 아래 재검증 기록을 비교하고, 차이가 있으면 처음 달라진 단계에서 멈춰 줘.”라고 요청하세요.

**마무리 질문** 정책에 path "secret/data/app/&#42;" { capabilities = &#91;"read", "list"&#93; }만 있을 때 cli kv list secret/app이 403인 이유는?

실행기 계획 · 출력 대조 9 / 실행 후 직접 확인 5 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 진행합니다. 처음 한 번 환경을 띄웁니다.

```bash
export PRODUCT=openbao   # 또는 vault
source secrets-management/shared/labs/env.sh
lab_up
```

예상 출력: `openbao 준비 완료: http://127.0.0.1:8200 (2.7.3)` (Vault는 `vault 준비 완료: ... (2.2.2)`)

### LAB 2-1. auth method 켜기

```bash
cli auth enable userpass
cli auth enable approle
cli auth list
```

예상 출력:

<!-- lab: expect -->
```text
Success! Enabled userpass auth method at: userpass/
Success! Enabled approle auth method at: approle/
Path         Type        Accessor                  Description                Version
----         ----        --------                  -----------                -------
approle/     approle     auth_approle_637a5846     n/a                        n/a
token/       token       auth_token_019dc322       token based credentials    n/a
userpass/    userpass    auth_userpass_0f6824ed    n/a                        n/a
```

`token/`은 끌 수 없는 기본 auth method입니다. Accessor 값은 실행마다 다릅니다.

### LAB 2-2. 정책을 쓰고 사용자에게 붙이기

팀 A 비밀만 읽을 수 있고, 그중 `admin`은 막는 정책입니다.

```bash
cli kv put secret/team-a/db password=pw-a >/dev/null
cli kv put secret/team-a/admin root=x     >/dev/null
cli kv put secret/team-b/db password=pw-b >/dev/null

cat <<'EOF' | cli policy write team-a-read -
path "secret/data/team-a/*" {
  capabilities = ["read"]
}
path "secret/data/team-a/admin" {
  capabilities = ["deny"]
}
path "secret/metadata/+/db" {
  capabilities = ["read"]
}
EOF

cli write auth/userpass/users/alice password=alicepw policies=team-a-read token_ttl=1h token_max_ttl=4h
```

예상 출력: `Success! Uploaded policy: team-a-read`, `Success! Data written to: auth/userpass/users/alice`

로그인은 토큰 없이 `curl`로 직접 보내 봅니다.

```bash
LOGIN=$(curl -s --noproxy '*' -X POST -d '{"password":"alicepw"}' "$ADDR/v1/auth/userpass/login/alice")
echo "$LOGIN" | jq -c '.auth | {token_policies, lease_duration, renewable, token_type}'
ALICE=$(echo "$LOGIN" | jq -r .auth.client_token)
```

예상 출력:

<!-- lab: expect -->
```text
{"token_policies":["default","team-a-read"],"lease_duration":3600,"renewable":true,"token_type":"service"}
```

`default` 정책은 자동으로 붙습니다. 자기 토큰 조회·갱신·폐기 같은 최소 동작만 허용합니다.

### LAB 2-3. 허용·거부 표 채우기

`API_TOKEN` 변수를 바꾸면 `code`·`api` 함수가 그 토큰으로 요청합니다.

```bash
export API_TOKEN=$ALICE
echo "data  team-a/db    read  : $(code GET  secret/data/team-a/db)"
echo "data  team-a/admin read  : $(code GET  secret/data/team-a/admin)"
echo "data  team-b/db    read  : $(code GET  secret/data/team-b/db)"
echo "data  team-a/db    write : $(code POST secret/data/team-a/db '{"data":{"password":"x"}}')"
echo "meta  team-a       list  : $(code LIST secret/metadata/team-a)"
echo "meta  team-b/db    read  : $(code GET  secret/metadata/team-b/db)"
echo "meta  team-a/x/db  read  : $(code GET  secret/metadata/team-a/x/db)"
api GET secret/data/team-b/db | jq -c .
```

예상 출력 (두 제품 동일):

<!-- lab: expect -->
```text
data  team-a/db    read  : 200
data  team-a/admin read  : 403
data  team-b/db    read  : 403
data  team-a/db    write : 403
meta  team-a       list  : 403
meta  team-b/db    read  : 200
meta  team-a/x/db  read  : 403
{"errors":["1 error occurred:\n\t* permission denied\n\n"]}
```

| 요청 | 결과 | 이유 |
| --- | --- | --- |
| `data/team-a/db` read | 200 | `team-a/*`에 read |
| `data/team-a/admin` read | 403 | 더 구체적인 경로에 `deny` |
| `data/team-b/db` read | 403 | 맞는 규칙 없음 → 기본 거부 |
| `data/team-a/db` write | 403 | read만 있고 create/update 없음 |
| `metadata/team-a` list | 403 | metadata에는 `+/db`만 있음. list는 별도 capability |
| `metadata/team-b/db` read | 200 | `+`가 `team-b` 한 단계에 일치 |
| `metadata/team-a/x/db` read | 403 | `+`는 한 단계만. `team-a/x`는 두 단계 |

### LAB 2-4. 요청 전에 권한 물어보기

```bash
api POST sys/capabilities-self \
  '{"paths":["secret/data/team-a/db","secret/data/team-a/admin","secret/data/team-b/db","secret/metadata/team-b/db"]}' \
  | jq -c '{a: .["secret/data/team-a/db"], admin: .["secret/data/team-a/admin"], b: .["secret/data/team-b/db"], meta_b: .["secret/metadata/team-b/db"]}'
api GET auth/token/lookup-self | jq -c '.data | {display_name, policies, ttl, type, orphan, path}'
unset API_TOKEN
```

예상 출력:

<!-- lab: expect -->
```text
{"a":["read"],"admin":["deny"],"b":["deny"],"meta_b":["read"]}
{"display_name":"userpass-alice","policies":["default","team-a-read"],"ttl":3600,"type":"service","orphan":true,"path":"auth/userpass/login/alice"}
```

규칙이 없는 경로도 `deny`로 표시됩니다. 로그인 토큰은 `orphan: true`입니다. 부모 토큰이 없으므로 다른 토큰을 폐기해도 영향받지 않습니다.

<a id="lab-recheck"></a>

### LAB 2-5. 토큰 트리와 연쇄 폐기

> **재검증 통과 · 2026-12-27**　OpenBao에서 `creation_ttl=600`과 `0 < ttl ≤ 600`을 확인했습니다. 부모를 폐기하자 부모와 자식은 각각 403, 독립 토큰은 200을 반환했습니다. [Ubuntu 실행 로그](https://github.com/oct28-yjkim/engineering-foundations-lab/actions/runs/52043659479/job/160918039431)

자식 토큰을 만들려면 `auth/token/create` 권한이 필요합니다.

```bash
cat <<'EOF' | cli policy write token-maker -
path "auth/token/create" {
  capabilities = ["create", "update"]
}
EOF
P=$(cli token create -policy=team-a-read -policy=token-maker -ttl=30m -format=json | jq -r .auth.client_token)
C=$(CLI_TOKEN=$P cli token create -policy=team-a-read -ttl=10m -format=json | jq -r .auth.client_token)
O=$(cli token create -policy=team-a-read -orphan -format=json | jq -r .auth.client_token)

CLI_TOKEN=$P cli token create -policy=admin -ttl=1h 2>&1 | tail -1     # 부모보다 넓은 정책 요청
CLI_TOKEN=$C cli token lookup -format=json | jq -er '
  .data | "orphan \(.orphan)", "policies \(.policies | sort | join(" "))",
  "issued \(.creation_ttl)s", "remaining_valid \(.ttl > 0 and .ttl <= .creation_ttl)"'
```

예상 출력:

<!-- lab: expect -->
```text
Success! Uploaded policy: token-maker
* child policies must be subset of parent
orphan false
policies default team-a-read
issued 600s
remaining_valid true
```

발급 TTL은 600초입니다. 조회하는 동안 시간이 지나므로 남은 TTL은 0초보다 크고 발급 TTL 이하인지 확인합니다. 이제 부모를 폐기하고 세 토큰의 상태를 봅니다.

```bash
cli token revoke "$P"
for t in P C O; do eval v=\$$t; echo "$t: $(API_TOKEN=$v code GET auth/token/lookup-self)"; done
```

예상 출력:

<!-- lab: expect -->
```text
Success! Revoked token (if it existed)
P: 403
C: 403
O: 200
```

자식 `C`는 부모와 함께 사라졌고, orphan `O`는 살아 있습니다.

배치(batch) 토큰은 저장소에 기록하지 않는 가벼운 토큰입니다. 갱신과 자식 생성이 안 됩니다.

```bash
B=$(cli token create -type=batch -policy=team-a-read -ttl=10m -format=json | jq -r .auth.client_token)
S=$(cli token create -policy=team-a-read -format=json | jq -r .auth.client_token)
echo "batch=${B:0:4}  service=${S:0:4}"
echo "read: $(API_TOKEN=$B code GET secret/data/team-a/db)"
API_TOKEN=$B api POST auth/token/renew-self | jq -c .
```

예상 출력 (OpenBao / Vault):

<!-- lab: expect -->
```text
batch=b.AA  service=s.If
read: 200
{"errors":["batch tokens cannot be renewed"]}
```

Vault에서는 앞부분이 `batch=hvb.`, `service=hvs.`로 나옵니다. 토큰 앞글자만 봐도 종류를 알 수 있습니다.

토큰 원문 대신 accessor로 조회·폐기할 수 있습니다. 감사 로그와 관리 도구는 accessor를 씁니다.

```bash
ACC=$(API_TOKEN=$S api GET auth/token/lookup-self | jq -r .data.accessor)
cli token lookup -accessor "$ACC" | grep -E '^(id|policies) '
cli token revoke -accessor "$ACC"
echo "S after revoke: $(API_TOKEN=$S code GET auth/token/lookup-self)"
```

예상 출력: `id n/a`(accessor로는 토큰 원문을 볼 수 없음), `policies [default team-a-read]`, 폐기 후 `403`.

### LAB 2-6. 프로그램용 로그인: AppRole

`role_id`는 아이디(덜 비밀), `secret_id`는 비밀번호(짧게, 한 번만)입니다. 여기서는 `secret_id`를 **한 번만** 쓰게 만듭니다.

```bash
cli write auth/approle/role/ci token_policies=team-a-read token_ttl=20m secret_id_ttl=1h secret_id_num_uses=1
ROLE_ID=$(cli read -field=role_id auth/approle/role/ci/role-id)
SECRET_ID=$(cli write -f -field=secret_id auth/approle/role/ci/secret-id)
BODY="{\"role_id\":\"$ROLE_ID\",\"secret_id\":\"$SECRET_ID\"}"
curl -s --noproxy '*' -X POST -d "$BODY" "$ADDR/v1/auth/approle/login" | jq -c '.auth | {policies, lease_duration, token_type}'
curl -s --noproxy '*' -X POST -d "$BODY" "$ADDR/v1/auth/approle/login" | jq -c .
```

예상 출력:

<!-- lab: expect -->
```text
Success! Data written to: auth/approle/role/ci
{"policies":["default","team-a-read"],"lease_duration":1200,"token_type":"service"}
{"errors":["invalid role or secret ID"]}
```

두 번째 로그인은 400입니다. 운영에서는 배포 도구가 매번 새 `secret_id`를 발급해 넘기고, 07강의 Agent가 이것으로 로그인합니다.

### LAB 2-7. Entity: 로그인 방법이 달라도 같은 사람

```bash
EID=$(echo "$LOGIN" | jq -r .auth.entity_id)
api GET identity/entity/id/$EID | jq -c '.data | {name, aliases: [.aliases[] | {name, mount_type}]}'
```

예상 출력:

<!-- lab: expect -->
```text
{"name":"entity_78aac9a8.root","aliases":[{"name":"alice","mount_type":"userpass"}]}
```

alice가 첫 로그인할 때 entity가 자동 생성되고 `alice@userpass`가 alias로 붙었습니다. 나중에 같은 사람이 OIDC로도 로그인하게 하려면 OIDC alias를 이 entity에 추가하고, 정책은 entity나 group에 붙이면 로그인 방법과 무관하게 같은 권한을 받습니다. OpenBao는 이름 끝에 namespace(`.root`)가 붙고, Vault는 `entity_5728a7e4`처럼 붙지 않습니다.

### LAB 2-8. 제품 차이 확인: deny와 대소문자

```bash
cli kv put secret/team-a/ADMIN x=1 >/dev/null
T=$(cli token create -policy=team-a-read -format=json | jq -r .auth.client_token)
echo "team-a/ADMIN: $(API_TOKEN=$T code GET secret/data/team-a/ADMIN)"
```

예상 출력: OpenBao `team-a/ADMIN: 200`, Vault `team-a/ADMIN: 403`. 경로 자체는 두 제품 모두 대소문자를 구분하므로 `admin`과 `ADMIN`은 다른 비밀입니다. Vault 2.2.2는 deny 규칙만 대소문자를 무시해서 비슷한 이름으로 우회하는 것을 막습니다. OpenBao에서 같은 효과를 원하면 deny 경로를 대소문자별로 적거나, 비밀 이름 규칙을 소문자로 고정합니다.

### 정리

```bash
unset API_TOKEN CLI_TOKEN
lab_down
```

dev 서버는 메모리 저장이라 컨테이너를 지우면 정책·토큰·사용자가 모두 사라집니다.

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 기본은 전부 거부 | 정책에 빠진 경로는 403. `list`는 `read`와 별도 | 정책을 쓸 때 data/metadata, read/list를 표로 나눠 점검 |
| 권한 없음과 무효 토큰이 같은 403 | 403만 보고는 원인 구분 불가 | `auth/token/lookup-self`가 200인지 먼저 확인 |
| 자식 토큰은 부모 정책의 부분집합만 | `child policies must be subset of parent`(400) | 넓은 권한이 필요하면 별도 role·auth method로 발급 |
| 부모 폐기 시 자식도 폐기 | 관리자 토큰을 폐기했더니 그 토큰으로 만든 서비스 토큰이 전부 끊김 | 오래 쓰는 토큰은 로그인으로 받거나 `-orphan`/token role 사용 |
| Max TTL을 넘는 갱신 불가 | 오래 도는 작업이 중간에 403 | 만료 전에 다시 로그인하도록 코드 작성(Agent가 자동 처리) |
| batch 토큰은 갱신·자식 생성·accessor 폐기 불가 | 중간 회수가 어려움 | 짧은 TTL로만 발급 |
| root 토큰은 정책 검사를 건너뜀 | root로 테스트한 성공은 일반 사용자 권한의 증거가 아님 | 초기 설정 후 `cli token revoke`로 root 폐기, 필요할 때 `operator generate-root` |
| 정책 변경은 즉시 반영 | 이미 발급된 토큰에도 다음 요청부터 바로 적용 | 정책 변경 전 `sys/capabilities`로 영향 경로 확인 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 모든 요청이 403 | `api GET auth/token/lookup-self`가 200인가. 토큰 만료·폐기·오타 |
| 읽기는 되는데 목록이 403 | `secret/metadata/<경로>`에 `list` capability가 있는가 |
| 정책을 고쳤는데 그대로 거부 | 더 구체적인 경로 규칙이 덮고 있는지, 다른 정책의 `deny`가 있는지 (`sys/capabilities-self`) |
| `child policies must be subset of parent` | 요청한 정책이 부모 토큰 정책 목록에 있는가 |
| AppRole `invalid role or secret ID` | secret_id 사용 횟수·TTL 소진. 새 secret_id 발급 |
| 갱신이 `batch tokens cannot be renewed` | batch 토큰. 다시 로그인 |
| 갱신해도 TTL이 늘지 않음 | max TTL에 도달. `lookup-self`의 `expire_time` 확인 |

## 8. Vault와 OpenBao 차이

| 항목 | OpenBao 2.7.3 | Vault 2.2.2 |
| --- | --- | --- |
| 토큰 접두사 | `s.`(service), `b.`(batch) | `hvs.`(service), `hvb.`(batch) |
| entity 자동 이름 | `entity_xxxxxxxx.root` (namespace 표시) | `entity_xxxxxxxx` |
| deny 경로 대소문자 | 대소문자 구분. `team-a/admin`을 deny해도 `team-a/ADMIN`은 `team-a/*` read로 **200** (실측) | 2.2.2부터 deny는 대소문자 무시. 같은 요청이 **403** (실측) |
| identity template 정책 경로의 glob | 허용 | 2.0.1부터 template 경로 안의 `*`·`+`는 권한 거부 |
| 2인 승인(control group) | 2.7부터 정책에 `control_group` 스탠자 (오픈소스) | Enterprise 기능 |
| 기본 마운트 | `cubbyhole/ identity/ secret/ sys/` | 위에 더해 `agent-registry/` |
| Namespace(테넌트 분리) | 오픈소스 기능 | Enterprise 기능 |

나머지 LAB 출력(허용·거부 코드, 오류 문구, AppRole, 토큰 트리)은 두 제품이 같았습니다.

## 더 보기

- [OpenBao 정책](https://openbao.org/docs/concepts/policies/) · [Vault 정책](https://developer.hashicorp.com/vault/docs/concepts/policies)
- [OpenBao 토큰](https://openbao.org/docs/concepts/tokens/) · [Vault 토큰](https://developer.hashicorp.com/vault/docs/concepts/tokens)
- [AppRole auth method (OpenBao)](https://openbao.org/docs/auth/approle/)
- [Vault 2.x 릴리스 노트 (deny 대소문자 변경)](https://developer.hashicorp.com/vault/docs/updates/release-notes)

## 확인 문제

1. 정책에 `path "secret/data/app/*" { capabilities = ["read", "list"] }`만 있을 때 `cli kv list secret/app`이 403인 이유는?
2. 관리자 토큰 X로 서비스 토큰 10개를 만들었습니다. 관리자가 퇴사해서 X를 폐기하면 어떻게 되나요? 미리 막으려면?
3. 같은 403인데 "토큰이 무효"인지 "권한 부족"인지 구분하는 방법은?
4. `secret/metadata/+/db`는 `secret/metadata/team-a/db`와 `secret/metadata/team-a/x/db` 중 어디에 일치하나요?

<details><summary>답 보기</summary>

1. KV v2의 목록은 `secret/metadata/app/` 경로에서 처리됩니다. data 경로에 list를 줘도 소용없고 `secret/metadata/app/*`에 list가 필요합니다.
2. 10개 모두 함께 폐기됩니다(LAB 2-5의 C). 서비스 토큰은 로그인(AppRole 등)으로 받게 하거나 `-orphan`·token role로 발급해 관리자 토큰과 수명을 분리합니다.
3. 같은 토큰으로 `auth/token/lookup-self`를 호출합니다. 200이면 토큰은 유효하고 권한 부족, 403이면 토큰 자체가 무효입니다.
4. `team-a/db`만 일치합니다. `+`는 정확히 한 단계입니다.

</details>
