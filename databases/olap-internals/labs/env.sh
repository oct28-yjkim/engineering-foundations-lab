# 15-721 OLAP 내부 구조 코스 LAB 공통 함수. 저장소 루트에서: source databases/olap-internals/labs/env.sh
# 필요한 것: duckdb CLI, curl, python3, (ClickHouse LAB) docker compose
OLAP_LABS=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
export OLAP_WORK=${OLAP_WORK:-$HOME/olap-lab}     # 실습 데이터 폴더 (DuckDB 파일, Parquet)
CH_URL=${CH_URL:-http://127.0.0.1:18123}
CH_USER=lab; CH_PASS=lab_password; CH_DB=lab

# duckdb를 실습 DB 파일로 실행. 에이전트용 출력 모드는 끕니다.
_duck() { (cd "$OLAP_WORK" && env -u AI_AGENT -u CLAUDECODE duckdb "$@"); }

# dq "SQL"           실습 DB(olap.duckdb)에서 SQL 실행, 표로 출력
dq()  { _duck olap.duckdb -c "$1"; }
# dqt "SQL"          실행 시간(real·user)까지 출력
dqt() { _duck olap.duckdb -c ".timer on" -c "$1"; }
# dqm "SQL"          빈 메모리 DB에서 실행 (테이블을 새로 만드는 실험용)
dqm() { _duck -c "$1"; }

# 실습 데이터 생성: sales 500만 행 등 + Parquet 내보내기 (4코어 기준 약 5초)
olap_data() { mkdir -p "$OLAP_WORK/data" && touch "$OLAP_WORK/.efl-olap-lab" && _duck olap.duckdb < "$OLAP_LABS/setup.sql"; }

# ClickHouse 서버 시작/종료
olap_up()   { docker compose -f "$OLAP_LABS/compose.yaml" up -d --wait; }
olap_down() { lab_down; }   # 옛 이름(별칭)

# chq "SQL" [URL 파라미터...]   예) chq "SELECT 1" max_threads=1
chq() {
  local sql=$1; shift
  local qs="database=$CH_DB" p
  for p in "$@"; do qs="$qs&$p"; done
  curl -sS --noproxy '*' -u "$CH_USER:$CH_PASS" "$CH_URL/?$qs" --data-binary "$sql"
}
# chqz "SQL"   서버가 zstd로 압축해서 보낸 응답(바이트 그대로). 전송량 비교용
chqz() {
  curl -sS --noproxy '*' -u "$CH_USER:$CH_PASS" -H 'Accept-Encoding: zstd' \
    "$CH_URL/?database=$CH_DB&enable_http_compression=1" --data-binary "$1"
}
# cht "SQL" [파라미터...]   서버가 잰 실행 시간(ms)·읽은 행·메모리를 함께 출력
cht() {
  local id; id=$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')
  chq "$1" "query_id=$id" "${@:2}" > /dev/null
  chq "SYSTEM FLUSH LOGS" > /dev/null
  chq "SELECT query_duration_ms AS ms, read_rows, formatReadableSize(read_bytes) AS read,
              formatReadableSize(memory_usage) AS mem
       FROM system.query_log WHERE query_id = '$id' AND type = 'QueryFinish'
       FORMAT PrettyCompactNoEscapes"
}
# ClickHouse에 sales 등 4개 테이블 적재 (DuckDB가 만든 Parquet에서)
olap_ch_load() {
  local t
  for t in stores products sales edges; do
    chq "DROP TABLE IF EXISTS $t"
  done
  chq "CREATE TABLE stores ENGINE = MergeTree ORDER BY store_id AS SELECT * FROM file('olap/stores.parquet')"
  chq "CREATE TABLE products ENGINE = MergeTree ORDER BY product_id AS SELECT * FROM file('olap/products.parquet')"
  chq "CREATE TABLE sales ENGINE = MergeTree ORDER BY (sale_date, store_id) AS SELECT * FROM file('olap/sales.parquet')"
  chq "CREATE TABLE edges ENGINE = MergeTree ORDER BY (src, dst) AS SELECT * FROM file('olap/edges.parquet')"
  chq "SELECT table, sum(rows) AS rows FROM system.parts WHERE database = 'lab' AND active GROUP BY table ORDER BY table"
}

# 표준 라이브러리만 쓰는 축소판 실험 (python3 olap.py --help)
olap() { python3 -I "$OLAP_LABS/olap.py" "$@"; }

# ---- LAB 표준 함수 (foundations/lab-standard.md) ----
# 데이터 생성(없을 때만) → ClickHouse 기동 → 적재(없을 때만). 두 번 불러도 안전합니다.
lab_up() {
  command -v duckdb >/dev/null || { echo "FAIL: duckdb CLI 없음 — labs/README.md 2단계"; return 1; }
  if [ ! -f "$OLAP_WORK/olap.duckdb" ] || [ ! -f "$OLAP_WORK/data/sales.parquet" ]; then
    olap_data >/dev/null || { echo "FAIL: olap_data 실패"; return 1; }
  fi
  local out
  out="$(olap_up 2>&1)" || { echo "$out"; echo "FAIL: ClickHouse 기동 실패"; return 1; }
  if [ "$(chq "SELECT count() FROM sales" 2>/dev/null)" != "5000000" ]; then
    olap_ch_load >/dev/null || { echo "FAIL: olap_ch_load 실패"; return 1; }
  fi
  chq "SELECT table, sum(rows) AS rows FROM system.parts WHERE database = 'lab' AND active
       AND table IN ('edges', 'products', 'sales', 'stores') GROUP BY table ORDER BY table"
}

# ClickHouse 컨테이너·볼륨과 실습 폴더($OLAP_WORK, lab_up이 만든 경우만)를 지웁니다.
lab_down() {
  OLAP_WORK="$OLAP_WORK" docker compose -f "$OLAP_LABS/compose.yaml" down -v --remove-orphans >/dev/null 2>&1
  [ -f "$OLAP_WORK/.efl-olap-lab" ] && rm -rf "$OLAP_WORK"
  local left
  left="$(docker ps -aq --filter label=com.docker.compose.project=olap-internals-lab)$(docker volume ls -q --filter label=com.docker.compose.project=olap-internals-lab)"
  [ -z "$left" ] && echo "남은 것 없음: 컨테이너·볼륨 삭제, $OLAP_WORK $( [ -e "$OLAP_WORK" ] && echo '남음(직접 만든 폴더)' || echo '삭제')" || echo "남은 것: $left"
}

# 두 엔진의 sales 행 수가 같은지 확인합니다.
lab_check() {
  local d c
  d="$(_duck -readonly -csv -noheader olap.duckdb -c "SELECT count(*) FROM sales" 2>&1)" || { echo "FAIL: DuckDB olap.duckdb 열기 실패: $d"; return 1; }
  c="$(chq "SELECT count() FROM sales" 2>&1)" || { echo "FAIL: ClickHouse 접속 실패: $c"; return 1; }
  [ "$d" = "5000000" ] && [ "$c" = "5000000" ] || { echo "FAIL: sales 행 수 불일치(DuckDB $d, ClickHouse $c)"; return 1; }
  echo "OK: DuckDB·ClickHouse sales 5000000행"
}
