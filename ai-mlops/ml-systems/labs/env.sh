#!/usr/bin/env bash
# ML 시스템 LAB 환경. 저장소 루트에서: source ai-mlops/ml-systems/labs/env.sh
# Ubuntu·Amazon Linux 공용. python3(3.10+) 표준 라이브러리만 필요합니다.
MLS_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export MLS_LAB
mls() { python3 -B "$MLS_LAB/lab.py" "$@"; }

# LAB 표준 함수(foundations/lab-standard.md). 서버는 lab.py --run이 임시 포트에 띄우고 스스로 닫으므로
# up은 도구 확인, down은 남은 프로세스·캐시가 없는지 확인만 합니다.
lab_up() {
  python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' 2>/dev/null || { echo "FAIL: python3 3.10 이상이 필요합니다"; return 1; }
  echo "준비됨: python3 $(python3 -c 'import platform; print(platform.python_version())')"
}
lab_down() {
  find "$MLS_LAB" -name __pycache__ -type d -prune -exec rm -rf {} +
  if pgrep -f "$MLS_LAB/lab.py" >/dev/null; then echo "FAIL: lab.py 프로세스가 남아 있음"; return 1; fi
  echo "정리 완료: 남은 프로세스·파일 없음"
}
lab_check() {
  local out
  out=$(mls --run 2>&1) || { echo "FAIL: lab.py --run 종료 코드 $? — $(echo "$out" | tail -c 200)"; return 1; }
  echo "$out" | grep -q '"server_closed": true, "status": "PASS"' || { echo "FAIL: PASS·server_closed가 아님"; return 1; }
  echo "$out" | grep -q '"reasons": \["slice_regression:edge"\]' || { echo "FAIL: slice gate가 candidate를 거부하지 않음"; return 1; }
  echo "OK: 실제 loopback HTTP 48요청, 계약 거부 6건 회복, slice gate 거부, rollback 일치, 서버 종료"
}
