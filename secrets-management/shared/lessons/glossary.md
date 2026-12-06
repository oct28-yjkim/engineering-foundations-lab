# 용어 사전 — Vault·OpenBao

[코스 홈](../../README.md) · [00 개요](00-overview-first-secret.md)

두 제품이 같은 용어를 씁니다. 강의 번호는 처음 자세히 다루는 곳입니다.

## 서버 구조

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 코어 | core | 요청을 받아 토큰·정책·라우팅을 처리하는 서버의 중심 | [00](00-overview-first-secret.md) |
| 경로 / 마운트 | path / mount | 모든 기능은 경로로 부름. 엔진을 붙인 경로가 마운트 | [00](00-overview-first-secret.md) |
| 배리어 | barrier | storage에 쓰기 전 모든 데이터를 AES-256-GCM으로 암호화하는 벽 | [00](00-overview-first-secret.md) |
| 스토리지 백엔드 | storage backend | 암호문을 저장하는 곳. 운영 표준은 내장 Raft. dev는 inmem | [00](00-overview-first-secret.md) |
| dev 모드 | dev mode | 메모리 저장·자동 unseal·고정 root 토큰의 연습용 서버 | [00](00-overview-first-secret.md) |
| `sys/` | system backend | 서버 관리 API (마운트, 정책, seal, raft) | [00](00-overview-first-secret.md) |
| cubbyhole | cubbyhole | 토큰마다 하나씩 있는 개인 서랍. 토큰이 사라지면 같이 사라짐 | [00](00-overview-first-secret.md) |

## Seal

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 봉인 / 봉인 해제 | seal / unseal | 금고 문 잠금·열기. sealed면 API 대부분이 503 | [01](01-seal-unseal.md) |
| 초기화 | init | 처음 한 번 열쇠를 만드는 작업. unseal 조각과 첫 root 토큰이 나옴 | [01](01-seal-unseal.md) |
| 루트 키 | root key | barrier 열쇠(keyring)를 여는 상위 열쇠 | [01](01-seal-unseal.md) |
| Shamir 조각 | key shares | root key를 n조각으로 나눠 t개가 모여야 복원 (예: 5개 중 3개) | [01](01-seal-unseal.md) |
| 자동 봉인 해제 | auto-unseal | 조각 대신 KMS·HSM·다른 금고의 Transit이 열쇠를 풀어 줌 | [01](01-seal-unseal.md) |
| 복구 키 | recovery key | auto-unseal 환경에서 root 토큰 재발급 등에 쓰는 조각 | [01](01-seal-unseal.md) |
| 키 재발급 / 키 교체 | rekey / rotate | 조각 재발급 / barrier 암호 키 교체 | [01](01-seal-unseal.md) |

## 인증과 권한

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 인증 방법 | auth method | 신분 확인 창구 (userpass, AppRole, JWT/OIDC, Kubernetes) | [02](02-auth-policy-token.md) |
| 토큰 | token | 출입증. `X-Vault-Token` 헤더로 보냄 | [02](02-auth-policy-token.md) |
| 서비스 토큰 / 배치 토큰 | service token / batch token | 갱신·자식 발급 가능한 일반 토큰 / 가볍고 저장하지 않는 일회성 토큰 | [02](02-auth-policy-token.md) |
| TTL / Max TTL | Time To Live / maximum TTL | 남은 유효 시간 / 갱신해도 넘을 수 없는 상한 | [02](02-auth-policy-token.md) |
| 고아 토큰 | orphan token | 부모가 없어서 부모 폐기에 같이 지워지지 않는 토큰 | [02](02-auth-policy-token.md) |
| 액세서 | accessor | 토큰 값을 몰라도 조회·폐기할 수 있는 별명 | [02](02-auth-policy-token.md) |
| 정책(ACL) | policy (Access Control List) | 경로별 허용 동작(create, read, update, patch, delete, list, sudo, deny) | [02](02-auth-policy-token.md) |
| 엔터티 / 별칭 | entity / alias | 한 사람·앱의 통합 신원 / auth method별 로그인 이름 | [02](02-auth-policy-token.md) |
| AppRole | AppRole | 앱용 로그인. role_id(이름표) + secret_id(비밀번호) | [02](02-auth-policy-token.md) |

## 비밀 엔진

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| KV v2 | Key-Value secrets engine v2 | 버전이 남는 키-값 저장소. `data/`와 `metadata/` 경로 분리 | [03](03-kv-v2.md) |
| CAS | Check-And-Set | "내가 본 버전이 최신일 때만 쓰기". 동시 수정 충돌 방지 | [03](03-kv-v2.md) |
| 삭제 / 복구 / 영구 삭제 | delete / undelete / destroy | 숨김 / 되살림 / 영구 삭제 | [03](03-kv-v2.md) |
| 임대(lease) | lease | 발급한 비밀의 대여 기간. 만료되면 자동 회수 | [04](04-leases-dynamic-db.md) |
| 동적 비밀 | dynamic secret | 요청할 때마다 새로 만들어 주고 기한이 되면 지우는 비밀 (예: DB 계정) | [04](04-leases-dynamic-db.md) |
| 정적 역할 | static role | 이미 있는 DB 계정의 비밀번호를 주기적으로 바꿔 주는 설정 | [04](04-leases-dynamic-db.md) |
| Transit | Transit secrets engine | 키를 넘기지 않고 암호화·서명만 해 주는 서비스 | [05](05-transit.md) |
| 재암호화(rewrap) | rewrap | 평문을 보지 않고 암호문을 최신 키 버전으로 다시 감싸기 | [05](05-transit.md) |
| PKI | Public Key Infrastructure | 인증서 발급소 (root CA, intermediate CA, role) | [06](06-pki.md) |
| CRL | Certificate Revocation List | 폐기된 인증서 목록 | [06](06-pki.md) |

## 운영

| 용어 | 영문 | 쉬운 말 | 강의 |
| --- | --- | --- | --- |
| 감사 장치 | audit device | 모든 요청·응답 기록. 비밀 값은 HMAC으로 가림. 기록 실패 시 요청 차단 | [07](07-audit-agent.md) |
| 에이전트 | Vault/OpenBao Agent | 앱 옆에서 자동 로그인하고 비밀을 파일로 렌더링해 주는 도우미 | [07](07-audit-agent.md) |
| 프록시 | Vault/OpenBao Proxy | 앱 대신 토큰을 붙여 API를 대신 불러 주는 도우미 | [07](07-audit-agent.md) |
| Raft | Raft consensus | 여러 노드가 같은 데이터를 복제하고 리더를 뽑는 내장 storage | [08](08-raft-ha-snapshot.md) |
| 활성 / 대기 | active / standby | 쓰기를 처리하는 리더 노드 / 대기 노드 | [08](08-raft-ha-snapshot.md) |
| 과반 | Quorum | 3대 중 2대처럼, 과반이 살아 있어야 쓰기가 됨 | [08](08-raft-ha-snapshot.md) |
| 스냅샷 | snapshot | Raft 데이터 전체 백업 파일 | [08](08-raft-ha-snapshot.md) |
| Autopilot | Raft Autopilot | 죽은 노드 정리·새 노드 승격을 자동으로 해 주는 Raft 관리 기능 | [08](08-raft-ha-snapshot.md) |
