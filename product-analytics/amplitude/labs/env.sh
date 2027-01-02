#!/usr/bin/env bash
# Amplitude LAB 환경. 저장소 루트에서: source product-analytics/amplitude/labs/env.sh
# Ubuntu·Amazon Linux 공용 bash. 필요: python3, curl, Chrome(또는 Chromium). 규격: foundations/lab-standard.md
#
# 구성: 실제 Browser SDK(npm 패키지 2.47.2, 해시 고정) → 헤드리스 Chrome에서 실행 →
#       로컬 기록 서버(capture_server.py, 127.0.0.1:18091)가 요청을 requests.jsonl에 기록.
#       Amplitude 계정·API 키·외부 전송이 없습니다.
AMP_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
AMP_WORK="${AMP_WORK:-/tmp/efl-amplitude}"
AMP_PORT="${AMP_PORT:-18091}"
AMP_SDK_VERSION="${VERSION_AMPLITUDE_BROWSER:-2.47.2}"
AMP_SDK_SHA1="dbedbbf8d1c36ae4038b6bd5b5ecbf866495c6ef"   # registry.npmjs.org dist.shasum (2.47.2)
export AMP_LAB AMP_WORK AMP_PORT

amp() { python3 -B "$AMP_LAB/amp.py" "$@"; }

amp_chrome() {
  local c
  for c in "${CHROME:-}" google-chrome google-chrome-stable chromium chromium-browser; do
    [ -n "$c" ] && command -v "$c" >/dev/null && { command -v "$c"; return 0; }
  done
  return 1
}

# lab_up: SDK 내려받기(처음 한 번) + 기록 서버 기동. 두 번 불러도 안전.
lab_up() {
  command -v python3 >/dev/null || { echo "FAIL: python3 없음"; return 1; }
  amp_chrome >/dev/null || { echo "FAIL: Chrome 없음 — Ubuntu: sudo apt install -y chromium 또는 google-chrome-stable, AL2023: Google 저장소의 google-chrome-stable"; return 1; }
  mkdir -p "$AMP_WORK/sdk"
  local js="$AMP_WORK/sdk/package/lib/scripts/amplitude-min.umd.js"
  if [ ! -f "$js" ]; then
    local tgz="$AMP_WORK/sdk/analytics-browser-$AMP_SDK_VERSION.tgz"
    curl -fsSL -o "$tgz" "https://registry.npmjs.org/@amplitude/analytics-browser/-/analytics-browser-$AMP_SDK_VERSION.tgz" \
      || { echo "FAIL: SDK 패키지 다운로드 실패"; return 1; }
    if [ "$AMP_SDK_VERSION" = "2.47.2" ]; then
      echo "$AMP_SDK_SHA1  $tgz" | sha1sum -c --quiet - || { echo "FAIL: SDK 패키지 해시 불일치"; return 1; }
    fi
    tar -xzf "$tgz" -C "$AMP_WORK/sdk" package/lib/scripts/amplitude-min.umd.js package/package.json
  fi
  if ! curl --noproxy '*' -fs "http://127.0.0.1:$AMP_PORT/_health" >/dev/null 2>&1; then
    nohup python3 -B "$AMP_LAB/capture_server.py" --port "$AMP_PORT" --work "$AMP_WORK" --static "$AMP_LAB/sdk" \
      > "$AMP_WORK/server.log" 2>&1 < /dev/null &
    echo $! > "$AMP_WORK/server.pid"
    local i
    for i in $(seq 1 50); do
      curl --noproxy '*' -fs "http://127.0.0.1:$AMP_PORT/_health" >/dev/null 2>&1 && break
      sleep 0.1
    done
  fi
  curl --noproxy '*' -fs "http://127.0.0.1:$AMP_PORT/_health" >/dev/null || { echo "FAIL: 기록 서버 기동 실패"; return 1; }
  echo "준비 완료: SDK $(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["version"])' "$AMP_WORK/sdk/package/package.json"), 기록 서버 127.0.0.1:$AMP_PORT"
}

# amp_mode MODE: 기록 서버 응답 바꾸기 (ok | 500 | 500-once | 429 | 429-once | 413 | 400 | drop)
amp_mode() { echo "${1:-ok}" > "$AMP_WORK/mode"; echo "응답 모드: ${1:-ok}"; }

# amp_clear: 기록과 응답 모드 초기화
amp_clear() { rm -f "$AMP_WORK/requests.jsonl" "$AMP_WORK/seq" "$AMP_WORK/result.json"; echo ok > "$AMP_WORK/mode"; }

# amp_sdk "단계;단계;..." [쿼리]: 실제 SDK를 헤드리스 Chrome에서 실행. 기록은 매번 새로 시작(응답 모드는 유지)
#   단계: track:이벤트[{키=값,...}]  user:ID(빈 값이면 해제)  reset  identify:키=값  optout:1|0  replay  wait:ms  flush
#   쿼리: qs=flushQueueSize iv=flushIntervalMillis retries=flushMaxRetries st=sessionTimeout device=ID gap=단계 간격 ms(기본 50) batch=1(Batch API 경로)
amp_sdk() {
  local steps="$1" extra="${2:-}" chrome url profile
  chrome=$(amp_chrome) || { echo "FAIL: Chrome 없음"; return 1; }
  rm -f "$AMP_WORK/requests.jsonl" "$AMP_WORK/seq" "$AMP_WORK/result.json"
  url="http://127.0.0.1:$AMP_PORT/harness.html?steps=$(python3 -c 'import sys,urllib.parse; print(urllib.parse.quote(sys.argv[1], safe=""))' "$steps")${extra:+&$extra}"
  profile=$(mktemp -d)
  timeout 120 "$chrome" --headless=new --no-sandbox --disable-gpu --no-first-run --no-proxy-server \
    --user-data-dir="$profile" --virtual-time-budget=300000 --dump-dom "$url" > "$AMP_WORK/dom.html" 2>/dev/null
  rm -rf "$profile"
  [ -f "$AMP_WORK/result.json" ] || { echo "FAIL: 하네스 결과 없음(Chrome 실행 실패)"; return 1; }
  amp steps
}

# lab_down: 기록 서버 종료, 작업 폴더 삭제
lab_down() {
  [ -f "$AMP_WORK/server.pid" ] && kill "$(cat "$AMP_WORK/server.pid")" 2>/dev/null
  [ -d "$AMP_WORK" ] && rm -rf "$AMP_WORK"
  echo "정리 완료: 기록 서버 종료, $AMP_WORK 삭제(남은 리소스 없음)"
}

# lab_check: 정상 기능 한 묶음 — 실제 SDK 이벤트 3개가 요청 1개(상태 200)로 기록되고, 합성 원장 정답이 4→3→2
lab_check() {
  curl --noproxy '*' -fs "http://127.0.0.1:$AMP_PORT/_health" >/dev/null 2>&1 || lab_up >/dev/null || return 1
  amp_mode ok >/dev/null
  amp_sdk 'user:lab-user-a;track:Product Viewed;track:Checkout Started;track:Purchase Completed' >/dev/null || return 1
  amp reqs | grep -q '^#1 status=200 events=3 : Product Viewed, Checkout Started, Purchase Completed' \
    || { echo "FAIL: SDK 요청이 이벤트 3개짜리 하나가 아님"; return 1; }
  python3 -B "$AMP_LAB/http_lab.py" --plan > "$AMP_WORK/plan.json" || { echo "FAIL: http_lab.py --plan 실패"; return 1; }
  amp oracle --input "$AMP_WORK/plan.json" --funnel 'Product Viewed>Checkout Started>Purchase Completed' \
    | grep -q '4 -> 3 -> 2' || { echo "FAIL: 합성 원장 퍼널이 4→3→2가 아님"; return 1; }
  echo "OK: 실제 SDK 요청 기록·합성 원장 정답(4→3→2) 정상"
}
