# LiteLLM LAB 공용 함수. 저장소 루트에서:  source ai-inference/litellm/labs/env.sh
# Ubuntu 24.04/26.04, Amazon Linux 2023 공용 (bash). Docker + Compose v2 필요. API 키 불필요.

LL_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export LL_LAB
export LL_URL="${LL_URL:-http://127.0.0.1:4000}"
export LITELLM_MASTER_KEY="${LITELLM_MASTER_KEY:-sk-lab-master}"
export LL_KEY="${LL_KEY:-$LITELLM_MASTER_KEY}"     # chat 이 쓰는 키. 가상 키 실습에서 바꿔 끼움
export COMPOSE_PROFILES="${COMPOSE_PROFILES:-}"

_dc() { docker compose -f "$LL_LAB/compose.yaml" "$@"; }

# Proxy 가 요청을 받을 때까지 기다림
ll_wait() {
  for _ in $(seq 120); do
    curl -sf --noproxy '*' "$LL_URL/health/readiness" >/dev/null && { echo "LiteLLM 준비됨 (config: ${LL_CONFIG:-01-basic.yaml})"; return 0; }
    sleep 1
  done
  echo "120초 안에 뜨지 않았습니다: ll_logs 로 원인 확인"; return 1
}

# 사용: lab_up [설정파일] [db] [cache] [obs]   예) lab_up 04-keys.yaml db   (강의의 ll_up과 같음)
lab_up() {
  export LL_CONFIG="${1:-${LL_CONFIG:-01-basic.yaml}}"; shift 2>/dev/null
  local p
  for p in "$@"; do case ",$COMPOSE_PROFILES," in *",$p,"*) ;; *) COMPOSE_PROFILES="${COMPOSE_PROFILES:+$COMPOSE_PROFILES,}$p";; esac; done
  export COMPOSE_PROFILES
  : > "$LL_LAB/.lab.env"
  case ",$COMPOSE_PROFILES," in *",db,"*)
    echo "DATABASE_URL=postgresql://litellm:litellm@postgres:5432/litellm" >> "$LL_LAB/.lab.env" ;; esac
  case ",$COMPOSE_PROFILES," in *",cache,"*)
    printf 'REDIS_HOST=redis\nREDIS_PORT=6379\n' >> "$LL_LAB/.lab.env" ;; esac
  _dc up -d --wait mock-a mock-b vllm-mock $(echo "$COMPOSE_PROFILES" | tr ',' '\n' | sed 's/^db$/postgres/; s/^cache$/redis/; s/^obs$/prometheus/') >/dev/null 2>&1
  _dc up -d --force-recreate litellm >/dev/null 2>&1
  ll_wait
}
ll_up()     { lab_up "$@"; }                       # 옛 이름(강의에서 사용)
ll_config() { ll_up "$1"; }                          # 설정 파일만 바꿔 Proxy 재시작
ll_logs()   { _dc logs litellm --no-log-prefix --tail "${1:-30}"; }
ll_down()   { COMPOSE_PROFILES=db,cache,obs _dc down >/dev/null 2>&1; export COMPOSE_PROFILES=; rm -f "$LL_LAB/.lab.env"; echo "LAB 중지 (DB 볼륨은 남음)"; }
# 컨테이너·볼륨·네트워크를 모두 지우고 남은 것이 없는지 확인 (LAB 표준 lab_down, 옛 이름 ll_reset)
lab_down() {
  COMPOSE_PROFILES=db,cache,obs _dc down -v --remove-orphans >/dev/null 2>&1
  export COMPOSE_PROFILES=; rm -f "$LL_LAB/.lab.env"
  local left
  left=$(docker ps -aq --filter label=com.docker.compose.project=litellm-lab | wc -l)
  [ "$left" = 0 ] || { echo "FAIL: litellm-lab 컨테이너 ${left}개 남음"; return 1; }
  echo "LAB 중지 + DB 볼륨 삭제: litellm-lab 컨테이너·볼륨 없음"
}
ll_reset()  { lab_down; }
# 정상 기능 한 묶음: 준비 상태, 별명 2개 응답, 관리 API 모델 목록 (LAB 표준 lab_check)
lab_check() {
  local out
  # 강의 중간 설정(별명이 다른 config)이거나 꺼져 있으면 기본 설정으로 다시 띄움
  if ! llapi GET /v1/models 2>/dev/null | jq -e '[.data[].id] | index("fast")' >/dev/null 2>&1; then
    lab_up 01-basic.yaml >/dev/null || { echo "FAIL: Proxy를 띄우지 못함(ll_logs로 확인)"; return 1; }
  fi
  out=$(LL_KEY=$LITELLM_MASTER_KEY chat fast "ping")
  case "$out" in HTTP*) echo "FAIL: chat fast — $out"; return 1;; esac
  out=$(LL_KEY=$LITELLM_MASTER_KEY chat smart "ping")
  case "$out" in HTTP*) echo "FAIL: chat smart — $out"; return 1;; esac
  [ "$(llapi GET /v1/models | jq -r '.data | length')" -ge 2 ] 2>/dev/null || { echo "FAIL: /v1/models에 모델이 2개 미만"; return 1; }
  echo "OK: readiness, chat fast·smart, /v1/models"
}

# Proxy 관리 API 호출 (마스터 키). 사용: llapi GET /model/info  |  llapi POST /key/generate '{"models":["fast"]}'
llapi() {
  local method="$1" path="$2" body="${3:-}"
  curl -s --noproxy '*' -X "$method" "$LL_URL$path" -H "Authorization: Bearer $LITELLM_MASTER_KEY" \
    ${body:+-H 'Content-Type: application/json' -d "$body"}
}

# 채팅 한 번. 응답 본문 한 줄 + 처리한 백엔드를 보여 줌.
# 사용: chat 모델 "질문" ['{"추가":"JSON"}']    환경 변수 LL_KEY 로 키 지정
chat() {
  local model="$1" text="$2" extra="${3:-{\}}" hdr body code
  hdr=$(mktemp)
  body=$(jq -nc --arg m "$model" --arg t "$text" --argjson x "$extra" '{model:$m, messages:[{role:"user",content:$t}]} + $x')
  code=$(curl -s --noproxy '*' -o "$hdr.body" -D "$hdr" -w '%{http_code}' "$LL_URL/v1/chat/completions" \
    -H "Authorization: Bearer $LL_KEY" -H 'Content-Type: application/json' -d "$body")
  if [ "$code" = 200 ]; then
    printf '%s | %s | retries=%s fallbacks=%s\n' \
      "$(jq -r '.choices[0].message.content' "$hdr.body")" \
      "$(grep -i '^x-litellm-model-api-base:' "$hdr" | awk '{print $2}' | tr -d '\r')" \
      "$(grep -i '^x-litellm-attempted-retries:' "$hdr" | awk '{print $2}' | tr -d '\r')" \
      "$(grep -i '^x-litellm-attempted-fallbacks:' "$hdr" | awk '{print $2}' | tr -d '\r')"
  else
    printf 'HTTP %s | %s\n' "$code" "$(jq -r '.error.message // .' "$hdr.body" 2>/dev/null | head -c 220)"
  fi
  rm -f "$hdr" "$hdr.body"
}

# 가짜 공급자 조작. 사용: mock a '{"status":500}' | mock b reset | mock v stats
mock() {
  local port
  case "$1" in a) port=8001;; b) port=8002;; v) port=8003;; *) echo "mock a|b|v ..."; return 1;; esac
  case "${2:-stats}" in
    stats) curl -s --noproxy '*' "127.0.0.1:$port/admin/stats" | jq -c '{backend,requests,served,failures,status,latency_ms}' ;;
    reset) curl -s --noproxy '*' -X POST "127.0.0.1:$port/admin/reset" | jq -c '{backend,status}' ;;
    *)     curl -s --noproxy '*' -X POST "127.0.0.1:$port/admin/mode" -d "$2" | jq -c '{backend,status,latency_ms,fail_every,context}' ;;
  esac
}
mock_reset() { mock a reset; mock b reset; mock v reset; }
mock_stats() { mock a; mock b; mock v; }

# Proxy 컨테이너 안의 파이썬으로 LiteLLM SDK 실행 (내 PC에 pip 설치 불필요). 사용: llpy <<'PY' ... PY
llpy() { _dc exec -T litellm python3 - "$@"; }
