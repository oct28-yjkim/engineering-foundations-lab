#!/usr/bin/env bash
# Amplitude LAB 환경. 저장소 루트에서: source product-analytics/amplitude/labs/env.sh
# Ubuntu·Amazon Linux 공용 bash. python3 표준 라이브러리 + (웹 controller 테스트) Node 18 이상. 규격: foundations/lab-standard.md
AMP_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export AMP_LAB

# lab_up: 도구 확인(네트워크·키 없음, 실제 전송은 http-lab.md 2절에서 직접 선택)
lab_up() {
  command -v python3 >/dev/null || { echo "FAIL: python3 없음"; return 1; }
  command -v node >/dev/null || echo "참고: node가 없으면 웹 controller 테스트(browser/test_core.mjs)는 건너뜁니다"
  echo "준비 완료: $(python3 -V 2>&1)$(command -v node >/dev/null && echo ", node $(node --version)")"
}
# lab_down: 만드는 파일·컨테이너가 없음. 테스트 프로젝트에 보낸 이벤트는 되돌릴 수 없으므로 정리 대상이 아님
lab_down() { echo "정리할 로컬 리소스 없음(Amplitude에 보낸 이벤트는 삭제되지 않음)"; }
# lab_check: 합성 원장 계약(10건, 4→3→2, 네트워크 0) + 웹 controller 테스트
lab_check() {
  local out
  out=$(python3 -B "$AMP_LAB/http_lab.py" --plan 2>&1) || { echo "FAIL: http_lab.py --plan 실패"; return 1; }
  python3 -c 'import json,sys; d=json.load(sys.stdin); e=d["expected"]; sys.exit(0 if (len(d["events"]), e["ordered_funnel_users"], d["network_calls"]) == (10, [4,3,2], 0) else 1)' <<<"$out" \
    || { echo "FAIL: 합성 원장이 10건·4→3→2·네트워크 0이 아님"; return 1; }
  if command -v node >/dev/null; then
    node --test "$AMP_LAB/browser/test_core.mjs" >/dev/null 2>&1 || { echo "FAIL: browser/test_core.mjs 실패"; return 1; }
  fi
  echo "OK: 합성 원장 계약·웹 controller 테스트 정상"
}
