# OpenBao 진단 빠른 표

[코스 홈](../README.md) · [OpenBao 안내](README.md) · [제품 비교](../shared/comparison.md)

장애가 났을 때 증상에서 출발해 어떤 명령을 먼저 칠지 정리했습니다. 자세한 원리와 LAB은 오른쪽 강의에 있습니다. 명령은 `BAO_ADDR`·`BAO_TOKEN`이 설정된 셸 기준입니다.

## 1. health 코드로 노드 상태 읽기

`curl -s -o /dev/null -w '%{http_code}\n' $BAO_ADDR/v1/sys/health`

| 코드 | 뜻 |
| --- | --- |
| `200` | 초기화·unseal된 active 노드 |
| `429` | unseal된 standby. 리더가 없어도 429이고, 읽기는 standby가 자기 사본으로 계속 응답 |
| `501` | 아직 init 안 됨 |
| `503` | sealed |

로드 밸런서 health check는 보통 `200`만 정상으로 봅니다. standby도 정상으로 보려면 `?standbyok=true`를 붙입니다.

## 2. 증상별 첫 명령

| 증상 | 먼저 칠 명령 | 강의 |
| --- | --- | --- |
| 모든 요청 503 | `bao status` → `Sealed true`면 unseal 또는 auto-unseal 설정 확인 | [01](../shared/lessons/01-seal-unseal.md) |
| 특정 앱만 403 | `bao token lookup`(토큰 유효?) → `bao token capabilities <경로>` | [02](../shared/lessons/02-auth-policy-token.md) |
| KV 쓰기 400 `check-and-set` | `bao kv metadata get <경로>`로 현재 버전 확인 후 그 버전으로 cas | [03](../shared/lessons/03-kv-v2.md) |
| DB 계정이 안 지워지고 쌓임 | `bao list sys/leases/lookup/database/creds/<role>` → `bao lease revoke -prefix` | [04](../shared/lessons/04-leases-dynamic-db.md) |
| 옛 암호문 복호화 실패 | `bao read transit/keys/<키>`의 `min_decryption_version` | [05](../shared/lessons/05-transit.md) |
| 인증서 검증 실패 | `openssl verify -CAfile <root> -untrusted <중간> <인증서>`, CRL 확인 | [06](../shared/lessons/06-pki.md) |
| 모든 요청 500 `internal error`, health는 200 | audit 장치 기록 실패 (디스크 가득, 파일 경로 문제) | [07](../shared/lessons/07-audit-agent.md) |
| 쓰기만 실패 | `bao operator raft list-peers` → 과반이 살아 있나, `bao operator raft autopilot state` | [08](../shared/lessons/08-raft-ha-snapshot.md) |
| audit 장치를 바꾸고 싶음 | 설정 파일 `audit` 블록 수정 후 `kill -HUP` (API로 켜면 400) | [07](../shared/lessons/07-audit-agent.md) |
| 조각을 다시 나누고 싶음 | `bao operator rotate-keys -init ...` (토큰 필요, 옛 `rekey`는 405) | [01](../shared/lessons/01-seal-unseal.md) |
| 기동 시 seal 오류 (`awskms` 등) | 2.7부터 클라우드 KMS seal은 플러그인. 플러그인 설치·등록 여부 | [OpenBao 안내](README.md) |

## 3. 백업 한 줄

```bash
curl -s -H "X-Vault-Token: $BAO_TOKEN" "$BAO_ADDR/v1/sys/storage/raft/snapshot" -o "backup-$(date +%F).snap"
```

OpenBao에는 자동 스냅샷이 없으므로 cron이나 Kubernetes CronJob으로 위 명령을 돌립니다. 복원 절차는 [08강](../shared/lessons/08-raft-ha-snapshot.md)에 있습니다.
