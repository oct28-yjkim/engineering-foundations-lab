#!/usr/bin/env bash
# SSB 13개 쿼리를 ClickBench 방식으로 3회씩 실행합니다: 1회차 직전에 ClickHouse 캐시를 비우고(cold),
# 2·3회차 중 빠른 값을 hot으로 봅니다. 결과는 system.query_log의 서버 측 시간과 읽은 행 수입니다.
# 사용: 저장소 루트에서  source databases/clickhouse/labs/env.sh && bash databases/clickhouse/labs/ssb/run.sh [추가 URL 파라미터...]
set -euo pipefail
here=$(dirname "$0")
source "$here/../env.sh"
tag=ssb_$(newid | cut -c1-8)
printf '%-5s %9s %9s %9s %12s\n' query cold_ms hot1_ms hot2_ms read_rows
while IFS=$'\t' read -r name sql; do
  chq "SYSTEM DROP MARK CACHE" >/dev/null
  chq "SYSTEM DROP UNCOMPRESSED CACHE" >/dev/null
  chq "SYSTEM DROP QUERY CONDITION CACHE" >/dev/null 2>&1 || true
  for i in 1 2 3; do
    chq "$sql" "query_id=${tag}_${name}_$i" "use_query_cache=0" "$@" >/dev/null
  done
  chq "SYSTEM FLUSH LOGS" >/dev/null
  chq "SELECT groupArray(query_duration_ms) AS ms, any(read_rows) FROM (
         SELECT query_duration_ms, read_rows FROM system.query_log
         WHERE query_id LIKE '${tag}_${name}_%' AND type = 'QueryFinish' ORDER BY query_id)
       FORMAT TSV" | awk -v n="$name" '{gsub(/[\[\]]/,"",$1); split($1,a,","); printf "%-5s %9s %9s %9s %12s\n", n, a[1], a[2], a[3], $2}'
done < "$here/queries.tsv"
