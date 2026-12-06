# Vault와 OpenBao 비교 — 무엇이 같고, 무엇이 다른가

[코스 홈](../README.md) · [OpenBao 안내](../openbao/README.md) · [Vault 안내](../vault/README.md) · [공통 강의](lessons/00-overview-first-secret.md)

**한 줄 요약:** 두 제품은 API·CLI 문법·개념이 거의 같습니다. 그래서 강의는 하나로 배우고, 실제 차이는 **라이선스, Enterprise 전용 기능의 무료 제공 여부, 몇몇 기본값**에서 납니다. 아래 표는 모두 OpenBao 2.7.3과 Vault Community 2.2.2를 실제로 띄워 확인한 결과이고, 실측하지 않은 항목은 "문서"라고 표시했습니다.

## 1. 어떻게 갈라졌나

**그림 0-1. 논리 구조: Vault와 OpenBao가 갈라진 과정**

```mermaid
flowchart LR
    V14["Vault 1.14<br/>(MPL 2.0, 2023)"] -->|"2023-08 라이선스 변경"| VB["Vault 1.15+<br/>BSL 1.1"]
    V14 -->|"포크"| OB["OpenBao<br/>MPL 2.0, Linux Foundation"]
    VB --> V2["Vault 2.x<br/>Community / Enterprise / HCP"]
    OB --> O27["OpenBao 2.7<br/>namespace·control group·PQC 무료"]
```

## 2. 같은 것

| 영역 | 내용 |
| --- | --- |
| API | `/v1/...` 경로, `X-Vault-Token`·`X-Vault-Namespace` 헤더, 응답 JSON 모양 |
| CLI 문법 | `vault kv put` = `bao kv put`. 명령 이름만 다름 |
| 핵심 개념 | barrier, Shamir seal, 토큰·정책, lease, KV v2, Database, Transit, PKI, Raft |
| 설정 파일 | HCL 문법, `storage "raft"`, `listener "tcp"`, Agent의 `auto_auth`·`template` |
| 공통 강의 LAB 결과 | 상태 코드·동작은 00~08 전 강의에서 같음 (출력 필드 몇 개만 다름) |

## 3. 다른 것 (실측)

| 항목 | OpenBao 2.7.3 | Vault Community 2.2.2 | 강의 |
| --- | --- | --- | --- |
| 라이선스 | MPL 2.0 | BSL 1.1 | - |
| CLI·환경 변수 | `bao`, `BAO_*` | `vault`, `VAULT_*` | [00](lessons/00-overview-first-secret.md) |
| 토큰 접두사 | `s.`, `b.` | `hvs.`, `hvb.` | [02](lessons/02-auth-policy-token.md) |
| 기본 마운트 | 4개 | + `agent-registry/` | [00](lessons/00-overview-first-secret.md) |
| Namespace | 무료 (`sys/namespaces` 200) | Enterprise (`enterprise-only feature`). 헤더는 무시되고 루트에 써짐 | [OpenBao](../openbao/README.md) |
| 조각 재발급 | `operator rotate-keys`(토큰 필요), 옛 `rekey` 차단 | `operator rekey` | [01](lessons/01-seal-unseal.md) |
| 클라우드 KMS auto-unseal | 외부 플러그인 | 내장 | [01](lessons/01-seal-unseal.md) |
| Static seal·self-init | 있음 | 없음 | [OpenBao](../openbao/README.md) |
| mlock | 기능 없음(설정 무시) | 지원, 컨테이너는 `IPC_LOCK` 필요 | [01](lessons/01-seal-unseal.md) |
| deny 대소문자 | 구분 (`ADMIN`은 deny 안 됨 → 200) | 2.2.2부터 무시 (→ 403) | [02](lessons/02-auth-policy-token.md) |
| Control group | 무료 (문서) | Enterprise | [02](lessons/02-auth-policy-token.md) |
| KV metadata 필드 | 기본 필드 | + `created_by`, `deleted_by` | [03](lessons/03-kv-v2.md) |
| 스냅샷에서 비밀 하나만 복구 | 없음 | Enterprise (문서) | [03](lessons/03-kv-v2.md) |
| LDAP secrets engine | 외부 플러그인 | 내장 | [04](lessons/04-leases-dynamic-db.md) |
| Transit ML-DSA | 무료 (`mldsa-44/65/87`) | Enterprise | [05](lessons/05-transit.md) |
| PKI ML-DSA | `key_bits` 44/65/87 반영 | 생성은 되지만 항상 ML-DSA-44 | [06](lessons/06-pki.md) |
| HSM·KMS 보관 키 | KMS 플러그인 (문서) | Managed Keys, Enterprise | [05](lessons/05-transit.md) |
| audit 장치 켜기 | 설정 파일만 (API는 400) | API (`cli audit enable`) | [07](lessons/07-audit-agent.md) |
| dev 서버 SIGHUP | 정상 reload | 설정 파일 없는 dev 모드는 panic | [07](lessons/07-audit-agent.md) |
| Standby 읽기 | standby가 직접 응답, 일관성 헤더 | active로 전달 (performance standby는 Enterprise) | [08](lessons/08-raft-ha-snapshot.md) |
| 리더 없는 standby health | 429 | 474 | [08](lessons/08-raft-ha-snapshot.md) |
| 저장소 | Raft, PostgreSQL, PebbleDB. file 제거 | Raft, Consul 등 | [08](lessons/08-raft-ha-snapshot.md) |
| 자동 스냅샷·DR 복제 | 없음 (cron + API) | Enterprise | [08](lessons/08-raft-ha-snapshot.md) |

## 4. 무엇을 고를까

| 상황 | 고를 것 | 이유 |
| --- | --- | --- |
| 무료로 팀별 분리(namespace)가 필요 | OpenBao | Vault는 Enterprise 라이선스 필요 |
| 이미 Vault Enterprise 계약·지원이 있음 | Vault | 복제·자동 스냅샷·지원 계약 |
| HCP 관리형으로 운영 부담을 줄이고 싶음 | Vault (HCP) | OpenBao는 직접 운영 |
| 오픈소스 라이선스가 조직 정책상 필수 | OpenBao | MPL 2.0 |
| 클라우드 KMS auto-unseal을 설치 없이 바로 | Vault | OpenBao는 플러그인 추가 설치 |
| 생태계 문서·예제 수 | Vault | 대부분의 블로그·도구가 Vault 기준. OpenBao도 API가 같아 대부분 그대로 적용 |

## 5. LAB: 같은 요청을 두 제품에 보내 차이 보기

[compare.sh](labs/compare.sh)는 두 제품의 dev 서버를 차례로 띄워 같은 요청을 보내고 결과를 나란히 보여 줍니다.

```bash
bash secrets-management/shared/labs/compare.sh
```

예상 출력 (실측, 열 순서: 항목 | OpenBao | Vault):

```text
version        | 2.7.3                                    | 2.2.2
mounts         | cubbyhole/,identity/,secret/,sys/        | agent-registry/,cubbyhole/,identity/,secret/,sys/
token_prefix   | s                                        | hvs
namespaces     | 200                                      | 404
audit_via_api  | 400                                      | 204
transit_mldsa  | 200/400                                  | 400/400
kv_write       | 200                                      | 200
```

`transit_mldsa`는 "OpenBao 이름(`mldsa-44`) / Vault 이름(`ml-dsa`)"으로 각각 만든 결과입니다. 확인하고 싶은 요청을 `probe()` 함수에 한 줄씩 추가해 보세요.

## 6. Vault → OpenBao 전환 점검표

| 점검 | 확인 방법 | 막히면 |
| --- | --- | --- |
| 버전 경로 | 공식 가이드는 **Vault 1.14.1 Community + Raft + Shamir** 조합만 검증. 그보다 새 Vault 데이터는 저장 형식 호환을 보장하지 않음 | 1.14.1보다 새 Vault라면 새 OpenBao 클러스터를 만들고 비밀을 API로 다시 넣는 방식이 안전 |
| 플러그인 | 전환 전 `vault secrets list`·`vault auth list`로 목록 저장. OpenBao에 없는 플러그인 마운트는 기동 때 건너뛰고 읽으면 값이 없음 | 플러그인을 설치하거나 데이터를 옮긴 뒤 마운트 비활성화 |
| Vault 2.x의 `agent-registry/` | 전환 후 이 마운트가 남아 보임 | 쓰지 않으면 정리 |
| seal 설정 | `seal "awskms"` 등이 있으면 해당 플러그인 설치·등록 | 기동 시 seal 오류 |
| 저장소 | `storage "file"`이면 Raft로 먼저 옮김 (`operator migrate`) | 기동 실패 |
| audit | `sys/audit` API로 켜던 자동화를 설정 파일 `audit` 블록으로 변경 | API 400 |
| 조각 재발급 절차 | `operator rekey` 런북을 `operator rotate-keys`로 수정 | 405 unsupported operation |
| 정책의 deny | 대소문자만 다른 경로를 deny로 막고 있었다면 OpenBao는 구분하므로 경로를 모두 적기 | 의도치 않은 허용 |
| 클라이언트 | `VAULT_ADDR`만 쓰는 SDK·Terraform provider는 그대로 동작. 옛 토큰은 TTL까지 유효하고 새 토큰은 `s.` 형식. 토큰 접두사(`hvs.`)를 검사하는 코드가 있다면 수정 | 토큰 형식 검증 실패 |
| 순서 | Raft 스냅샷 백업 → follower부터 한 대씩 OpenBao로 교체·unseal → 리더는 step-down 후 마지막 | 리더부터 바꾸면 쓰기 중단 |
| Enterprise 기능 | namespace·control group은 이름이 같아도 API 세부가 다를 수 있음 | 한 기능씩 실측 |

## 더 보기

- [OpenBao 마이그레이션 가이드 (Vault → OpenBao)](https://openbao.org/docs/guides/migration/)
- [Vault 2.x 릴리스 노트](https://developer.hashicorp.com/vault/docs/updates/release-notes) · [OpenBao 2.7.0 릴리스 노트](https://openbao.org/community/release-notes/2-7-0/)
- [InfoQ: OpenBao 2.7과 Vault 포크 현황](https://infoq.com/news/2026/11/vault-fork-openbao-27)
