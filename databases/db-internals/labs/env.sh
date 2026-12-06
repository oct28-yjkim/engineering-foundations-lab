#!/usr/bin/env bash
# DB 내부 구조 LAB 환경. 저장소 루트에서: source databases/db-internals/labs/env.sh
# Ubuntu·Amazon Linux 공용. python3 표준 라이브러리만 사용(설치 없음).
DBI_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export DBI_LAB
dbi() { python3 "$DBI_LAB/dbi.py" "$@"; }
command -v python3 >/dev/null || echo "python3가 필요합니다 (Ubuntu: sudo apt-get install -y python3, AL2023: sudo dnf install -y python3)"

# LAB 표준 함수(foundations/lab-standard.md). 서버가 없으므로 up/down은 확인만 합니다.
lab_up() {
  command -v python3 >/dev/null || { echo "FAIL: python3 없음"; return 1; }
  python3 -c 'import sqlite3' || { echo "FAIL: python3 sqlite3 모듈 없음"; return 1; }
  echo "dbi 준비 완료: $(python3 --version)"
}
lab_down() {
  echo "정리할 리소스 없음(파일·컨테이너를 만들지 않음)"
}
lab_check() {
  local out
  out="$(dbi btree --order 4 2>&1)" || { echo "FAIL: dbi btree 실행 실패"; return 1; }
  grep -q "루트 분할" <<<"$out" || { echo "FAIL: dbi btree 출력에 루트 분할이 없음"; return 1; }
  out="$(dbi sql 2>&1)" || { echo "FAIL: dbi sql(sqlite3) 실행 실패"; return 1; }
  echo "OK: dbi btree·sql 동작"
}
