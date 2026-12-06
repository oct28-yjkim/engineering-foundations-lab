#!/usr/bin/env bash
# CS25 LAB 환경. 저장소 루트에서: source ai-models/cs25/labs/env.sh
# Ubuntu·Amazon Linux 공용. python3 표준 라이브러리만 사용(설치 없음).
CS25_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export CS25_LAB
cs25() { python3 "$CS25_LAB/cs25.py" "$@"; }
command -v python3 >/dev/null || echo "python3가 필요합니다 (Ubuntu: sudo apt-get install -y python3, AL2023: sudo dnf install -y python3)"

# 공통 LAB 함수(foundations/lab-standard.md). 서버·컨테이너가 없어 up/down은 준비 확인과 안내만 합니다.
lab_up() {
  command -v python3 >/dev/null || { echo "FAIL: python3 없음"; return 1; }
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' \
    || { echo "FAIL: python3 3.10 이상 필요(지금 $(python3 -V 2>&1))"; return 1; }
  echo "준비 완료: $(python3 -V 2>&1), cs25 명령 사용 가능"
}
lab_down() { echo "정리할 리소스 없음(파일·컨테이너를 만들지 않음)"; }
lab_check() {
  local out
  out=$(cs25 zero 2>&1) || { echo "FAIL: cs25 zero 실행 실패"; return 1; }
  grep -q "ZeRO-3(FSDP)" <<<"$out" || { echo "FAIL: ZeRO 표에 ZeRO-3 행이 없음"; return 1; }
  out=$(cs25 tp 2>&1) || { echo "FAIL: cs25 tp 실행 실패"; return 1; }
  echo "OK: ZeRO 메모리 표·텐서 병렬 검산 정상"
}
