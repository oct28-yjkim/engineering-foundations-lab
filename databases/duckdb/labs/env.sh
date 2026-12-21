#!/usr/bin/env bash
# DuckDB LAB 환경. 저장소 루트에서: source databases/duckdb/labs/env.sh
# Ubuntu·Amazon Linux 공용. 서버·Docker 없이 duckdb CLI(와 선택으로 Python 패키지)만 씁니다.
DUCKDB_COURSE_LABS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export DUCKDB_COURSE_LABS
export DUCKDB_LAB="${DUCKDB_LAB:-$HOME/duckdb-lab}"   # 실습 작업 폴더

# 작업 폴더를 만들고 스크립트를 복사한 뒤 shop.duckdb(주문 100만 건)를 만듭니다. 두 번 불러도 안전합니다.
lab_up() {
  command -v duckdb >/dev/null || { echo "FAIL: duckdb CLI 없음 — labs/README.md 1단계"; return 1; }
  mkdir -p "$DUCKDB_LAB" || return 1
  touch "$DUCKDB_LAB/.efl-duckdb-lab"                 # lab_down이 지워도 되는 폴더라는 표식
  cp "$DUCKDB_COURSE_LABS"/setup.sql "$DUCKDB_COURSE_LABS"/*.py "$DUCKDB_LAB"/
  if [ ! -f "$DUCKDB_LAB/shop.duckdb" ]; then
    (cd "$DUCKDB_LAB" && duckdb -bail shop.duckdb < setup.sql >/dev/null) || { echo "FAIL: setup.sql 실패"; return 1; }
  fi
  echo "준비 완료: $DUCKDB_LAB/shop.duckdb ($(duckdb --version | cut -d' ' -f1))"
}

# 작업 폴더를 통째로 지웁니다(lab_up이 만든 표식이 있을 때만).
lab_down() {
  if [ -f "$DUCKDB_LAB/.efl-duckdb-lab" ]; then
    rm -rf "$DUCKDB_LAB"
  fi
  [ -e "$DUCKDB_LAB" ] && echo "남은 것: $DUCKDB_LAB (lab_up이 만든 폴더가 아니라 지우지 않음)" || echo "남은 것 없음: $DUCKDB_LAB 삭제됨"
}

# 데이터 행 수와 파일 쓰기·읽기를 확인합니다.
lab_check() {
  local n
  n="$(cd "$DUCKDB_LAB" 2>/dev/null && duckdb -readonly -csv -noheader shop.duckdb -c "SELECT count(*) FROM orders" 2>&1)" \
    || { echo "FAIL: shop.duckdb를 열 수 없음: $n"; return 1; }
  [ "$n" = "1000000" ] || { echo "FAIL: orders 행 수가 1000000이 아님: $n"; return 1; }
  echo "OK: orders 1000000행"
}
