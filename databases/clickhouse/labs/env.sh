# ClickHouse 딥다이브 LAB 공통 함수. 저장소 루트에서: source databases/clickhouse/labs/env.sh
# HTTP 인터페이스(8123)만 쓰므로 호스트에 clickhouse-client가 없어도 됩니다. 필요한 것: curl, jq.
CH_URL=${CH_URL:-http://127.0.0.1:8123}
CH_USER=${CH_USER:-lab}
CH_PASS=${CH_PASS:-lab_password}
CH_DB=${CH_DB:-lab}

# chq "SQL" [URL 파라미터...]  예) chq "SELECT 1" query_id=abc max_threads=1
chq() {
  local sql=$1; shift
  local qs="database=$CH_DB" p
  for p in "$@"; do qs="$qs&$p"; done
  curl -sS --noproxy '*' -u "$CH_USER:$CH_PASS" "$CH_URL/?$qs" --data-binary "$sql"
}

# chj "SQL" [URL 파라미터...]  → 한 행에 JSON 객체 하나 (jq로 가공)
chj() { local sql=$1; shift; chq "$sql FORMAT JSONEachRow" "$@"; }

# 쿼리를 구분하는 임의 ID (uuidgen 없는 환경용)
newid() { od -An -N16 -tx1 /dev/urandom | tr -d ' \n'; }

# 방금 실행한 쿼리의 실행 기록(system.query_log) 보기. 사용: qlog <query_id>
qlog() {
  chq "SYSTEM FLUSH LOGS" >/dev/null
  chj "SELECT read_rows, formatReadableSize(read_bytes) AS read_bytes, result_rows,
              query_duration_ms AS ms, formatReadableSize(memory_usage) AS memory
       FROM system.query_log
       WHERE query_id = '$1' AND type = 'QueryFinish'" | jq -c .
}
