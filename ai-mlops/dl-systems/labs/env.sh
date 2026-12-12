#!/usr/bin/env bash
# CMU 10-414 DL 시스템 LAB 환경. 저장소 루트에서: source ai-mlops/dl-systems/labs/env.sh
# Ubuntu·Amazon Linux 공용. python3 + numpy만 필요(GPU·인터넷 다운로드 없음).
DLS_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export DLS_LAB
dls() { python3 "$DLS_LAB/dls.py" "$@"; }
command -v python3 >/dev/null || echo "python3가 필요합니다 (Ubuntu: sudo apt-get install -y python3, AL2023: sudo dnf install -y python3)"
python3 -c "import numpy" 2>/dev/null || echo "numpy가 필요합니다: python3 -m pip install --user numpy==2.5.3 (Ubuntu 24.04는 sudo apt-get install -y python3-numpy)"

# LAB 표준 함수(foundations/lab-standard.md). 서버·작업 파일이 없어 up/down은 의존성 확인과 임시 파일 정리만 합니다.
lab_up() {
  command -v python3 >/dev/null || { echo "FAIL: python3 없음"; return 1; }
  python3 -c "import numpy" 2>/dev/null || { echo "FAIL: numpy 없음 (python3 -m pip install numpy==2.5.3)"; return 1; }
  echo "준비됨: python3 $(python3 -c 'import platform; print(platform.python_version())'), numpy $(python3 -c 'import numpy; print(numpy.__version__)')"
}
lab_down() { find "$DLS_LAB" -name __pycache__ -type d -prune -exec rm -rf {} +; echo "정리 완료: 남은 리소스 없음(서버·컨테이너를 만들지 않음)"; }
lab_check() {
  local out
  out=$(python3 "$DLS_LAB/gradcheck.py" 2>&1) || { echo "FAIL: gradcheck 실패 — $(echo "$out" | tail -1)"; return 1; }
  echo "$out" | grep -q '^통과 20/20' || { echo "FAIL: gradcheck $(echo "$out" | tail -1)"; return 1; }
  dls backprop >/dev/null 2>&1 || { echo "FAIL: dls backprop 실행 오류"; return 1; }
  echo "OK: gradcheck 20/20, dls backprop"
}
