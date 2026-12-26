# 00. 개요와 첫 비밀 — Vault·OpenBao는 무엇이고, 요청은 어디를 지나가나

[코스 홈](../../README.md) · [다음: 01 Seal·Unseal →](01-seal-unseal.md)

앱에서 데이터베이스 비밀번호를 바꿔야 하는데 같은 값이 설정 파일 여러 곳에 들어 있다면 어떨까요? 하나라도 예전 값을 그대로 두면 그 파일을 읽는 앱은 다음 접속부터 실패할 수 있습니다. 어떤 앱이 그 값을 읽어 가는지도 알아두고 싶어집니다.

Vault와 OpenBao는 이런 값을 한곳에 보관하고, 요청한 쪽의 신원과 권한을 확인한 뒤 필요한 값을 돌려줍니다. 두 제품이 공통으로 지원하는 기능부터 살펴보려고 합니다. 하나를 골라 실습하고, 제품마다 달라지는 부분은 [제품 비교](../comparison.md)에서 확인할 수 있습니다.

첫 연습에서는 실제 비밀번호 대신 `world`라는 글자를 넣어 봅니다. 명령줄에서 `secret/hello`에 썼는데 앱처럼 HTTP로 읽을 때는 왜 주소가 `secret/data/hello`로 길어질까요? 값을 저장한 뒤 돌아오는 버전 번호가 힌트입니다.

[용어 사전](glossary.md) · [OpenBao 아키텍처](https://openbao.org/docs/internals/architecture/) · [Vault 아키텍처](https://developer.hashicorp.com/vault/docs/internals/architecture)

이 강의를 마치면:

- 서버 안의 부품(라우터, 토큰 저장소, 정책, 엔진, barrier, storage, seal)이 무슨 일을 하는지 그림으로 설명합니다.
- 요청 하나가 어떤 순서로 검사되는지 따라갑니다.
- 두 제품 중 하나로 dev 서버를 띄우고 CLI와 curl로 첫 비밀을 저장·조회합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Secret | 금고 안 서류 | DB 비밀번호, API 키처럼 허용된 사용자나 프로그램만 읽어야 하는 값입니다. |
| Path | 서랍 주소 | 이름을 통해 값이나 기능을 찾는 주소입니다. `secret/data/app` 같은 경로를 API에서 쓸 때는 `/v1/<경로>`로 요청합니다. |
| Secrets engine | 서랍장 종류 | 경로별로 기능을 제공하는 모듈입니다. KV는 값 보관, Database는 계정 발급, Transit은 암호화, PKI는 인증서 발급을 맡습니다. |
| Mount | 서랍장 설치 위치 | 엔진을 어느 경로에 붙였나. `secret/`에 KV v2가 붙어 있는 식 |
| Auth method | 신분 확인 창구 | userpass, AppRole, Kubernetes, JWT/OIDC 등. 통과하면 토큰을 줌 |
| Token | 출입증 | 모든 요청에 `X-Vault-Token` 헤더로 붙이는 문자열 |
| Policy | 출입 허가표 | "이 경로에서 read·list만" 같은 규칙. 토큰에 붙어 다님 |
| Barrier | 금고 벽 | storage에 쓰기 전에 모든 데이터를 암호화하는 층 |
| Storage backend | 금고가 놓인 창고 | 암호화된 데이터를 실제로 저장하는 곳. 운영은 Raft(내장) |
| Seal / Unseal | 금고 문 잠금 / 열기 | 서버가 막 켜지면 잠긴 상태(sealed). 열쇠 조각을 넣어야 열림 |
| Lease | 대여 기간 | 발급한 비밀의 유효 기간. 끝나면 자동 회수 |
| Audit device | CCTV | 모든 요청·응답을 기록하는 장치. 비밀 값은 HMAC으로 가려 기록 |

핵심은 **모든 것이 경로이고, 모든 요청은 토큰 → 정책 → 엔진 순서로 검사된다**는 점입니다.

## 2. 구조: 서버 안에는 무엇이 있나

**그림 0-1. 논리 구조: 서버 Core와 마운트**

```mermaid
flowchart TB
    C["클라이언트<br/>CLI · curl · SDK · Agent"] -->|"HTTPS /v1/..."| L["HTTP 리스너"]
    L --> CORE
    subgraph CORE["Core"]
        R["라우터<br/>경로 → 마운트"]
        TS["토큰 저장소"]
        P["정책 검사(ACL)"]
        A["Audit 장치"]
    end
    R --> AUTH["Auth method<br/>token/ userpass/ approle/ ..."]
    R --> ENG["Secrets engine<br/>secret/(KV) database/ transit/ pki/"]
    R --> SYS["sys/ (관리 API)"]
    AUTH --> B
    ENG --> B
    SYS --> B
    B["Barrier<br/>AES-256-GCM 암호화"] --> S[("Storage<br/>Raft · (dev) inmem")]
    SEAL["Seal<br/>Shamir 조각 · KMS"] -. "root key 해제" .-> B
```

**그림 0-2. 물리 구조: LAB의 dev 서버 컨테이너**

```mermaid
flowchart TB
    USER["호스트 셸<br/>lab_cli · curl"]
    subgraph HOST["LAB 호스트"]
        subgraph NET["docker 네트워크 seclab"]
            subgraph CT["컨테이너 seclab-openbao (또는 seclab-vault)"]
                SRV["서버 프로세스 (-dev)<br/>listen 0.0.0.0:8200"]
                MEM[("inmem 저장소<br/>컨테이너를 지우면 사라짐")]
            end
        end
        PORT["127.0.0.1:8200<br/>호스트에만 열림"]
    end
    USER -->|"HTTP, 토큰 lab-root"| PORT
    PORT -->|"포트 연결"| SRV
    SRV -->|"암호문 저장"| MEM
    classDef proc fill:#e3f2fd,stroke:#1565c0,color:#0d47a1
    classDef store fill:#fff3e0,stroke:#ef6c00,color:#e65100
    classDef ext fill:#fafafa,stroke:#9e9e9e,stroke-dasharray:4 3,color:#424242
    class SRV proc
    class MEM store
    class USER ext
```

| 부품 | 하는 일 | LAB에서 보는 곳 |
| --- | --- | --- |
| HTTP 리스너 | `/v1/...` API 수신. CLI도 결국 이 API를 부름 | `listener "tcp"` 설정, dev는 `0.0.0.0:8200` |
| 라우터 | 경로 앞부분을 보고 어느 마운트로 보낼지 결정 | `sys/mounts`, `sys/auth` 목록 |
| 토큰 저장소 | 토큰 발급·조회·폐기, 부모-자식 관계, TTL | `auth/token/lookup-self` |
| 정책(ACL) | 토큰에 붙은 정책으로 경로·동작 허용 여부 판단 | `sys/policies/acl`, [02강](02-auth-policy-token.md) |
| Auth method | 신분 증명을 받아 토큰을 만들어 줌 | `auth/userpass/`, `auth/approle/` |
| Secrets engine | 비밀 저장·생성·암호화 | `secret/`, `database/`, `transit/`, `pki/` |
| Audit 장치 | 요청·응답 기록. 기록 실패 시 요청 자체를 막음 | [07강](07-audit-agent.md) |
| Barrier | storage로 나가는 모든 데이터를 암호화 | storage에는 암호문만 있음 |
| Storage | 암호문 저장. Raft는 여러 노드가 복제 | [08강](08-raft-ha-snapshot.md) |
| Seal | barrier를 여는 열쇠(root key)를 보호 | [01강](01-seal-unseal.md) |

`sys/`는 서버 관리용 경로(정책, 마운트, seal, raft 등), `cubbyhole/`은 토큰마다 따로 있는 개인 서랍, `identity/`는 사람·프로그램을 하나의 entity로 묶는 저장소입니다. 세 경로는 항상 기본으로 붙어 있습니다.

## 3. 동작 흐름: 요청 하나가 처리되는 순서

**그림 0-3a. 동작 흐름: 요청과 권한 확인 후 감사 기록**

```mermaid
sequenceDiagram
    autonumber
    participant U as 클라이언트
    participant H as HTTP 리스너
    participant C as Core (라우터·토큰·ACL)
    participant A as Audit 장치
    U->>H: GET /v1/secret/data/hello (X-Vault-Token)
    H->>C: 요청 전달
    C->>C: sealed인가? (그렇다면 503)
    C->>C: 토큰 조회 · 만료 확인 (없거나 틀리면 403)
    C->>C: 정책: secret/data/hello에 read 허용? (아니면 403)
    C->>A: 요청 기록 (실패하면 요청 중단)
```

검사를 통과한 요청만 해당 경로를 맡은 엔진으로 넘어갑니다.

**그림 0-3b. 동작 흐름: 저장된 값을 읽어 응답하기**

```mermaid
sequenceDiagram
    autonumber
    participant U as 클라이언트
    participant C as Core (라우터·토큰·ACL)
    participant A as Audit 장치
    participant E as KV 엔진 (secret/)
    participant B as Barrier
    participant S as Storage
    C->>E: 라우터가 secret/ 마운트로 전달
    E->>B: 저장된 값 읽기
    B->>S: 암호문 읽기
    S-->>B: 암호문
    B-->>E: 복호화된 값
    E-->>C: 응답 데이터
    C->>A: 응답 기록 (값은 HMAC)
    C-->>U: 200 + JSON
```

응답 코드로 어디서 막혔는지 바로 알 수 있습니다.

| 코드 | 뜻 | 어느 단계 |
| --- | --- | --- |
| 200 / 204 | 성공 (204는 본문 없음) | 끝까지 통과 |
| 400 | 요청 형식이 틀림 (CAS 충돌, 필수 값 누락 등) | 엔진 |
| 403 | 토큰이 없음·틀림·만료, 또는 정책에서 거부 | 3, 4단계 |
| 404 | 그 경로에 값이 없음 | 엔진 |
| 503 | sealed 상태 | 3단계 |

Vault·OpenBao는 토큰이 틀려도 401이 아니라 **403**을 돌려줍니다. 토큰 문제인지 정책 문제인지는 [02강](02-auth-policy-token.md)의 `auth/token/lookup-self`로 가립니다.

## 4. 기능 한눈에

| 하고 싶은 일 | 기능 | 강의 |
| --- | --- | --- |
| 서버를 안전하게 켜고 끄기 | init, unseal, seal, auto-unseal | [01](01-seal-unseal.md) |
| 사람·앱의 로그인과 권한 | userpass, AppRole, 정책, 토큰 | [02](02-auth-policy-token.md) |
| 정적인 비밀 보관 (버전 관리) | KV v2 | [03](03-kv-v2.md) |
| 쓸 때마다 새 DB 계정 발급·자동 회수 | Database 엔진, lease | [04](04-leases-dynamic-db.md) |
| 키를 넘기지 않고 암호화·서명 | Transit | [05](05-transit.md) |
| 내부 인증서 발급소 | PKI | [06](06-pki.md) |
| 접근 기록, 앱에 비밀 파일 전달 | Audit 장치, Agent | [07](07-audit-agent.md) |
| 여러 대로 운영·백업·복구 | Raft, HA, snapshot | [08](08-raft-ha-snapshot.md) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　비밀을 읽는 경로와 주체 → 허용·거절 상태와 비밀의 버전

1. **Skydive에 요청** “이 실습에서 ‘비밀을 읽는 경로와 주체’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 0-1. 제품을 고르고 dev 서버 띄우기’입니다.
3. **결과 확인** **허용·거절 상태와 비밀의 버전**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 서버를 재부팅했더니 모든 요청이 503입니다. 위 동작 흐름의 몇 번째 단계에서 막힌 것이고, 무엇을 해야 하나요?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 2 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비물: Docker가 되는 Linux (Ubuntu·Amazon Linux, Windows는 WSL2 Ubuntu), `curl`, `jq`. 모든 명령은 저장소 루트에서 실행합니다.

<!-- lab: skip reason="패키지 설치(배포판마다 다름)" -->
```bash
sudo apt-get install -y jq curl     # Ubuntu
# sudo dnf install -y jq            # Amazon Linux 2023
docker version --format '{{.Server.Version}}'
```

### LAB 0-1. 제품을 고르고 dev 서버 띄우기

[env.sh](../labs/env.sh)는 제품 이름 하나로 이미지·CLI 이름을 정하고, 짧은 함수(`lab_up`, `cli`, `api`, `code`, `lab_down`)를 만들어 줍니다. 이후 모든 강의가 이 파일을 씁니다.

```bash
export PRODUCT=openbao     # 또는 vault
source secrets-management/shared/labs/env.sh
lab_up
```

예상 출력:

<!-- lab: expect -->
```text
openbao 준비 완료: http://127.0.0.1:8200 (2.7.3)
```

Vault를 골랐다면 `vault 준비 완료: http://127.0.0.1:8200 (2.2.2)`가 나옵니다. 두 제품을 동시에 띄우려면 두 번째 터미널에서 `LAB_PORT=8210`을 먼저 export합니다.

dev 모드는 **연습용**입니다. 메모리에만 저장하고, 시작할 때 자동으로 init·unseal하며, root 토큰을 `lab-root`로 고정합니다. 실제 서버를 켜는 과정은 [01강](01-seal-unseal.md)에서 합니다.

```bash
cli status
```

예상 출력:

<!-- lab: expect -->
```text
Key             Value
---             -----
Seal Type       shamir
Initialized     true
Sealed          false
Total Shares    1
Threshold       1
Version         2.7.3
Commit Date     2026-11-19T20:06:41Z
Storage Type    inmem
Cluster Name    vault-cluster-34d78f0d
Cluster ID      d3dafea4-258e-a118-e4b4-aa77a955f773
HA Enabled      false
```

### LAB 0-2. 어떤 서랍장이 붙어 있나

```bash
api GET sys/mounts | jq -r '.data | to_entries[] | "\(.key) \(.value.type)"'
api GET sys/auth   | jq -r '.data | keys[]'
```

| 경로 | OpenBao 2.7.3 | Vault 2.2.2 |
| --- | --- | --- |
| `cubbyhole/` | cubbyhole | cubbyhole |
| `identity/` | identity | identity |
| `secret/` | kv (dev 모드라 KV v2가 자동으로 붙음) | kv |
| `sys/` | system | system |
| `agent-registry/` | 없음 | agent_registry (Vault 2.x 신규) |
| auth `token/` | 있음 | 있음 |

### LAB 0-3. 첫 비밀: CLI로 쓰고 curl로 읽기

```bash
cli kv put secret/hello msg=world
api GET secret/data/hello | jq '.data.data'
```

예상 출력:

<!-- lab: expect -->
```text
== Secret Path ==
secret/data/hello

======= Metadata =======
Key                Value
---                -----
created_time       2026-12-06T08:30:53.516889787Z
custom_metadata    <nil>
deletion_time      n/a
destroyed          false
version            1
{
  "msg": "world"
}
```

CLI에서는 `secret/hello`라고 썼는데 API 경로는 `secret/data/hello`입니다. KV v2는 값을 `data/` 아래, 버전 정보를 `metadata/` 아래에 두고, CLI가 그 차이를 숨겨 줍니다. 자세한 내용은 [03강](03-kv-v2.md)에서 봅니다.

env.sh 없이 순수 curl로 보내면 이렇게 됩니다. CLI·SDK도 내부에서 똑같은 요청을 보냅니다.

```bash
curl -s --noproxy '*' -H "X-Vault-Token: lab-root" \
  http://127.0.0.1:8200/v1/secret/data/hello | jq '.data.data.msg'
```

예상 출력:

<!-- lab: expect -->
```text
"world"
```

OpenBao도 헤더 이름은 `X-Vault-Token`을 그대로 씁니다. 기존 Vault 클라이언트가 고치지 않고 동작하게 하려는 선택입니다.

### LAB 0-4. 응답 코드로 막힌 단계 찾기

```bash
code GET secret/data/hello                    # 정상 토큰
API_TOKEN=wrong code GET secret/data/hello    # 틀린 토큰
code GET secret/data/nothing                  # 없는 경로
curl -s --noproxy '*' "$ADDR/v1/secret/data/hello" | jq -c .   # 토큰 없음
api GET auth/token/lookup-self | jq -c '.data | {display_name, policies, ttl}'
```

예상 출력 (두 제품 동일):

<!-- lab: expect -->
```text
200
403
404
{"errors":["permission denied"]}
{"display_name":"token","policies":["root"],"ttl":0}
```

root 토큰은 `ttl: 0`(만료 없음)이고 `root` 정책 하나로 모든 경로를 허용합니다. 그래서 운영에서는 첫 설정이 끝나면 root 토큰을 폐기하고, 사람·앱마다 좁은 정책의 토큰을 씁니다.

### LAB 0-5. dev 서버는 재시작하면 비어 있다

```bash
docker restart "$LAB_NAME" >/dev/null; sleep 4
code GET secret/data/hello
```

예상 출력:

<!-- lab: expect -->
```text
404
```

inmem storage라서 재시작하면 데이터가 모두 사라집니다. root 토큰 `lab-root`는 dev 모드가 매번 다시 만들기 때문에 여전히 동작합니다.

### 정리

```bash
lab_down
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| dev 모드는 메모리 저장·자동 unseal·TLS 없음 | 재시작하면 데이터 소실, 통신 평문 | 연습만. 운영은 Raft storage + TLS + seal 절차 ([01](01-seal-unseal.md), [08](08-raft-ha-snapshot.md)) |
| sealed 상태에서는 거의 모든 API가 503 | 재부팅 후 아무도 unseal하지 않으면 전체 서비스 중단 | auto-unseal(KMS) 또는 unseal 담당자·절차 준비 |
| 금고가 멈추면 비밀을 새로 못 받음 | 이미 받아 둔 비밀로 동작하는 앱은 계속 돎. 새 배포·재시작은 실패 | Raft 3대 이상, Agent 캐시, 앱의 재시도 |
| root 토큰은 모든 권한 | 유출 시 전체 장악 | 초기 설정 뒤 폐기, 필요할 때 `operator generate-root`로 재발급 |
| barrier는 저장된 데이터만 보호 | 실행 중인 서버 메모리·root 권한 호스트는 보호하지 못함 | 서버 호스트 접근 제한, 관리자·키 보관자 분리 |
| 경로는 대소문자를 구분 | `secret/App`과 `secret/app`은 다른 비밀 | 경로 이름 규칙을 정함 (소문자·하이픈) |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `lab_up`이 30초 뒤 실패 | `docker logs $LAB_NAME`. 포트 충돌이면 `LAB_PORT=8210`으로 다시 |
| `port is already allocated` | 다른 제품 컨테이너가 8200을 쓰는 중. `docker ps`, `lab_down` 후 재시도 |
| 모든 요청이 403 | 토큰 값(`echo $TOKEN`), `api GET auth/token/lookup-self` |
| 모든 요청이 503 | `cli status`의 `Sealed true` 여부 → [01강](01-seal-unseal.md) |
| `secret/hello`를 curl로 부르면 404 | KV v2는 API 경로에 `data/`가 들어감: `secret/data/hello` |
| curl이 프록시로 나가서 실패 | 회사·클라우드 프록시 환경이면 `--noproxy '*'` (env.sh 함수에는 이미 포함) |

## 8. Vault와 OpenBao 차이

| 항목 | OpenBao 2.7.3 | Vault 2.2.2 |
| --- | --- | --- |
| 라이선스 | MPL 2.0 (Linux Foundation OpenSSF 산하) | BSL 1.1 (HashiCorp, IBM) |
| CLI·환경 변수 | `bao`, `BAO_ADDR`, `BAO_TOKEN` | `vault`, `VAULT_ADDR`, `VAULT_TOKEN` |
| Docker 이미지 | `openbao/openbao:2.7.3` | `hashicorp/vault:2.2.2` |
| API 경로·헤더 | `/v1/...`, `X-Vault-Token` | 같음 |
| 기본 마운트 | 4개 | 4개 + `agent-registry/` |
| 토큰 접두사 | `s.` (서비스), `b.` (batch) | `hvs.`, `hvb.` |

제품 선택 기준과 전체 차이는 [제품 비교](../comparison.md), 제품별 설치·고유 기능은 [OpenBao](../../openbao/README.md) · [Vault](../../vault/README.md) 페이지에 있습니다.

## 더 보기

- [OpenBao dev 서버](https://openbao.org/docs/concepts/dev-server/) · [Vault dev 서버](https://developer.hashicorp.com/vault/docs/concepts/dev-server)
- [OpenBao 아키텍처](https://openbao.org/docs/internals/architecture/) · [Vault 아키텍처](https://developer.hashicorp.com/vault/docs/internals/architecture)
- [Vault HTTP API 개요](https://developer.hashicorp.com/vault/api-docs)

## 확인 문제

1. 서버를 재부팅했더니 모든 요청이 503입니다. 위 동작 흐름의 몇 번째 단계에서 막힌 것이고, 무엇을 해야 하나요?
2. storage(디스크)를 통째로 훔쳐 간 사람이 비밀을 읽을 수 있을까요? 실행 중인 서버의 root 권한을 가진 사람은요?
3. 틀린 토큰과 권한 없는 경로가 모두 403이라면, 둘을 어떻게 구분하나요?

<details><summary>답 보기</summary>

1. 3단계(sealed 확인)입니다. unseal 조각을 넣거나 auto-unseal이 동작하는지 확인합니다.
2. storage만으로는 읽을 수 없습니다. barrier가 암호화해 두었고, 그 열쇠는 seal이 보호합니다. 하지만 unseal된 서버의 메모리에는 열쇠가 있으므로, 실행 중인 호스트의 root 권한자는 읽을 수 있습니다. 그래서 서버 호스트 접근 자체를 막아야 합니다.
3. 같은 토큰으로 `auth/token/lookup-self`를 부릅니다. 이것도 403이면 토큰 문제, 200이면 정책 문제입니다. 정책 문제라면 `sys/capabilities-self`로 그 경로에 허용된 동작을 확인합니다([02강](02-auth-policy-token.md)).

</details>
