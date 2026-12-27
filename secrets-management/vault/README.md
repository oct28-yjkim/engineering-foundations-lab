# HashiCorp Vault — 제품별 안내

<!-- reading:start -->

<a id="read"></a>

## 비밀값을 읽을 권한과 사용 기간은 어떻게 다를까?

**Does permission to read a secret set its lifetime?**

**해설 / Reading**　입문 / Intro

금고에서 받은 데이터베이스 계정은 발급 당시 10분간 유효하다고 합시다. 5분 후 새 계정 발급을 금지해도 이미 열린 연결의 상태까지 알 수는 없습니다.

Suppose Vault issues a database credential for ten minutes. Blocking new issuance after five minutes tells you little about an open connection.

발급 권한, 발급된 자격 증명의 임대 기간, 데이터베이스 세션의 수명은 서로 다른 시계입니다. 각각의 마지막 성공 시각을 기록하세요.

Issuance rights, credential leases and database sessions have separate lifetimes. Record the last success for each.

<a id="practice"></a>

**선택 과제 / Optional exercise**　응용 / Applied

공통 실습의 같은 요청에 Vault를 적용해 정책과 회수 근거를 찾는다.

Run the shared exercise with Vault. Find the policy and lease evidence.

[과제 자료 / Exercise material](operations.md) · [원리 더 읽기 / Further reading](../shared/lessons/00-overview-first-secret.md) · [관련 글 / Related · OpenBao](../openbao/README.md#read)

<!-- reading:end -->

---

[전체 지도](../../STUDY_GUIDE.md) › [비밀 관리](../README.md) › HashiCorp Vault

**한 줄 요약:** Vault는 HashiCorp(현재 IBM)가 만드는 비밀 관리 서버로, 이 분야의 사실상 표준입니다. 무료인 **Community**와 유료인 **Enterprise·HCP(관리형)**로 나뉘고, 2023년부터 BSL 1.1 라이선스입니다. 이 코스의 LAB은 모두 Community로 진행합니다.

개념과 LAB은 [공통 강의 00~08](../shared/lessons/00-overview-first-secret.md)에서 `PRODUCT=vault`로 그대로 진행합니다. 이 페이지에는 **Vault에만 해당하는 것**만 모았습니다.

## 1. 한눈에

| 항목 | 값 |
| --- | --- |
| 기준 버전 | Community 2.2.2 (2026-11-11, [릴리스 노트](https://developer.hashicorp.com/vault/docs/updates/release-notes)) |
| 라이선스 | BSL 1.1. 내부 사용은 자유, Vault와 경쟁하는 호스팅 서비스 제공은 제한 |
| CLI · 환경 변수 | `vault` · `VAULT_ADDR`, `VAULT_TOKEN` |
| Docker 이미지 | `hashicorp/vault:2.2.2` (이미지 안 사용자 `vault`, 데이터 폴더 `/vault/file`) |
| 토큰 모양 | `hvs.`(service), `hvb.`(batch) |
| 운영 저장소 | Raft(권장), Consul 등 |

## 2. 설치

LAB은 Docker로 충분합니다. 서버에 직접 설치할 때는 공식 패키지 저장소를 씁니다.

```bash
# Ubuntu
wget -O- https://apt.releases.hashicorp.com/gpg | sudo gpg --dearmor -o /usr/share/keyrings/hashicorp-archive-keyring.gpg
echo "deb [arch=$(dpkg --print-architecture) signed-by=/usr/share/keyrings/hashicorp-archive-keyring.gpg] https://apt.releases.hashicorp.com $(lsb_release -cs) main" \
  | sudo tee /etc/apt/sources.list.d/hashicorp.list
sudo apt-get update && sudo apt-get install -y vault

# Amazon Linux 2023
sudo dnf install -y dnf-plugins-core
sudo dnf config-manager --add-repo https://rpm.releases.hashicorp.com/AmazonLinux/hashicorp.repo
sudo dnf install -y vault
```

```bash
docker pull hashicorp/vault:2.2.2
docker run --rm hashicorp/vault:2.2.2 version
```

```text
Vault v2.2.2 (c56e7e670bd8c79104c27b6c10138226538a6db2), built 2026-11-11T13:53:02Z
```

## 3. 에디션별 기능

| 기능 | Community | Enterprise / HCP |
| --- | --- | --- |
| KV, Database, Transit(기본 알고리즘), PKI, AppRole·JWT·Kubernetes auth | 있음 | 있음 |
| Raft HA, Agent·Proxy, audit 장치(API로 켬) | 있음 | 있음 |
| Namespace | 없음 (`enterprise-only feature`) | 있음 |
| Performance standby(standby 읽기), DR·performance 복제 | 없음 | 있음 |
| 자동 Raft 스냅샷, 스냅샷에서 KV·static role 하나만 복구 | 없음 | 있음 |
| Control group, Sentinel 정책, MFA 강제 | 없음 | 있음 |
| HSM(PKCS#11) seal, seal 이중화, Managed Keys | 없음 | 있음 |
| Transit ML-DSA(crypto agility), Transform(FF1) | 없음 | 있음 |
| Secret Sync, SCIM, Agentic IAM | 없음 | 있음 |

Vault 2.x에서 Community에 들어온 변화 중 LAB에서 보이는 것:

| 버전 | 변화 | 이 코스에서 |
| --- | --- | --- |
| 2.0 | 기본 마운트 `agent-registry/` 추가 | [00강](../shared/lessons/00-overview-first-secret.md) LAB 0-2 |
| 2.0.1 | identity template 정책 경로 안의 `*`·`+`는 거부 | [02강](../shared/lessons/02-auth-policy-token.md) |
| 2.0.2 | 공식 이미지에서 `IPC_LOCK` 기본 권한 제거 → 컨테이너는 `disable_mlock = true` 또는 `--cap-add IPC_LOCK` | [01강](../shared/lessons/01-seal-unseal.md) |
| 2.2.1 | Agent SPIFFE auto-auth | [07강](../shared/lessons/07-audit-agent.md) |
| 2.2.2 | explicit deny가 대소문자를 무시해 매칭 | [02강](../shared/lessons/02-auth-policy-token.md) LAB |

## 4. LAB

### LAB VL-1. Community에서 막혀 있는 기능 확인

```bash
export PRODUCT=vault
source secrets-management/shared/labs/env.sh
lab_up
api POST sys/namespaces/team-a '{}' | jq -c '.errors'
cli secrets enable transit >/dev/null
api POST transit/keys/pq '{"type":"ml-dsa","parameter_set":"44"}' | jq -r '.errors[0]'
```

예상 출력 (실측):

```text
["enterprise-only feature"]
key type ml-dsa is only available in enterprise versions of Vault
```

같은 양자 내성 서명 키를 OpenBao는 `mldsa-44` 타입으로 무료로 만듭니다([05강](../shared/lessons/05-transit.md) LAB 5-8).

### LAB VL-2. namespace 헤더는 조용히 무시된다

```bash
curl -s --noproxy '*' -H "X-Vault-Token: $TOKEN" -H "X-Vault-Namespace: team-a" \
  -X POST -d '{"data":{"k":"v"}}' "$ADDR/v1/secret/data/x" | jq -c '.data.version'
api GET secret/data/x | jq -c '.data.data'
```

```text
1
{"k":"v"}
```

Community는 `X-Vault-Namespace`를 모르기 때문에 **오류 없이 루트의 `secret/`에 씁니다.** Enterprise나 OpenBao에서 쓰던 클라이언트를 Community로 옮기면 팀 간 비밀이 한곳에 섞일 수 있습니다.

### LAB VL-3. audit 장치를 API로 켜기

```bash
cli audit enable file file_path=/tmp/audit.log
cli audit list
lab_down
```

```text
Success! Enabled the file audit device at: file/
Path     Type    Description
----     ----    -----------
file/    file    n/a
```

OpenBao는 같은 요청을 거절합니다([OpenBao 안내](../openbao/README.md)). 전체 감사 실습은 [07강](../shared/lessons/07-audit-agent.md)에 있습니다.

## 5. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| BSL 라이선스 | 사내 사용은 자유. Vault를 서비스로 재판매하는 형태는 제한 | 용도가 애매하면 법무 검토 또는 OpenBao 검토 |
| Community는 standby가 읽기를 처리하지 않음 | 읽기 부하가 전부 active 한 대에 몰림 | Agent 캐시, 클라이언트 측 캐시 |
| 자동 스냅샷 없음 | 백업을 잊으면 복구 지점이 없음 | cron + `sys/storage/raft/snapshot` API ([08강](../shared/lessons/08-raft-ha-snapshot.md)) |
| 2.2.2 dev 모드(설정 파일 없음)에 SIGHUP을 보내면 종료 | dev 컨테이너가 panic으로 꺼짐 (실측) | 설정 파일로 띄운 서버에서만 reload 사용 |
| 컨테이너에 `IPC_LOCK`이 없으면 mlock 실패 | 운영 설정에서 기동 실패 | `--cap-add IPC_LOCK` 또는 `disable_mlock = true` + 스왑 끄기 |

## 6. 더 보기

- [Vault 문서](https://developer.hashicorp.com/vault/docs) · [Vault 2.x 릴리스 노트](https://developer.hashicorp.com/vault/docs/updates/release-notes)
- [Vault Enterprise 기능 목록](https://developer.hashicorp.com/vault/docs/enterprise)
- [진단 빠른 표](operations.md) · [소스로 더 보기](source-reading.md) (선택)
