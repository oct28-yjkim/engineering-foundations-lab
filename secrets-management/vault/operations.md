# Vault 진단 빠른 표

[코스 홈](../README.md) · [Vault 안내](README.md) · [제품 비교](../shared/comparison.md)

장애가 났을 때 증상에서 출발해 어떤 명령을 먼저 칠지 정리했습니다. 자세한 원리와 LAB은 오른쪽 강의에 있습니다. 명령은 `VAULT_ADDR`·`VAULT_TOKEN`이 설정된 셸 기준입니다.

## 1. health 코드로 노드 상태 읽기

`curl -s -o /dev/null -w '%{http_code}\n' $VAULT_ADDR/v1/sys/health`

| 코드 | 뜻 |
| --- | --- |
| `200` | 초기화·unseal된 active 노드 |
| `429` | unseal된 standby |
| `472` / `473` | DR secondary / performance standby (Enterprise) |
| `474` | standby인데 active 노드에 연결되지 않음 (리더 없음) |
| `501` | 아직 init 안 됨 |
| `503` | sealed |

로드 밸런서 health check는 보통 `200`만 정상으로 봅니다. standby도 정상으로 보려면 `?standbyok=true`를 붙입니다.

## 2. 증상별 첫 명령

| 증상 | 먼저 칠 명령 | 강의 |
| --- | --- | --- |
| 모든 요청 503 | `vault status` → `Sealed true`면 unseal 또는 auto-unseal 설정 확인 | [01](../shared/lessons/01-seal-unseal.md) |
| 특정 앱만 403 | `vault token lookup`(토큰 유효?) → `vault token capabilities <경로>` | [02](../shared/lessons/02-auth-policy-token.md) |
| 대소문자만 다른 경로가 403 | 2.2.2부터 deny 규칙은 대소문자를 무시해 매칭 | [02](../shared/lessons/02-auth-policy-token.md) |
| KV 쓰기 400 `check-and-set` | `vault kv metadata get <경로>`로 현재 버전 확인 후 그 버전으로 cas | [03](../shared/lessons/03-kv-v2.md) |
| DB 계정이 안 지워지고 쌓임 | `vault list sys/leases/lookup/database/creds/<role>` → `vault lease revoke -prefix` | [04](../shared/lessons/04-leases-dynamic-db.md) |
| 옛 암호문 복호화 실패 | `vault read transit/keys/<키>`의 `min_decryption_version` | [05](../shared/lessons/05-transit.md) |
| 인증서 검증 실패 | `openssl verify -CAfile <root> -untrusted <중간> <인증서>`, CRL 확인 | [06](../shared/lessons/06-pki.md) |
| 모든 요청 500 `internal error`, health는 200 | audit 장치 기록 실패 (디스크 가득, socket 수신 측 중단) | [07](../shared/lessons/07-audit-agent.md) |
| 쓰기만 실패 | `vault operator raft list-peers` → 과반이 살아 있나, `vault operator raft autopilot state` | [08](../shared/lessons/08-raft-ha-snapshot.md) |
| 조각을 다시 나누고 싶음 | `vault operator rekey -init ...` | [01](../shared/lessons/01-seal-unseal.md) |
| `enterprise-only feature` 오류 | Community에 없는 기능 (namespace, Transit ML-DSA 등) | [Vault 안내](README.md) |
| 컨테이너가 mlock 오류로 기동 실패 | 2.0.2부터 이미지에 `IPC_LOCK` 없음 → `--cap-add IPC_LOCK` 또는 `disable_mlock = true` | [01](../shared/lessons/01-seal-unseal.md) |

## 3. 백업 한 줄

```bash
curl -s -H "X-Vault-Token: $VAULT_TOKEN" "$VAULT_ADDR/v1/sys/storage/raft/snapshot" -o "backup-$(date +%F).snap"
```

Community에는 자동 스냅샷이 없으므로(Enterprise 기능) cron으로 위 명령을 돌립니다. 복원 절차는 [08강](../shared/lessons/08-raft-ha-snapshot.md)에 있습니다.
