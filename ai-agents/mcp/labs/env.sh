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

# 강의 LAB 단축 함수 -------------------------------------------------------
export MCP_PORT="${MCP_PORT:-18765}"
export MCP_URL="http://127.0.0.1:$MCP_PORT/mcp"
MCP_RUN="${TMPDIR:-/tmp}/efl-mcp"
mkdir -p "$MCP_RUN"

# wire: stdio 서버(course_server.py)에 JSON-RPC를 한 줄씩 보내고 주고받은 내용을 출력(표준 입력이 스크립트)
wire() { mcpy -B "$MCP_LAB/mcpwire.py" "$@"; }
# sdkdemo: SDK Client 동작 실습(discover·legacy·cache·mrtr·timeout·errors·noisy)
sdkdemo() { mcpy -B "$MCP_LAB/sdk_demo.py" "$@"; }

# mcp_http_up [--auth] [--public-cache]: Streamable HTTP 서버를 127.0.0.1:$MCP_PORT에 띄움(이미 있으면 새 옵션으로 다시)
mcp_http_up() {
  mcp_http_down >/dev/null
  nohup "$MCP_VENV/bin/python" -B "$MCP_LAB/course_server.py" --http "$MCP_PORT" "$@" \
    > "$MCP_RUN/http.log" 2>&1 < /dev/null &
  echo $! > "$MCP_RUN/http.pid"
  disown 2>/dev/null
  local i
  for i in $(seq 1 50); do
    curl --noproxy '*' -s -o /dev/null "http://127.0.0.1:$MCP_PORT/" && { echo "HTTP 서버 준비: $MCP_URL ${*:-}"; return 0; }
    sleep 0.2
  done
  echo "FAIL: HTTP 서버가 뜨지 않음 ($MCP_RUN/http.log)"; tail -3 "$MCP_RUN/http.log"; return 1
}
mcp_http_down() {
  [ -f "$MCP_RUN/http.pid" ] && kill "$(cat "$MCP_RUN/http.pid")" 2>/dev/null
  rm -f "$MCP_RUN/http.pid"
  local i
  for i in $(seq 1 25); do curl --noproxy '*' -s -o /dev/null "http://127.0.0.1:$MCP_PORT/" || break; sleep 0.2; done
  echo "HTTP 서버 중지"
}

# mbody METHOD [PARAMS_JSON] [ID]: 2026-07-28 요청 본문(JSON-RPC + _meta 봉투)을 만듦
mbody() {
  jq -cn --arg m "$1" --argjson p "${2:-{\}}" --argjson id "${3:-1}" \
    '{jsonrpc:"2.0", id:$id, method:$m, params:($p | ._meta = ((._meta // {}) + {
       "io.modelcontextprotocol/protocolVersion":"2026-07-28",
       "io.modelcontextprotocol/clientCapabilities":{"elicitation":{"form":{}}}}))}'
}

# 출력 줄이기: serverInfo 메타를 빼고, structuredContent가 있으면 같은 내용의 content 텍스트는 뺌
MCP_JQ='del(.result._meta) | if (.result.structuredContent? != null) then del(.result.content) else . end'
# mpost [-t 토큰] [-o Origin] [-n Mcp-Name값] [-v 버전|none] [-a Accept] METHOD [PARAMS_JSON]
#   HTTP POST 한 번. 상태 줄·주요 헤더·본문(JSON 또는 SSE data 줄)을 출력
mpost() {
  local tok="" origin="" name="" ver="2026-07-28" accept="application/json, text/event-stream" opt
  OPTIND=1
  while getopts "t:o:n:v:a:" opt; do
    case $opt in t) tok=$OPTARG;; o) origin=$OPTARG;; n) name=$OPTARG;; v) ver=$OPTARG;; a) accept=$OPTARG;; *) return 2;; esac
  done
  shift $((OPTIND - 1))
  local method=$1 p=${2:-"{}"} body hdr=() h b
  body=$(mbody "$method" "$p") || return 1
  [ -n "$name" ] || name=$(jq -r '.name // .uri // empty' <<<"$p")
  hdr=(-H "Content-Type: application/json" -H "Accept: $accept" -H "Mcp-Method: $method")
  [ "$ver" = none ] || hdr+=(-H "MCP-Protocol-Version: $ver")
  [ -n "$name" ] && hdr+=(-H "Mcp-Name: $name")
  [ -n "$tok" ] && hdr+=(-H "Authorization: Bearer $tok")
  [ -n "$origin" ] && hdr+=(-H "Origin: $origin")
  h=$(mktemp) b=$(mktemp)
  curl --noproxy '*' -s -N -D "$h" -o "$b" "${hdr[@]}" -d "$body" "$MCP_URL"
  awk 'NR==1{sub(/\r$/,""); printf "%s", $0} tolower($1)=="content-type:"{sub(/\r$/,""); printf " | %s", $2}
       END{print ""}' "$h"
  grep -i '^www-authenticate:' "$h" | tr -d '\r'
  if grep -q '^data: ' "$b"; then
    sed -n 's/^data: //p' "$b" | jq -c "$MCP_JQ"
  else
    jq -c "$MCP_JQ" "$b" 2>/dev/null || { cat "$b"; echo; }
  fi
  rm -f "$h" "$b"
}

# 공통 LAB 함수
# lab_up: SDK venv 준비 + 의존성 점검(서버는 시작하지 않음)
lab_up() {
  mcp_setup || { echo "FAIL: SDK 설치 실패"; return 1; }
  mcpy -B "$MCP_LAB/sdk_lab.py" --check | grep -q '"ready": true' || { echo "FAIL: sdk_lab.py --check 가 ready=true가 아님"; return 1; }
  echo "준비 완료: SDK $MCP_SDK_VERSION, protocol 2026-07-28"
}
# lab_down: stdio 서버는 실행이 끝나면 함께 종료되어 남는 프로세스가 없음. venv는 남김(지우려면 MCP_PURGE=1)
lab_down() {
  mcp_http_down >/dev/null
  [ "${MCP_PURGE:-0}" = 1 ] && rm -rf "$MCP_VENV"
  local left; left=$(pgrep -f "$MCP_LAB/(sdk|course)_server.py" | wc -l)
  echo "남은 MCP 서버 프로세스 ${left}개$([ -d "$MCP_VENV" ] && echo ", venv $MCP_VENV 은 남김")"
}
# lab_check: 실제 SDK client가 stdio 서버를 띄워 10개 검사를 통과하는지
lab_check() {
  local out n
  out=$(mcpy -B "$MCP_LAB/sdk_lab.py" --run-local 2>&1) || { echo "FAIL: sdk_lab.py --run-local 종료 코드 $?"; echo "$out" | tail -3; return 1; }
  n=$(python3 -c 'import json,sys; print(len(json.load(sys.stdin)["checks"]))' <<<"$out" 2>/dev/null)
  [ "$n" = 10 ] || { echo "FAIL: 통과한 검사 ${n:-0}개(기대 10개)"; return 1; }
  echo "OK: 실제 SDK stdio 검사 10개 통과"
}
