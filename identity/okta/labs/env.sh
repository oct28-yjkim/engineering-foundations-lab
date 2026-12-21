#!/usr/bin/env bash
# Okta 코스 LAB 환경. 저장소 루트에서: source identity/okta/labs/env.sh && lab_up
# Ubuntu·Amazon Linux 2023 공용 bash. 규격: foundations/lab-standard.md
#
# 기본 LAB은 Okta 대신 로컬 IdP(Keycloak, realm efl)와 앱 쪽 서버 3개(SCIM·보고서 API·이벤트 훅)를 씁니다.
# 같은 동작을 실제 Okta에서 해 보는 블록은 OKTA_ORG_URL·OKTA_API_TOKEN을 넣고 okta 함수로 실행합니다.
OKTA_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OKTA_REPO="$(cd "$OKTA_LAB/../../.." && pwd)"
export OKTA_LAB OKTA_REPO
export OKTA_KC_IMAGE="keycloak/keycloak:${VERSION_KEYCLOAK:-26.8.2}"
export OKTA_KC_NAME="efl-okta-kc"
export OKTA_LAB_IDP="http://127.0.0.1:18080/realms/efl"
export OKTA_LAB_RUN="${OKTA_LAB_RUN:-${TMPDIR:-/tmp}/efl-okta}"
export OKTA_VENV="${OKTA_VENV:-$OKTA_REPO/lab-workspaces/okta-venv}"
export OKTA_LAB_SCIM_TOKEN="scim-lab-token" OKTA_LAB_HOOK_SECRET="hook-lab-secret"
IDP="$OKTA_LAB_IDP"
OIDC="$IDP/protocol/openid-connect"
SCIM="http://127.0.0.1:18081/scim/v2"
API="http://127.0.0.1:18082"
HOOK="http://127.0.0.1:18083"
mkdir -p "$OKTA_LAB_RUN"

# 1회 설치: 별도 venv(lab-workspaces/, gitignore)에 cryptography·signxml(SAML 서명 검증)
okta_setup() {
  command -v python3 >/dev/null || { echo "python3 필요 (Ubuntu: sudo apt-get install -y python3 python3-venv, AL2023: sudo dnf install -y python3)"; return 1; }
  if "$OKTA_VENV/bin/python" -c "import signxml, cryptography" 2>/dev/null; then return 0; fi
  [ -x "$OKTA_VENV/bin/python" ] || python3 -m venv "$OKTA_VENV" || return 1
  "$OKTA_VENV/bin/python" -m pip --isolated --disable-pip-version-check install -q \
    --index-url https://pypi.org/simple --only-binary=:all: -r "$OKTA_LAB/requirements.txt" || return 1
  echo "설치 완료: $(cd "$OKTA_LAB" && tr '\n' ' ' < requirements.txt)"
}

# 강의 단축 함수 ----------------------------------------------------------------
oidp() { "$OKTA_VENV/bin/python" -B "$OKTA_LAB/idp.py" "$@"; }          # 로그인·JWT·SAML 도구
osrv() { "$OKTA_VENV/bin/python" -B "$OKTA_LAB/servers.py" "$@"; }      # Okta SCIM 흉내 클라이언트
jcurl() { curl --noproxy '*' -s "$@"; }

# kc_token: Keycloak 관리 API 토큰(master realm admin-cli). Okta의 API 토큰 자리
kc_token() {
  jcurl -d grant_type=password -d client_id=admin-cli -d username=admin -d password=admin \
    "http://127.0.0.1:18080/realms/master/protocol/openid-connect/token" | jq -r .access_token
}
# kc METHOD PATH [JSON]: realm efl 관리 API 호출. 본문을 출력하고 실패(4xx·5xx)면 'HTTP 코드'를 덧붙이고 1 반환
kc() {
  local m="$1" p="$2" d="${3:-}" out code
  out=$(jcurl -X "$m" -H "Authorization: Bearer $(kc_token)" -H 'Content-Type: application/json' \
    ${d:+--data "$d"} -w '\n%{http_code}' "http://127.0.0.1:18080/admin/realms/efl$p")
  code="${out##*$'\n'}"; out="${out%$'\n'*}"
  [ -n "$out" ] && printf '%s\n' "$out"
  [ "$code" -lt 400 ] || { echo "HTTP $code"; return 1; }
}
# kc_uid USER: 사용자 이름 → 내부 ID
kc_uid() { kc GET "/users?exact=true&username=$1" | jq -r '.[0].id'; }

# token_cc CLIENT [SCOPE]: 클라이언트 자격 증명으로 액세스 토큰만 출력
token_cc() {
  jcurl -u "$1:$1-secret" -d grant_type=client_credentials ${2:+-d "scope=$2"} "$OIDC/token" | jq -r '.access_token // .error'
}
# token_code FLOW_JSON: authorize가 저장한 인가 코드 + code_verifier를 토큰으로 교환(응답 JSON 전체)
token_code() {
  local f="$1" cid auth
  cid=$(jq -r .client_id "$f")
  if [ "$cid" = "web-app" ]; then auth=(-u "web-app:web-app-secret"); else auth=(-d "client_id=$cid"); fi
  jcurl "${auth[@]}" -d grant_type=authorization_code -d "code=$(jq -r .code "$f")" \
    -d "redirect_uri=$(jq -r .redirect_uri "$f")" -d "code_verifier=$(jq -r .code_verifier "$f")" "$OIDC/token"
}
# api_call TOKEN [METHOD] [PATH]: 보고서 API 호출 → 'HTTP 코드 본문'
api_call() {
  jcurl -X "${2:-GET}" -H "Authorization: Bearer $1" -w ' HTTP %{http_code}\n' "$API${3:-/reports}"
}
api_log() { tail -n "${1:-5}" "$OKTA_LAB_RUN/api.log"; }
# scim_req METHOD PATH [JSON]: 앱의 SCIM 서버를 직접 호출 → '코드 본문'
scim_req() {
  jcurl -X "$1" -H "Authorization: Bearer $OKTA_LAB_SCIM_TOKEN" -H 'Content-Type: application/scim+json' \
    ${3:+--data "$3"} -w ' HTTP %{http_code}\n' "$SCIM$2"
}
scim_users() { jcurl "http://127.0.0.1:18081/_lab/users" | jq -c '.[]'; }
scim_log() { jcurl "http://127.0.0.1:18081/_lab/log" | tail -n "${1:-20}"; }
scim_reset() { jcurl "http://127.0.0.1:18081/_lab/reset" >/dev/null; }
scim_fault() { jcurl "http://127.0.0.1:18081/_lab/fault?mode=${1:-}&count=${2:-0}" | jq -c .; }
hook_log() { tail -n "${1:-5}" "$OKTA_LAB_RUN/hook.log"; }

# 실제 Okta: OKTA_ORG_URL(https://integrator-1234567.okta.com)과 OKTA_API_TOKEN(관리 콘솔 Security › API › Tokens)
# okta METHOD PATH [JSON]
okta() {
  : "${OKTA_ORG_URL:?OKTA_ORG_URL을 넣으세요}" "${OKTA_API_TOKEN:?OKTA_API_TOKEN을 넣으세요}"
  curl -s -X "$1" -H "Authorization: SSWS $OKTA_API_TOKEN" -H 'Accept: application/json' \
    -H 'Content-Type: application/json' ${3:+--data "$3"} "$OKTA_ORG_URL$2"
}

# 앱 쪽 서버 3개(백그라운드). svc_restart api --no-refetch 처럼 옵션을 바꿔 다시 띄울 수 있음
svc_start() {
  local name="$1" port; shift
  case "$name" in scim) port=18081;; api) port=18082;; hook) port=18083;; esac
  if [ -f "$OKTA_LAB_RUN/$name.pid" ] && kill -0 "$(cat "$OKTA_LAB_RUN/$name.pid")" 2>/dev/null; then return 0; fi
  nohup "$OKTA_VENV/bin/python" -B "$OKTA_LAB/servers.py" "$name" --port "$port" "$@" \
    > "$OKTA_LAB_RUN/$name.out" 2>&1 < /dev/null &
  echo $! > "$OKTA_LAB_RUN/$name.pid"
  disown 2>/dev/null
  local i
  for i in $(seq 1 50); do
    jcurl -o /dev/null "http://127.0.0.1:$port/" && return 0
    sleep 0.2
  done
  echo "FAIL: $name 서버가 뜨지 않음 ($OKTA_LAB_RUN/$name.out)"; return 1
}
svc_stop() {
  local name="$1"
  [ -f "$OKTA_LAB_RUN/$name.pid" ] && kill "$(cat "$OKTA_LAB_RUN/$name.pid")" 2>/dev/null
  rm -f "$OKTA_LAB_RUN/$name.pid"
  sleep 0.3
}
svc_restart() { local name="$1"; shift; svc_stop "$name"; svc_start "$name" "$@"; }

kc_ready() { jcurl -o /dev/null -w '%{http_code}' http://127.0.0.1:19000/health/ready 2>/dev/null | grep -q 200; }

# lab_up: venv → Keycloak(realm efl 가져오기) → 앱 쪽 서버 3개. 두 번 불러도 안전
lab_up() {
  command -v docker >/dev/null || { echo "FAIL: docker 필요"; return 1; }
  command -v jq >/dev/null || { echo "FAIL: jq 필요"; return 1; }
  okta_setup || return 1
  if ! docker ps --format '{{.Names}}' | grep -qx "$OKTA_KC_NAME"; then
    docker rm -f "$OKTA_KC_NAME" >/dev/null 2>&1
    docker run -d --name "$OKTA_KC_NAME" --label efl.course=okta \
      -p 127.0.0.1:18080:8080 -p 127.0.0.1:19000:9000 \
      -e KC_BOOTSTRAP_ADMIN_USERNAME=admin -e KC_BOOTSTRAP_ADMIN_PASSWORD=admin -e KC_HEALTH_ENABLED=true \
      -v "$OKTA_LAB/realm:/opt/keycloak/data/import:ro" \
      "$OKTA_KC_IMAGE" start-dev --import-realm >/dev/null || return 1
  fi
  local i
  for i in $(seq 1 90); do kc_ready && break; sleep 2; done
  kc_ready || { echo "FAIL: Keycloak이 준비되지 않음 (docker logs $OKTA_KC_NAME)"; return 1; }
  svc_start scim && svc_start api && svc_start hook || return 1
  echo "준비 완료: IdP $IDP (Keycloak $(docker exec "$OKTA_KC_NAME" /opt/keycloak/bin/kc.sh --version 2>/dev/null | sed -n 's/^Keycloak //p')), SCIM :18081, API :18082, 훅 :18083"
}

# lab_down: 서버 3개 중지, 컨테이너(표식 efl.course=okta) 삭제. 실행 폴더는 남김
lab_down() {
  local n
  for n in scim api hook; do svc_stop "$n"; done
  docker ps -aq --filter label=efl.course=okta | xargs -r docker rm -f >/dev/null
  echo "남은 컨테이너 $(docker ps -aq --filter label=efl.course=okta | wc -l)개, 남은 LAB 서버 $(ls "$OKTA_LAB_RUN"/*.pid 2>/dev/null | wc -l)개"
}

# lab_check: 정상 기능 한 묶음(발견 문서 → 사용자 로그인 → 서비스 토큰 → API → SCIM 할당)
lab_check() {
  kc_ready || lab_up >/dev/null || return 1
  local iss tok fl="$OKTA_LAB_RUN/check-flow.json"
  iss=$(jcurl "$IDP/.well-known/openid-configuration" | jq -r .issuer)
  [ "$iss" = "$IDP" ] || { echo "FAIL: 발견 문서 issuer=$iss"; return 1; }
  oidp authorize --client web-app --user alice --out "$fl" >/dev/null || { echo "FAIL: alice 로그인"; return 1; }
  token_code "$fl" | jq -e .id_token >/dev/null || { echo "FAIL: 인가 코드 교환"; return 1; }
  tok=$(token_cc svc-reports reports:read)
  api_call "$tok" | grep -q 'HTTP 200' || { echo "FAIL: 보고서 API가 svc-reports 토큰을 거부"; return 1; }
  api_call "$(token_cc svc-other)" | grep -q 'HTTP 40[13]' || { echo "FAIL: 범위 없는 토큰이 통과"; return 1; }
  scim_reset
  osrv okta-assign alice >/dev/null && scim_users | grep -q 'alice@example.com' || { echo "FAIL: SCIM 할당"; return 1; }
  scim_reset
  echo "OK: 발견 문서·인가 코드+PKCE·클라이언트 자격 증명·범위 검사·SCIM 할당"
}
