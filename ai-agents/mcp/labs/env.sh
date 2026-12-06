#!/usr/bin/env bash
# MCP LAB 환경. 저장소 루트에서: source ai-agents/mcp/labs/env.sh
# Ubuntu·Amazon Linux 공용 bash. 실제 SDK 실습은 별도 venv(lab-workspaces/, gitignore)에 mcp==2.3.0을 설치합니다.
# 규격: foundations/lab-standard.md
MCP_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MCP_REPO="$(cd "$MCP_LAB/../../.." && pwd)"
export MCP_LAB MCP_REPO
export MCP_SDK_VERSION="${VERSION_MCP:-2.3.0}"
export MCP_VENV="${MCP_VENV:-$MCP_REPO/lab-workspaces/mcp-sdk-$MCP_SDK_VERSION}"

# 1회 설치: 별도 venv + 공식 Python SDK(wheel만, 전역 설치 없음). 이미 같은 버전이 있으면 건너뜀
mcp_setup() {
  command -v python3 >/dev/null || { echo "python3 필요 (Ubuntu: sudo apt-get install -y python3 python3-venv, AL2023: sudo dnf install -y python3)"; return 1; }
  if "$MCP_VENV/bin/python" -c "import importlib.metadata as m, sys; sys.exit(0 if m.version('mcp') == '$MCP_SDK_VERSION' else 1)" 2>/dev/null; then
    echo "이미 설치됨: mcp $MCP_SDK_VERSION ($MCP_VENV)"; return 0
  fi
  [ -x "$MCP_VENV/bin/python" ] || python3 -m venv "$MCP_VENV" || return 1
  "$MCP_VENV/bin/python" -m pip --isolated --disable-pip-version-check install -q \
    --index-url https://pypi.org/simple --only-binary=:all: -r "$MCP_LAB/requirements-sdk.txt" || return 1
  echo "설치 완료: mcp $MCP_SDK_VERSION ($MCP_VENV)"
}

mcpy() { "$MCP_VENV/bin/python" "$@"; }   # SDK venv의 python

# 공통 LAB 함수
# lab_up: SDK venv 준비 + 의존성 점검(서버는 시작하지 않음)
lab_up() {
  mcp_setup || { echo "FAIL: SDK 설치 실패"; return 1; }
  mcpy -B "$MCP_LAB/sdk_lab.py" --check | grep -q '"ready": true' || { echo "FAIL: sdk_lab.py --check 가 ready=true가 아님"; return 1; }
  echo "준비 완료: SDK $MCP_SDK_VERSION, protocol 2026-07-28"
}
# lab_down: stdio 서버는 실행이 끝나면 함께 종료되어 남는 프로세스가 없음. venv는 남김(지우려면 MCP_PURGE=1)
lab_down() {
  [ "${MCP_PURGE:-0}" = 1 ] && rm -rf "$MCP_VENV"
  local left; left=$(pgrep -f "$MCP_LAB/sdk_server.py" | wc -l)
  echo "남은 sdk_server 프로세스 ${left}개$([ -d "$MCP_VENV" ] && echo ", venv $MCP_VENV 은 남김")"
}
# lab_check: 실제 SDK client가 stdio 서버를 띄워 10개 검사를 통과하는지
lab_check() {
  local out n
  out=$(mcpy -B "$MCP_LAB/sdk_lab.py" --run-local 2>&1) || { echo "FAIL: sdk_lab.py --run-local 종료 코드 $?"; echo "$out" | tail -3; return 1; }
  n=$(python3 -c 'import json,sys; print(len(json.load(sys.stdin)["checks"]))' <<<"$out" 2>/dev/null)
  [ "$n" = 10 ] || { echo "FAIL: 통과한 검사 ${n:-0}개(기대 10개)"; return 1; }
  echo "OK: 실제 SDK stdio 검사 10개 통과"
}
