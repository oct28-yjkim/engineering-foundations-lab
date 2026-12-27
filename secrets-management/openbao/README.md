# OpenBao — 제품별 안내

<!-- reading:start -->

<a id="read"></a>

## 비밀번호를 코드 밖으로 옮기면 누가 접근을 결정할까?

**Who controls a secret once it leaves the code?**

**해설 / Reading**　입문 / Intro

비밀번호를 저장소에서 빼도 앱이 어떻게 자신을 증명하는지는 남습니다. OpenBao에 로그인한 앱은 정책이 허용한 경로에만 읽기를 요청할 수 있습니다.

Removing a password from source code leaves a question of identity. After login, an app can read only paths its OpenBao policy allows.

서점 앱이 결제 설정을 읽었다면 같은 로그인으로 인사 설정도 읽을 수 있다고 볼 수 없습니다. 로그인 성공과 개별 경로의 허가를 분리해 보세요.

Reading payment settings says nothing about access to HR settings. Check authentication and path authorization separately.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

공통 실습에서 OpenBao를 선택하고 제품별 운영 절차의 차이를 기록한다.

Run the shared exercise with OpenBao. Compare the product-specific operating steps.

[과제 자료 / Exercise material](operations.md) · [원리 더 읽기 / Further reading](../shared/lessons/00-overview-first-secret.md) · [관련 글 / Related · Vault](../vault/README.md#read)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [비밀 관리](../README.md) › OpenBao

**한 줄 요약:** OpenBao는 Vault 1.14(MPL 라이선스 마지막 버전)에서 갈라져 나온 **오픈소스 비밀 관리 서버**입니다. Linux Foundation(OpenSSF) 산하에서 개발하고, Vault와 같은 API·개념을 쓰면서 Vault에서는 Enterprise 전용인 기능 일부(namespace, 2인 승인, standby 읽기 확장)를 무료로 제공합니다.

개념과 LAB은 [공통 강의 00~08](../shared/lessons/00-overview-first-secret.md)에서 `PRODUCT=openbao`로 그대로 진행합니다. 이 페이지에는 **OpenBao에만 해당하는 것**만 모았습니다.

## 1. 한눈에

| 항목 | 값 |
| --- | --- |
| 기준 버전 | 2.7.3 (2026-11-19, [릴리스 노트 2.7.0](https://openbao.org/community/release-notes/2-7-0/)) |
| 라이선스 | MPL 2.0 |
| CLI · 환경 변수 | `bao` · `BAO_ADDR`, `BAO_TOKEN` (`VAULT_*` 대신) |
| Docker 이미지 | `openbao/openbao:2.7.3` (이미지 안 사용자 `openbao`, 데이터 폴더 `/openbao/file`) |
| API | `/v1/...`, 헤더 `X-Vault-Token` · `X-Vault-Namespace` (Vault와 같음) |
| 토큰 모양 | `s.`(service), `b.`(batch) |
| 운영 저장소 | Raft(권장), PostgreSQL, PebbleDB(비HA). `file` 저장소는 2.7에서 제거 |

## 2. 설치

LAB은 Docker로 충분합니다. 서버에 직접 설치하려면 [공식 다운로드 페이지](https://openbao.org/downloads/)에서 deb·rpm·바이너리를 받습니다.

```bash
docker pull openbao/openbao:2.7.3
docker run --rm openbao/openbao:2.7.3 version
```

```text
OpenBao v2.7.3 (0439ef5812538733afb277b4445a54706edc1db7), committed 2026-11-19T20:06:41Z
```

## 3. OpenBao에만 있는 기능

| 기능 | 무엇을 해 주나 | Vault에서는 |
| --- | --- | --- |
| Namespace | 한 서버 안에서 팀별로 마운트·정책·토큰을 완전히 분리 | Enterprise |
| 선언형 self-init | 설정 파일의 `initialize` 블록으로 첫 기동 때 auth·정책·마운트까지 자동 구성 | 없음 (`operator init` 후 수동 구성) |
| Static seal | 파일·환경 변수에 둔 32바이트 키로 auto-unseal. KMS 없는 환경의 자동화용 | 없음 |
| 설정 파일 기반 audit | audit 장치를 설정 파일로만 켬. API로 켜는 경로를 막아 탈취 토큰이 감사를 바꾸지 못함 | API(`sys/audit`)로 켬 |
| Control group | 정책에 `control_group`을 넣어 특정 경로에 두 번째 승인자를 요구 | Enterprise |
| Standby 읽기 확장 | Raft·PostgreSQL standby가 읽기 요청을 직접 처리 | Enterprise(performance standby) |
| Transit·PKI ML-DSA | 양자 내성 서명 키 `mldsa-44/65/87` | Transit은 Enterprise |
| External keys | PKI·Transit 키를 HSM·KMS 플러그인에 보관 | Enterprise(Managed Keys) |
| 인증 필요한 조각 재발급 | `operator rotate-keys`. 옛 인증 없는 `rekey`는 기본 차단 | `operator rekey` (조각만으로 진행) |

반대로 2.7에서 **본체에서 빠져 플러그인으로 옮겨진 것**도 있습니다: 클라우드 KMS auto-unseal(AWS·Azure·GCP·OCI·Alibaba), PKCS#11 seal, Kerberos·LDAP·RADIUS auth, LDAP secrets engine. 이것들을 쓰려면 [openbao-plugins](https://github.com/openbao/openbao-plugins)에서 플러그인을 받아 등록합니다.

## 4. LAB

### LAB OB-1. Namespace로 팀 분리

```bash
export PRODUCT=openbao
source secrets-management/shared/labs/env.sh
lab_up
api POST sys/namespaces/team-a '{}' | jq -c '{path: .data.path}'
# team-a 안에 KV 마운트와 비밀 만들기 (X-Vault-Namespace 헤더)
curl -s --noproxy '*' -H "X-Vault-Token: $TOKEN" -H "X-Vault-Namespace: team-a" \
  -X POST -d '{"type":"kv","options":{"version":"2"}}' "$ADDR/v1/sys/mounts/secret" -w '%{http_code}\n'
curl -s --noproxy '*' -H "X-Vault-Token: $TOKEN" -H "X-Vault-Namespace: team-a" \
  -X POST -d '{"data":{"k":"v"}}' "$ADDR/v1/secret/data/x" | jq -c '.data.version'
api GET secret/data/x | jq -c '.errors'            # 루트 namespace에서는 안 보임
api GET team-a/secret/data/x | jq -c '.data.data'  # 경로 앞에 namespace를 붙여도 됨
```

예상 출력 (실측):

```text
{"path":"team-a/"}
204
1
[]
{"k":"v"}
```

같은 요청을 Vault Community에 보내면 `sys/namespaces`가 `enterprise-only feature`로 거절되고, `X-Vault-Namespace` 헤더는 **무시된 채 루트의 `secret/`에 써집니다.** 마이그레이션할 때 조심할 점입니다.

### LAB OB-2. audit 장치는 API로 켤 수 없다

```bash
api POST sys/audit/f '{"type":"file","options":{"file_path":"/tmp/a.log"}}' | jq -c '.errors'
lab_down
```

```text
["cannot enable audit device via API; use declarative, config-based audit device management instead"]
```

설정 파일의 `audit` 블록으로 켜는 방법은 [07강](../shared/lessons/07-audit-agent.md)에 있습니다.

### LAB OB-3. 선언형 self-init: 사람이 init·unseal하지 않는 서버

static seal 키와 `initialize` 블록을 넣은 설정으로 서버를 띄우면, 첫 기동 때 스스로 init·unseal하고 정책·사용자·마운트까지 만듭니다. root 토큰은 아무에게도 주지 않고 사용 뒤 폐기합니다.

```bash
mkdir -p /tmp/ob-selfinit && cd /tmp/ob-selfinit
head -c 32 /dev/urandom > unseal.key && chmod 644 unseal.key   # 연습용 키. 운영은 KMS·비밀 저장소에 둠
cat > config.hcl <<'HCL'
storage "raft" {
  path    = "/openbao/file"
  node_id = "n1"
}
listener "tcp" {
  address     = "0.0.0.0:8200"
  tls_disable = true
}
api_addr     = "http://127.0.0.1:8200"
cluster_addr = "http://127.0.0.1:8201"
seal "static" {
  current_key_id = "lab-key-1"
  current_key    = "file:///lab/unseal.key"
}
initialize "identity" {
  request "enable-userpass" {
    operation = "update"
    path      = "sys/auth/userpass"
    data      = { type = "userpass" }
  }
  request "admin-policy" {
    operation = "update"
    path      = "sys/policies/acl/admin"
    data      = { policy = "path \"*\" { capabilities = [\"create\",\"read\",\"update\",\"delete\",\"list\",\"sudo\"] }" }
  }
  request "admin-user" {
    operation = "update"
    path      = "auth/userpass/users/admin"
    data      = { password = "admin-lab-pw", token_policies = "admin" }
  }
}
initialize "secrets" {
  request "enable-kv" {
    operation = "update"
    path      = "sys/mounts/secret"
    data      = { type = "kv", options = { version = "2" } }
  }
}
HCL
docker run -d --name ob-selfinit -p 127.0.0.1:8290:8200 -v /tmp/ob-selfinit:/lab:ro \
  openbao/openbao:2.7.3 server -config=/lab/config.hcl >/dev/null
sleep 6
curl -s --noproxy '*' 127.0.0.1:8290/v1/sys/seal-status | jq -c '{type,initialized,sealed}'
T=$(curl -s --noproxy '*' -X POST -d '{"password":"admin-lab-pw"}' \
  127.0.0.1:8290/v1/auth/userpass/login/admin | jq -r .auth.client_token)
curl -s --noproxy '*' -H "X-Vault-Token: $T" 127.0.0.1:8290/v1/sys/mounts | jq -r '.data | keys | join(" ")'
docker restart ob-selfinit >/dev/null; sleep 5
curl -s --noproxy '*' 127.0.0.1:8290/v1/sys/seal-status | jq -c '{type,initialized,sealed}'
```

예상 출력 (실측):

```text
{"type":"static","initialized":true,"sealed":false}
cubbyhole/ identity/ secret/ sys/
{"type":"static","initialized":true,"sealed":false}
```

재시작 뒤에도 사람 손 없이 unseal됩니다. 대신 **unseal.key 파일이 곧 금고 열쇠**가 되므로, 이 파일을 서버와 같은 디스크에 두면 storage를 훔친 사람이 둘 다 가져가게 됩니다. 운영에서는 KMS 플러그인이나 Transit seal을 씁니다.

```bash
docker rm -f ob-selfinit; cd - >/dev/null; rm -rf /tmp/ob-selfinit
```

## 5. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| 클라우드 KMS seal·LDAP 등이 플러그인으로 분리 | Vault 설정을 그대로 가져오면 `seal "awskms"`에서 기동 실패 | 플러그인 디렉터리와 등록 절차를 배포에 포함 |
| `file` 저장소 제거 | 옛 단일 노드 설정이 기동하지 않음 | Raft 단일 노드 또는 PebbleDB로 이전 |
| audit은 설정 파일로만 | 운영 중 API로 장치 추가 불가 | 설정 변경 후 SIGHUP으로 다시 읽기 ([07강](../shared/lessons/07-audit-agent.md)) |
| `disable_mlock`은 무시됨 | mlock 기능이 없어서 경고만 나옴 | 스왑 비활성화로 메모리 보호 |
| Vault Enterprise 기능과 이름이 같아도 API가 다를 수 있음 | namespace·control group 설정을 그대로 옮기면 다르게 동작할 수 있음 | [제품 비교](../shared/comparison.md)의 전환 점검표로 하나씩 실측 |

## 6. 더 보기

- [OpenBao 문서](https://openbao.org/docs/) · [self-init 설정](https://openbao.org/docs/configuration/self-init/) · [namespace 소개](https://openbao.org/blog/namespaces-announcement/)
- [OpenBao 2.7.0 릴리스 노트](https://openbao.org/community/release-notes/2-7-0/) · [InfoQ: OpenBao 2.7](https://infoq.com/news/2026/11/vault-fork-openbao-27)
- [진단 빠른 표](operations.md) · [소스로 더 보기](source-reading.md) (선택)
