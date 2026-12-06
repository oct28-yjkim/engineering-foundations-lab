#!/usr/bin/env bash
# CME295 LAB 환경. 저장소 루트에서: source ai-models/cme295/labs/env.sh
# Ubuntu·Amazon Linux 공용. python3 표준 라이브러리만 사용(설치 없음).
CME_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export CME_LAB
cme() { python3 "$CME_LAB/cme.py" "$@"; }
command -v python3 >/dev/null || echo "python3가 필요합니다 (Ubuntu: sudo apt-get install -y python3, AL2023: sudo dnf install -y python3)"

# 공통 LAB 함수(foundations/lab-standard.md). 서버·컨테이너가 없어 up/down은 준비 확인과 안내만 합니다.
lab_up() {
  command -v python3 >/dev/null || { echo "FAIL: python3 없음"; return 1; }
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' \
    || { echo "FAIL: python3 3.10 이상 필요(지금 $(python3 -V 2>&1))"; return 1; }
  echo "준비 완료: $(python3 -V 2>&1), cme 명령 사용 가능"
}
lab_down() { echo "정리할 리소스 없음(파일·컨테이너를 만들지 않음)"; }
lab_check() {
  local out
  out=$(cme passk --n 20 --c 3 --k 5 2>&1) || { echo "FAIL: cme passk 실행 실패"; return 1; }
  grep -q "= 0.6009" <<<"$out" || { echo "FAIL: pass@5 추정값이 0.6009가 아님"; return 1; }
  out=$(cme attention 2>&1) || { echo "FAIL: cme attention 실행 실패"; return 1; }
  echo "OK: pass@k 추정·어텐션 표 계산 정상"
}
