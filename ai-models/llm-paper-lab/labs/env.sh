#!/usr/bin/env bash
# LLM 논문 실험 LAB 환경. 저장소 루트에서: source ai-models/llm-paper-lab/labs/env.sh
# Ubuntu·Amazon Linux 공용. python3 표준 라이브러리만 사용(설치 없음). 실험: lab.py(JSON), 강의 보조 계산: paper_checks.py. 규격: foundations/lab-standard.md
LAB_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

# lab_up: python3 확인(서버·컨테이너 없음)
lab_up() {
  command -v python3 >/dev/null || { echo "FAIL: python3 없음 (Ubuntu: sudo apt-get install -y python3, AL2023: sudo dnf install -y python3)"; return 1; }
  python3 -c 'import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)' \
    || { echo "FAIL: python3 3.10 이상 필요(지금 $(python3 -V 2>&1))"; return 1; }
  echo "준비 완료: $(python3 -V 2>&1)"
}
# lab_down: 만드는 파일·컨테이너가 없어 정리할 것이 없음
lab_down() { echo "정리할 리소스 없음(파일·컨테이너를 만들지 않음)"; }
# lab_check: lab.py 실험 6개가 모두 PASS이고 강의 보조 계산(paper_checks.py)이 전부 통과하는지 확인
lab_check() {
  local out pass
  out=$(python3 -B "$LAB_DIR/lab.py" --lab all 2>&1) || { echo "FAIL: lab.py --lab all 종료 코드 $?"; return 1; }
  pass=$(grep -o '"PASS"' <<<"$out" | wc -l)
  [ "$pass" -eq 6 ] || { echo "FAIL: PASS $pass개(기대 6개)"; return 1; }
  out=$(python3 -B "$LAB_DIR/paper_checks.py" all 2>&1) || { echo "FAIL: paper_checks.py all — $(grep '^FAIL' <<<"$out" | head -1)"; return 1; }
  echo "OK: lab.py 실험 6개 PASS, 보조 계산 $(tail -1 <<<"$out")"
}
