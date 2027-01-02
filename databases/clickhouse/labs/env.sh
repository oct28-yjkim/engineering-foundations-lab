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

# ---- LAB 표준 함수 (foundations/lab-standard.md) ----
CH_COMPOSE_FILE="${CH_COMPOSE_FILE:-databases/clickhouse/compose.yaml}"

# 기동, Healthy 대기, seed(lab.events 50만 행) 확인. 두 번 불러도 안전합니다.
lab_up() {
  local out n i
  out="$(docker compose -f "$CH_COMPOSE_FILE" up -d --wait clickhouse 2>&1)" || { echo "$out"; echo "FAIL: clickhouse 기동 실패"; return 1; }
  for i in $(seq 1 60); do
    n="$(chq "SELECT count() FROM lab.events" 2>/dev/null)"
    [ "$n" = "500000" ] && break
    sleep 1
  done
  [ "$n" = "500000" ] || { echo "FAIL: seed 확인 실패(lab.events: $n)"; return 1; }
  echo "준비 완료: ClickHouse $(chq "SELECT version()"), lab.events ${n}행"
}

# 컨테이너·볼륨·네트워크를 모두 지웁니다.
lab_down() {
  docker compose -f "$CH_COMPOSE_FILE" down -v --remove-orphans >/dev/null 2>&1
  local left
  left="$(docker ps -aq --filter label=com.docker.compose.project=engineering-foundations-clickhouse-lab)$(docker volume ls -q --filter label=com.docker.compose.project=engineering-foundations-clickhouse-lab)"
  [ -z "$left" ] && echo "남은 것 없음: 컨테이너·볼륨 삭제됨" || echo "남은 것: $left"
}

# seed 행 수, 쓰기·읽기, 오류 응답을 확인합니다.
lab_check() {
  local n
  n="$(chq "SELECT count() FROM lab.events" 2>&1)" || { echo "FAIL: HTTP 8123 접속 실패: $n"; return 1; }
  [ "$n" = "500000" ] || { echo "FAIL: lab.events 행 수가 500000이 아님: $n"; return 1; }
  chq "CREATE TABLE IF NOT EXISTS lab.lab_check (x UInt8) ENGINE = Memory" >/dev/null || { echo "FAIL: CREATE 실패"; return 1; }
  chq "INSERT INTO lab.lab_check VALUES (1)" >/dev/null
  n="$(chq "SELECT count() FROM lab.lab_check")"; chq "DROP TABLE lab.lab_check" >/dev/null
  [ "$n" = "1" ] || { echo "FAIL: 쓰기·읽기 불일치: $n"; return 1; }
  echo "OK: lab.events 500000행, 쓰기·읽기 정상"
}
