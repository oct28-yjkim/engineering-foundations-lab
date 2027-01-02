#!/usr/bin/env bash
# 같은 요청 묶음을 OpenBao와 Vault dev 서버에 차례로 보내 결과를 나란히 보여 줍니다.
# 사용법: 저장소 루트에서  bash secrets-management/shared/labs/compare.sh
set -u
probe() {  # 같은 요청 묶음을 현재 PRODUCT에 보내고 결과를 한 줄씩 출력
  echo "version            $(api GET sys/health | jq -r .version)"
  echo "mounts             $(api GET sys/mounts | jq -r '.data | keys | join(",")')"
  echo "token_prefix       $(api POST auth/token/create '{"ttl":"5m"}' | jq -r '.auth.client_token | split(".")[0]')"
  echo "namespaces         $(code POST sys/namespaces/t '{}')"
  echo "audit_via_api      $(code POST sys/audit/f '{"type":"file","options":{"file_path":"/tmp/a.log"}}')"
  cli secrets enable transit >/dev/null 2>&1
  echo "transit_mldsa      $(code POST transit/keys/pq '{"type":"mldsa-44"}')/$(code POST transit/keys/pq2 '{"type":"ml-dsa","parameter_set":"44"}')"
  echo "kv_write           $(code POST secret/data/a '{"data":{"k":"v"}}')"
}
for p in openbao vault; do
  ( export PRODUCT=$p LAB_PORT=8293 LAB_NAME=cmp-$p
    source secrets-management/shared/labs/env.sh; lab_up >/dev/null; probe > /tmp/cmp-$p.txt; lab_down >/dev/null )
done
paste /tmp/cmp-openbao.txt /tmp/cmp-vault.txt | awk -F'\t' '{split($1,a,/ +/); split($2,b,/ +/); printf "%-14s | %-40s | %s\n", a[1], a[2], b[2]}'
