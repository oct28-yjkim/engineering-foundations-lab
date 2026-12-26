# 07. 감사 로그·Agent 딥다이브: 누가 무엇을 읽었는지 남기고, 앱은 비밀을 파일로 받기

[← 06 PKI](06-pki.md) · [코스 홈](../../README.md) · [다음: 08 Raft·HA·스냅샷 →](08-raft-ha-snapshot.md)

[용어 사전](glossary.md) · [OpenBao audit 문서](https://openbao.org/docs/audit/) · [Vault Agent 문서](https://developer.hashicorp.com/vault/docs/agent-and-proxy/agent)

앱이 비밀번호를 읽어 간 시각은 기록하되 비밀번호 자체는 로그에 남기지 않아야 합니다. **Agent**가 앱을 대신해 로그인하고 비밀 값을 파일에 쓰는 동안 **Audit device**는 요청과 응답을 기록합니다. 비밀 값이 로그에서 어떻게 표시되는지 확인합니다.

이 강의를 마치면:

- 감사 로그 한 줄에서 경로·동작·결과를 읽고, HMAC 값을 원래 값과 대조합니다.
- 감사 로그를 쓸 수 없으면 서버가 요청을 거절한다는 것을 직접 확인합니다.
- Agent로 AppRole 자동 로그인과 템플릿 파일 렌더링을 띄우고, 비밀이 바뀌면 파일이 다시 써지는 것을 봅니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Audit device | 블랙박스 | 요청과 응답을 한 줄씩 JSON으로 기록합니다. `file`, `socket`, `syslog` 등으로 보낼 수 있습니다. |
| HMAC 처리 | 지문만 남기기 | 비밀 값이나 토큰을 서버가 보관하는 키로 해시합니다. 로그에는 원문 대신 `hmac-sha256:…` 형태로 남습니다. |
| `sys/audit-hash` | 지문 대조기 | "이 값의 지문이 로그의 그 지문과 같은가?" 확인 |
| 요청/응답 쌍 | 들어올 때·나갈 때 기록 | 요청마다 `type:"request"`와 `type:"response"` 두 줄 |
| Agent | 비서 | 앱을 대신해 로그인하고 토큰을 갱신하며, 비밀 값을 읽어 앱이 사용할 파일에 쓰는 프로그램입니다. |
| Auto-auth | 비서의 자동 출근 카드 | Agent가 AppRole·Kubernetes 등으로 스스로 로그인하고 토큰을 갱신 |
| Sink | 토큰 보관함 | Agent가 받은 토큰을 써 두는 파일 |
| Template | 서식 | `{{ with secret "…" }}` 문법으로 비밀을 설정 파일 모양으로 출력 |
| Proxy | 대리 창구 | 앱의 API 요청을 받아 자기 토큰을 붙여 서버로 전달(캐시 포함). 앱 코드를 바꾸지 않고 연결 |

핵심 두 가지입니다. **감사 로그는 "기록 못 하면 처리도 안 한다"**가 기본 규칙이고, **앱은 토큰을 직접 다루지 않고 Agent가 만든 파일만 읽게** 하는 것이 일반적인 배치입니다.

**그림 7-1. 물리 구조: 앱 서버의 Agent와 서버의 audit 파일**

```mermaid
flowchart LR
    subgraph Host["앱 서버(또는 파드)"]
        APP["앱"] -- "파일 읽기" --> F["/lab/out/app.env"]
        AG["Agent"] -- "렌더링" --> F
        AG -- "토큰 저장" --> SK["sink 파일"]
    end
    AG -- "AppRole 로그인·비밀 조회" --> S["OpenBao / Vault 서버"]
    S -- "모든 요청·응답" --> AU["Audit device (file)"]
    AU --> L["/tmp/audit.log (HMAC 처리)"]
```

**그림 7-2. 논리 구조: Agent 설정 블록과 audit 기록**

```mermaid
flowchart LR
    AA["auto_auth<br/>method approle"] -->|"토큰"| SINK["sink<br/>토큰 파일"]
    AA -->|"토큰 사용"| TPL["template<br/>source → destination"]
    TPL -->|"렌더링"| OUT["app.env"]
    AA -.->|"만료 전 갱신"| AA2["토큰 갱신"]
    REQ["모든 요청·응답"] -->|"기록"| AUD["audit device file"]
    AUD -->|"비밀 값은 HMAC"| ENTRY["로그 한 줄 JSON"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class AA2 ctrl
```

## 2. 구조

| 구성 | 하는 일 | 확인 |
| --- | --- | --- |
| Audit broker (core 안) | 요청이 처리되기 **전에** request를, 응답을 보내기 **전에** response를 모든 audit device에 기록 | `cli audit list -detailed` |
| Audit device `file` | 파일에 JSON Lines로 추가. `SIGHUP`을 받으면 파일을 다시 염(로그 회전용) | 컨테이너 안 `/tmp/audit.log` |
| HMAC 키 | audit device마다 별도. 같은 값이라도 장치가 다르면 HMAC이 다름 | `POST sys/audit-hash/<장치>` |
| Agent auto-auth | 로그인 → 토큰 sink 기록 → 만료 전 갱신·재로그인 | Agent 로그 `authentication successful` |
| Agent template | 비밀을 조회해 파일 생성. KV 같은 정적 비밀은 정해진 주기로 다시 조회 | `template_config.static_secret_render_interval` |
| Proxy | 앱 → Proxy → 서버. 토큰 자동 첨부·응답 캐시 | `proxy -config=…` (이 강의는 개념만) |

감사 로그 한 줄에서 볼 칸은 다음과 같습니다.

| JSON 경로 | 뜻 |
| --- | --- |
| `.type` | `request` 또는 `response` |
| `.time` | 기록 시각(UTC) |
| `.auth.display_name`, `.auth.policies` | 누가, 어떤 정책으로 |
| `.auth.client_token`, `.auth.accessor` | 토큰(HMAC 처리) |
| `.request.path`, `.request.operation` | 어느 경로에 무엇을(read, update, list…) |
| `.request.remote_address` | 클라이언트 IP |
| `.response.data` | 응답 본문(값은 HMAC 처리) |
| `.error` | 실패 사유(예: `permission denied`) |

## 3. 동작 흐름

**그림 7-3a. 동작 흐름: 로그인 요청 기록과 토큰 저장**

```mermaid
sequenceDiagram
    autonumber
    participant AG as Agent
    participant S as 서버 core
    participant AU as Audit device
    AG->>S: POST auth/approle/login (role_id, secret_id)
    S->>AU: request 기록 (secret_id는 HMAC)
    alt 기록 실패 (모든 audit device 실패)
        S-->>AG: 500 internal error (처리 안 함)
    end
    S-->>AU: response 기록 (client_token은 HMAC)
    S-->>AG: 토큰 (TTL 10m)
    AG->>AG: sink 파일에 토큰 저장
```

에이전트는 저장한 토큰을 사용해 앱이 읽을 파일을 만듭니다.

**그림 7-3b. 동작 흐름: 비밀 값 조회와 변경된 파일 갱신**

```mermaid
sequenceDiagram
    autonumber
    participant AG as Agent
    participant KV as secret/
    participant F as 렌더링 파일
    AG->>KV: GET secret/data/app/db
    KV-->>AG: {user, pass}
    AG->>F: 템플릿 렌더링 → app.env
    loop 5초마다(static_secret_render_interval)
        AG->>KV: 다시 조회
        KV-->>AG: 값이 바뀌었으면
        AG->>F: 파일 다시 쓰기
    end
```

## 4. 기능 한눈에

| 기능 | 명령·설정 |
| --- | --- |
| audit device 목록 | `cli audit list -detailed` |
| audit device 켜기 (Vault) | `cli audit enable file file_path=/tmp/audit.log` |
| audit device 켜기 (OpenBao) | 서버 설정 파일의 `audit "file" "<이름>" { options { file_path = … } }` |
| HMAC 대조 | `api POST sys/audit-hash/file '{"input":"값"}'` |
| 로그 파일 다시 열기 | 서버 프로세스에 `SIGHUP` |
| Agent 실행 | `<cli> agent -config=agent.hcl` |
| Agent 자동 로그인 | `auto_auth { method "approle" {…} sink "file" {…} }` |
| 비밀을 파일로 | `template { destination = …  contents = … }` |
| Proxy 실행 | `<cli> proxy -config=proxy.hcl` (`api_proxy { use_auto_auth_token = true }`) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　요청이 발생한 시각 → 감사 기록의 작업 경로와 처리 결과

1. **Skydive에 요청** “이 실습에서 ‘요청이 발생한 시각’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 컨테이너와 접속 대상을 확인하세요. 본문에 지정된 터미널이나 세션별로 명령을 한 묶음씩 실행하고 결과를 나눠 적으세요. 첫 실습은 ‘LAB 7-1. audit device가 켜진 서버 띄우기’입니다.
3. **결과 확인** **감사 기록의 작업 경로와 처리 결과**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 자동 대조가 없는 단계는 직접 관찰한 값을 따로 남기세요.

**마무리 질문** 감사 로그 디스크가 가득 찼습니다. 이미 받은 토큰을 가진 앱의 비밀 조회는 어떻게 되나요? 로드 밸런서 헬스체크는요?

실행기 계획 · 출력 대조 6 / 실행 후 직접 확인 3 / 기본 제외 1 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

저장소 루트에서 진행합니다. 이 강의는 audit 설정 파일을 서버에 넣어야 해서 `lab_up` 대신 아래 `lab_up_audit` 함수로 서버를 띄웁니다.

### LAB 7-1. audit device가 켜진 서버 띄우기

OpenBao는 API로 audit device를 켤 수 없고 설정 파일로만 켭니다(8절). 두 제품에서 같은 결과가 나오도록 함수 안에서 나눠 처리합니다.

```bash
export PRODUCT=openbao   # 또는 vault
source secrets-management/shared/labs/env.sh

W=/tmp/seclab07; rm -rf $W; mkdir -p $W/out; chmod 777 $W $W/out
cat > $W/audit.hcl <<'EOF'
audit "file" "file" {
  options {
    file_path = "/tmp/audit.log"
  }
}
EOF

lab_up_audit() {
  lab_net; docker rm -f "$LAB_NAME" >/dev/null 2>&1
  local cfg=""; [ "$PRODUCT" = openbao ] && cfg="-config=/lab/audit.hcl"
  docker run -d --name "$LAB_NAME" --network "$LAB_NET" -v "$W:/lab:ro" \
    -p "127.0.0.1:${LAB_PORT}:8200" "$IMAGE" \
    server -dev -dev-root-token-id="$TOKEN" -dev-listen-address=0.0.0.0:8200 $cfg >/dev/null
  until [ "$(code GET sys/health)" = 200 ]; do sleep 1; done
  [ "$PRODUCT" = vault ] && cli audit enable file file_path=/tmp/audit.log
  cli audit list -detailed
}
lab_up_audit
```

예상 출력 (Vault는 맨 위에 `Success! Enabled the file audit device at: file/`가 한 줄 더):

<!-- lab: expect -->
```text
Path     Type    Description    Replication    Options
----     ----    -----------    -----------    -------
file/    file    n/a            replicated     file_path=/tmp/audit.log
```

### LAB 7-2. 감사 로그 한 줄 읽기

```bash
cli kv put secret/app/db user=app pass=s3cr3t >/dev/null
cli kv get -field=pass secret/app/db; echo
docker exec $LAB_NAME tail -n 1 /tmp/audit.log | jq '{type, path: .request.path, op: .request.operation,
  client_token: .auth.client_token, pass: .response.data.data.pass, user: .response.data.data.user}'
```

예상 출력 (해시 값은 실행마다 다름):

<!-- lab: expect -->
```text
s3cr3t
{
  "type": "response",
  "path": "secret/data/app/db",
  "op": "read",
  "client_token": "hmac-sha256:3629fa5c522cd5b71d27226f6bf79f3776b7bbc0c8942099a547ec03ad3e9548",
  "pass": "hmac-sha256:2e45f174d4e38df9e453f83d45d7f79494f981707f10a2c925bd793da68479b7",
  "user": "hmac-sha256:e798497eeb78ce66d271bfb92d05fcb345b847eb8eba3fbe1a363b4af4e8f4fd"
}
```

CLI는 `s3cr3t`를 받았지만 로그에는 지문만 남았습니다. 토큰도 HMAC 처리되어 로그를 훔쳐도 재사용할 수 없습니다.

### LAB 7-3. HMAC을 원래 값과 대조하기

"이 로그 줄에서 읽힌 값이 정말 s3cr3t였나?"를 확인할 때 씁니다.

```bash
H=$(docker exec $LAB_NAME tail -n 1 /tmp/audit.log | jq -r .response.data.data.pass)
echo "로그   $H"
echo "대조   $(api POST sys/audit-hash/file '{"input":"s3cr3t"}' | jq -r .data.hash)"
```

예상 출력: 두 줄의 `hmac-sha256:…` 값이 같습니다. 다른 문자열을 넣으면 값이 달라집니다.

### LAB 7-4. 실패한 요청도 남는다

```bash
API_TOKEN=bogus code GET secret/data/app/db
docker exec $LAB_NAME tail -n 1 /tmp/audit.log | jq -c '{type, path: .request.path, error}'
docker exec $LAB_NAME sh -c 'wc -l < /tmp/audit.log'
```

예상 출력:

<!-- lab: expect -->
```text
403
{"type":"response","path":"secret/data/app/db","error":"1 error occurred:\n\t* permission denied\n\n"}
21
```

Vault는 오류 문구가 `"2 errors occurred:\n\t* permission denied\n\t* invalid token\n\n"`로 더 자세합니다. 줄 수는 지금까지의 요청·응답 수에 따라 다릅니다(실측 OpenBao 21, Vault 16).

### LAB 7-5. Agent: 자동 로그인 + 비밀을 파일로

앱용 정책과 AppRole을 만들고 `role_id`·`secret_id`를 Agent가 읽을 파일로 둡니다.

```bash
printf 'path "secret/data/app/*" { capabilities = ["read"] }\n' | cli policy write app-read -
cli auth enable approle >/dev/null
cli write auth/approle/role/web token_policies=app-read token_ttl=10m >/dev/null
cli read -field=role_id auth/approle/role/web/role-id > $W/role_id
cli write -f -field=secret_id auth/approle/role/web/secret-id > $W/secret_id

cat > $W/agent.hcl <<EOF
pid_file = "/tmp/agent.pid"
vault {
  address = "http://$LAB_NAME:8200"
}
auto_auth {
  method "approle" {
    config = {
      role_id_file_path                   = "/lab/role_id"
      secret_id_file_path                 = "/lab/secret_id"
      remove_secret_id_file_after_reading = false
    }
  }
  sink "file" {
    config = { path = "/lab/out/agent-token" }
  }
}
template_config {
  static_secret_render_interval = "5s"
}
template {
  destination = "/lab/out/app.env"
  contents    = <<T
{{ with secret "secret/data/app/db" }}DB_USER={{ .Data.data.user }}
DB_PASS={{ .Data.data.pass }}{{ end }}
T
}
EOF
```

`vault { address = … }` 블록 이름은 OpenBao에서도 같습니다. 같은 이미지로 Agent 컨테이너를 띄웁니다.

```bash
docker rm -f $LAB_NAME-agent >/dev/null 2>&1
docker run -d --name $LAB_NAME-agent --network $LAB_NET -v $W:/lab $IMAGE agent -config=/lab/agent.hcl >/dev/null
sleep 5
cat $W/out/app.env
```

예상 출력:

<!-- lab: expect -->
```text
DB_USER=app
DB_PASS=s3cr3t
```

비밀을 바꾸고 7초 기다립니다.

```bash
cli kv put secret/app/db user=app pass=n3w-pass >/dev/null
sleep 7
cat $W/out/app.env
docker logs $LAB_NAME-agent 2>&1 | grep -E "authentic|rendered" | cut -c1-120
docker exec $LAB_NAME grep -c 'auth/approle/login' /tmp/audit.log
```

예상 출력:

<!-- lab: expect -->
```text
DB_USER=app
DB_PASS=n3w-pass
2026-12-06T08:33:02.402Z [INFO]  agent.auth.handler: authenticating
2026-12-06T08:33:02.405Z [INFO]  agent.auth.handler: authentication successful, sending token to sinks
2026-12-06T08:33:02.411Z [INFO]  agent: (runner) rendered "(dynamic)" => "/lab/out/app.env"
2026-12-06T08:33:11.592Z [INFO]  agent: (runner) rendered "(dynamic)" => "/lab/out/app.env"
2
```

앱은 파일만 읽고, 로그인·갱신·재조회는 Agent가 했습니다. 감사 로그에는 Agent 로그인이 request·response 2줄로 남았습니다. 앱이 파일 변경을 알아차려야 하므로 운영에서는 `template { exec { command = … } }`로 앱 재시작·리로드를 연결합니다.

### LAB 7-6. 감사 로그를 못 쓰면 서버가 멈춘다

모든 audit device가 기록에 실패하면 서버는 요청을 처리하지 않고 500을 돌려줍니다. "기록 없는 비밀 조회"를 허용하지 않기 위해서입니다. 제품마다 실패를 만드는 방법이 달라 둘로 나눕니다.

OpenBao: 로그 파일 자리에 디렉터리를 만들고 `SIGHUP`으로 파일을 다시 열게 합니다.

```bash
docker exec $LAB_NAME sh -c 'rm /tmp/audit.log && mkdir /tmp/audit.log && kill -HUP $(pidof bao)'; sleep 2
echo "실패 중: $(code GET secret/data/app/db) / health: $(code GET sys/health)"
api GET secret/data/app/db | jq -c .
docker exec $LAB_NAME sh -c 'rmdir /tmp/audit.log && kill -HUP $(pidof bao)'; sleep 2
echo "복구 후: $(code GET secret/data/app/db)"
```

예상 출력:

<!-- lab: expect -->
```text
실패 중: 500 / health: 200
{"errors":["internal error"]}
복구 후: 200
```

Vault: dev 모드 서버에 `SIGHUP`을 보내면 2.2.2에서 프로세스가 종료되므로(실측), 파일 장치를 끄고 TCP socket 장치 하나만 남긴 뒤 수신 측을 멈춥니다.

<!-- lab: skip reason="Vault 전용 절차(러너는 OpenBao로 실행)" -->
```bash
docker exec -d $LAB_NAME sh -c 'nc -lk -p 9090 > /dev/null'; sleep 1
cli audit enable socket address=127.0.0.1:9090 socket_type=tcp
cli audit disable file
docker exec $LAB_NAME pkill nc; sleep 1
echo "실패 중: $(code GET secret/data/app/db) / health: $(code GET sys/health)"
api GET secret/data/app/db | jq -c .
docker exec -d $LAB_NAME sh -c 'nc -lk -p 9090 > /dev/null'; sleep 1
echo "복구 후: $(code GET secret/data/app/db)"
```

Vault에서도 결과는 같고, 위에 `Success! Enabled the socket audit device at: socket/`, `Success! Disabled audit device (if it was enabled) at: file/` 두 줄이 먼저 나옵니다.

`sys/health`는 200이라서 헬스체크만 보는 모니터링은 이 장애를 놓칩니다. 운영에서는 audit device를 **두 개 이상**(예: 파일 + socket) 켜 두면 하나가 실패해도 다른 하나에 기록되므로 요청이 계속 처리됩니다.

### 정리

```bash
docker rm -f $LAB_NAME-agent >/dev/null 2>&1
lab_down
rm -rf $W
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 모든 audit device가 실패하면 요청 거절 | 디스크가 차거나 로그 수집기가 멈추면 전체 서비스가 500. health는 200 | audit device 2개 이상, 디스크 사용량 경보, 로그 회전 후 `SIGHUP` |
| 감사 로그는 크다 | 요청마다 2줄. 트래픽 많은 클러스터는 하루 수 GB | 로그 회전·압축·수집 파이프라인, 보존 기간 정의 |
| HMAC은 되돌릴 수 없음 | 로그만 보고 어떤 값이 읽혔는지 알 수 없음 | 조사할 때 후보 값을 `sys/audit-hash`로 대조. 필요한 필드만 `hmac_accessor=false` 등으로 조정 |
| `log_raw=true`는 비밀 원문 기록 | 로그가 곧 비밀 저장소가 됨 | 디버깅 외 금지 |
| OpenBao는 API로 audit device 생성 불가 | `cannot enable audit device via API` (400) | 설정 파일 `audit` 스탠자로 관리하고 `SIGHUP`으로 반영 |
| Agent 템플릿은 주기적 재조회 | KV 값을 바꿔도 최대 `static_secret_render_interval`만큼 늦게 반영 | 주기를 업무에 맞게. 동적 비밀은 lease 기준으로 자동 갱신 |
| sink 파일·렌더링 파일이 평문 | 같은 호스트의 다른 사용자가 읽을 수 있음 | 파일 권한(`perms`), 전용 사용자, tmpfs 사용. 가능하면 sink 대신 `exec`/환경 변수 |
| `secret_id` 전달이 가장 약한 고리 | `secret_id`가 이미지·저장소에 박히면 누구나 로그인 | 짧은 TTL·사용 횟수 1·response wrapping으로 배포 시점에 주입 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 갑자기 모든 요청이 500 `internal error`, health는 200 | 서버 로그에서 audit 오류, audit 파일 디스크·권한, socket 수신 측 상태 |
| OpenBao `cannot enable audit device via API` | 설정 파일 `audit` 스탠자로 옮기기 |
| 감사 로그에 값이 `hmac-sha256:…`만 있음 | 정상 동작. `sys/audit-hash/<장치>`로 대조 |
| 같은 값인데 해시가 다름 | audit device가 다르면 HMAC 키가 다름. 같은 장치 이름으로 대조 |
| Agent 로그 `error authenticating` | role_id/secret_id 파일 경로·내용, secret_id TTL·사용 횟수, `vault.address` |
| 렌더링 파일이 비어 있음·안 바뀜 | 정책에 `secret/data/…` read가 있는가, `static_secret_render_interval`, Agent 로그의 `rendered` 줄 |
| 앱이 바뀐 비밀을 안 씀 | 파일은 바뀌었지만 앱이 다시 읽지 않음. `template.exec`로 리로드 연결 |

## 8. Vault와 OpenBao 차이

| 항목 | OpenBao 2.7.3 | Vault 2.2.2 |
| --- | --- | --- |
| audit device 생성 | 설정 파일 전용. API 호출은 400 `cannot enable audit device via API; use declarative, config-based audit device management instead` (실측) | `cli audit enable`(API)로 생성 |
| 무효 토큰 요청의 감사 오류 문구 | `permission denied` 1개 | `permission denied` + `invalid token` 2개 |
| dev 서버에 `SIGHUP` | 설정 다시 읽기·audit 파일 다시 열기 (실측 정상) | 2.2.2 dev 모드(설정 파일 없음)에서는 reload 중 panic으로 종료 (실측). 설정 파일로 띄운 서버에서 사용 |
| Agent·Proxy 설정 문법 | `vault {}`, `auto_auth`, `template` 동일 (실측) | 같음 |
| Agent 자동 로그인 종류 | AppRole, Kubernetes, JWT, cert 등 | 위에 더해 2.2.1부터 SPIFFE auto-auth |
| 클라이언트 전용 배포판 | 없음(같은 바이너리) | Vault Client(Agent·Proxy·CLI 일부, Enterprise 라이선스) |

감사 로그 JSON 모양, HMAC 대조, audit 실패 시 500, Agent 렌더링 결과는 두 제품이 같았습니다.

## 더 보기

- [OpenBao audit devices](https://openbao.org/docs/audit/) · [Vault audit devices](https://developer.hashicorp.com/vault/docs/audit)
- [OpenBao Agent](https://openbao.org/docs/agent-and-proxy/agent/) · [Vault Agent 템플릿](https://developer.hashicorp.com/vault/docs/agent-and-proxy/agent/template)
- [Vault 2.x 릴리스 노트 (Agent SPIFFE, Vault Client)](https://developer.hashicorp.com/vault/docs/updates/release-notes)

## 확인 문제

1. 감사 로그 디스크가 가득 찼습니다. 이미 받은 토큰을 가진 앱의 비밀 조회는 어떻게 되나요? 로드 밸런서 헬스체크는요?
2. 보안팀이 "어제 14시에 `secret/app/db`에서 읽힌 비밀번호가 유출된 그 값이 맞나?"라고 묻습니다. 로그에는 HMAC만 있습니다. 어떻게 확인하나요?
3. 앱 코드에 토큰 처리 로직을 넣지 않고 비밀을 쓰게 하려면 Agent의 어떤 기능 두 가지를 쓰나요?
4. Agent 템플릿 파일은 바뀌었는데 앱은 예전 비밀번호로 DB 접속을 시도합니다. 원인과 해결은?

<details><summary>답 보기</summary>

1. 모든 audit device가 기록에 실패하므로 요청이 500으로 거절됩니다. `sys/health`는 200이라 헬스체크는 정상으로 보입니다(LAB 7-6). 그래서 audit device를 둘 이상 두고 디스크 경보를 겁니다.
2. 유출된 값을 `POST sys/audit-hash/<장치>`에 넣어 나온 HMAC과 로그의 `.response.data.data.pass`를 비교합니다(LAB 7-3). 같으면 그 값입니다.
3. `auto_auth`(자동 로그인·갱신)와 `template`(비밀을 파일로 렌더링). 앱은 파일만 읽습니다.
4. 앱이 시작할 때 한 번만 파일을 읽었기 때문입니다. `template` 블록의 `exec`로 렌더링 후 앱 리로드 명령을 실행하게 합니다.

</details>
