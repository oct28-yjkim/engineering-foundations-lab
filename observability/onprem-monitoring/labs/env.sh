# 온프레미스 모니터링 LAB 셸 도우미. 저장소 루트에서: source observability/onprem-monitoring/labs/env.sh
# Ubuntu·Amazon Linux 2023 공용(bash, curl, jq, python3).

ONPREM_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if docker info >/dev/null 2>&1; then DOCKER="docker"; else DOCKER="sudo docker"; fi

# docker compose 단축(어느 디렉터리에서든 이 LAB 파일을 씀)
dc() { $DOCKER compose -f "$ONPREM_LAB/compose.yaml" "$@"; }

lab_up() {
  dc build -q && dc up -d --quiet-pull "$@" || return 1
  printf 'Prometheus 준비 대기'
  for _ in $(seq 1 60); do
    curl -s --noproxy '*' -o /dev/null -w '%{http_code}' localhost:9090/-/ready 2>/dev/null | grep -q 200 && { echo ' 완료'; return 0; }
    printf '.'; sleep 2
  done
  echo ' 시간 초과: dc ps 와 dc logs prom-a 를 확인하세요'; return 1
}
lab_down() {                                    # 컨테이너·볼륨(수집 데이터)까지 삭제(선택 프로필 포함)
  dc --profile scale --profile zabbix down -v --remove-orphans
  echo "남은 onprem-lab 컨테이너: $($DOCKER ps -aq --filter label=com.docker.compose.project=onprem-lab | wc -l)개"
}

_get() { curl -s --noproxy '*' "$@"; }
# 탭으로 나뉜 줄을 열 맞춰 출력(column 명령이 없는 최소 설치 환경 대비)
_cols() { awk -F'\t' '{for(i=1;i<=NF;i++){c[NR,i]=$i; if(length($i)>w[i])w[i]=length($i)} if(NF>m)m=NF; n=NR}
  END{for(r=1;r<=n;r++){l=""; for(i=1;i<=m;i++) l=l sprintf("%-*s", w[i]+2, c[r,i]); sub(/ +$/,"",l); print l}}'; }

# PromQL 즉시 질의: pq '<식>' [포트]  (9090=prom-a, 9091=prom-b, 10902=Thanos Query)
# 출력이 길어지지 않게 dc·env·hostname·bmc 라벨은 숨김. 모두 보려면 PQ_HIDE= pq '<식>'
pq() {
  _get --get "localhost:${2:-9090}/api/v1/query" --data-urlencode "query=$1" |
    jq -r --arg hide "${PQ_HIDE-dc env hostname bmc}" '($hide | split(" ")) as $h |
      if .status != "success" then "오류: \(.error)" else .data.result[] |
      (.metric | if (keys == ["__name__"]) then . else del(.__name__) end | to_entries
        | map(select(.key as $k | $h | index($k) | not)) | map("\(.key)=\(.value)") | join(" ")) as $l |
      "\($l)  =>  \(.value[1])" end'
}
tq() { pq "$1" 10902; }                          # Thanos Query(두 Prometheus를 합친 결과)

# 수집 대상 상태: targets [job 정규식]
targets() {
  _get localhost:9090/api/v1/targets?state=active |
    jq -r --arg j "${1:-.}" '.data.activeTargets[] | select(.labels.job | test($j)) |
      "\(.labels.job)\t\(.labels.instance)\t\(.health)\t\(.lastError)"' | sort | _cols
}

# Prometheus가 평가 중인 알림: alerts  (pending=조건 충족 대기, firing=발송)
alerts() {
  _get localhost:9090/api/v1/alerts |
    jq -r '.data.alerts[] | select(.labels.alertname != "Watchdog") |
      "\(.state)\t\(.labels.alertname)\t\(.labels.instance // .labels.server // .labels.service // "-")\track=\(.labels.rack // "-")"' |
    sort | _cols
}

# Alertmanager가 가진 알림(억제·침묵 여부 포함): amalerts [포트 9093|9094]
amalerts() {
  _get "localhost:${1:-9093}/api/v2/alerts" |
    jq -r '.[] | select(.labels.alertname != "Watchdog") |
      "\(.status.state)\t\(.labels.alertname)\t\(.labels.instance // .labels.server // .labels.service // "-")\tinhibitedBy=\(.status.inhibitedBy | length)\tsilencedBy=\(.status.silencedBy | length)"' |
    sort | _cols
}

# 알림 수신기(가짜 Slack·PagerDuty)가 받은 알림: notify_log [줄 수]
notify_log() { _get localhost:9099/log | grep -v deadman | tail -n "${1:-15}"; }

# 알림 하나의 상태: firing | pending | 빈 값. Prometheus 규칙과 Loki 규칙(Alertmanager에만 보임) 모두 확인
_alert_state() {
  local s
  s=$(_get localhost:9090/api/v1/alerts | jq -r --arg n "$1" '[.data.alerts[] | select(.labels.alertname == $n) | .state]
      | if index("firing") then "firing" elif index("pending") then "pending" else "" end')
  if [ -z "$s" ] && _get --get localhost:9093/api/v2/alerts --data-urlencode "filter=alertname=\"$1\"" |
       jq -e 'length > 0' >/dev/null; then s=firing; fi
  echo "$s"
}

# 장애 훈련용 감지 시간 측정(10 강의): wait_alert <알림 이름> [최대 초(기본 300)]
#   장애를 넣은 직후 실행하면 pending(조건 충족) → firing(for 경과) → 알림 수신기 도착까지 경과 초를 찍음
wait_alert() {
  local name="$1" max="${2:-300}" t0 el st seen="" base line
  t0=$(date +%s); base=$(_get localhost:9099/log | grep -c "FIRING   $name ")
  while :; do
    el=$(( $(date +%s) - t0 )); st=$(_alert_state "$name")
    if [ "$st" = pending ] && [ -z "$seen" ]; then echo "  +${el}초 pending  $name (조건 충족, for 대기)"; seen=p; fi
    if [ "$st" = firing ] && [ "$seen" != f ]; then echo "  +${el}초 firing   $name"; seen=f; fi
    line=$(_get localhost:9099/log | grep "FIRING   $name " | tail -n +$((base + 1)) | head -1)
    if [ -n "$line" ]; then echo "  +${el}초 알림 도착 $line"; return 0; fi
    [ "$el" -ge "$max" ] && { echo "  +${el}초 시간 초과(상태=${st:-없음})"; return 1; }
    sleep 5
  done
}

# 복구 확인: wait_clear <알림 이름> [최대 초(기본 300)]  — 알림이 사라지고 RESOLVED가 도착할 때까지
wait_clear() {
  local name="$1" max="${2:-300}" t0 el base line gone=""
  t0=$(date +%s); base=$(_get localhost:9099/log | grep -c "RESOLVED $name ")
  while :; do
    el=$(( $(date +%s) - t0 ))
    if [ -z "$gone" ] && [ -z "$(_alert_state "$name")" ]; then echo "  +${el}초 해소      $name"; gone=1; fi
    line=$(_get localhost:9099/log | grep "RESOLVED $name " | tail -n +$((base + 1)) | head -1)
    if [ -n "$gone" ] && [ -n "$line" ]; then echo "  +${el}초 해소 통보 $line"; return 0; fi
    [ "$el" -ge "$max" ] && { echo "  +${el}초 시간 초과"; return 1; }
    sleep 5
  done
}

# LAB 상태 점검(훈련 전후 기준선): 수집 실패 대상과 울리는 알림이 없으면 0.
#   막 띄운 직후나 복구 직후를 위해 최대 LAB_CHECK_WAIT초(기본 120) 동안 5초 간격으로 다시 확인
lab_check() {
  local total down firing t0
  t0=$(date +%s)
  while :; do
    total=$(_get localhost:9090/api/v1/targets?state=active | jq '.data.activeTargets | length' 2>/dev/null)
    down=$(_get localhost:9090/api/v1/targets?state=active | jq -r '.data.activeTargets[] | select(.health != "up") | "  down: \(.labels.job) \(.labels.instance)"' 2>/dev/null)
    firing=$(_get localhost:9090/api/v1/alerts | jq -r '.data.alerts[] | select(.labels.alertname != "Watchdog") | "  \(.state): \(.labels.alertname) \(.labels.instance // .labels.service // "-")"' 2>/dev/null)
    [ -z "$down$firing" ] && [ "${total:-0}" -gt 0 ] && break
    [ $(( $(date +%s) - t0 )) -ge "${LAB_CHECK_WAIT:-120}" ] && break
    sleep 5
  done
  echo "수집 대상 ${total:-0}개, down $(printf '%s' "$down" | grep -c down)개, 알림(Watchdog 제외) $(printf '%s' "$firing" | grep -c .)개"
  [ -n "$down" ] && echo "$down"; [ -n "$firing" ] && echo "$firing"
  if [ "${total:-0}" -eq 0 ]; then echo "FAIL: Prometheus(localhost:9090)에 수집 대상이 없음 — lab_up 을 먼저 실행"; return 1; fi
  if [ -n "$down$firing" ]; then echo "FAIL: 수집 실패 대상 또는 울리는 알림이 있음"; return 1; fi
  return 0
}

# LogQL 조회: lq '<LogQL>' [기간(기본 10m)] [최대 줄 수]
lq() {
  _get --get localhost:3100/loki/api/v1/query_range --data-urlencode "query=$1" \
    --data-urlencode "since=${2:-10m}" --data-urlencode "limit=${3:-10}" |
    jq -r 'if .status != "success" then "오류: \(.)" elif .data.resultType == "streams" then
      (.data.result | map(.stream as $s | .values[] | [.[0], ($s.host // "-"), .[1]]) | sort_by(.[0]) | reverse | .[] |
        "\(.[0][0:10] | tonumber | strftime("%H:%M:%S")) \(.[1])  \(.[2])")
      else .data.result[] | "\(.metric | to_entries | map("\(.key)=\(.value)") | join(" "))  =>  \(.values[-1][1])" end'
}

# LAB 안쪽 주소를 호출(서비스망·관리망 모두 닿는 prom-a 컨테이너의 wget 사용): vcurl <URL>
#   예: vcurl http://web-01:8080/      vcurl http://db-01:9100/metrics
vcurl() { dc exec -T prom-a wget -qO- "$1"; }

# 관리망(OOB)에 있는 장비에서 SNMP walk: swalk <장비> <OID>
swalk() { dc exec -T sw-tor-a snmpwalk "$1" "$2" "${3:-public}"; }

# 장애 주입: fault <컨테이너> <명령...>   (명령 목록: fault web-01)
fault() { local c="$1"; shift; dc exec -T "$c" fault "$@"; }

# 설정 다시 읽기(재시작 없이): reload_prom, reload_am
reload_prom() { for p in 9090 9091; do _get -X POST -o /dev/null -w "prom :$p reload %{http_code}\n" "localhost:$p/-/reload"; done; }
reload_am()   { for p in 9093 9094; do _get -X POST -o /dev/null -w "am :$p reload %{http_code}\n" "localhost:$p/-/reload"; done; }

# Zabbix API(JSON-RPC) 호출: zapi <메서드> '<params JSON>'   (09 강의, dc --profile zabbix up -d 이후)
zapi() {
  if [ -z "${ZBX_TOKEN:-}" ]; then
    ZBX_TOKEN=$(_get -H 'Content-Type: application/json' localhost:8081/api_jsonrpc.php \
      -d '{"jsonrpc":"2.0","method":"user.login","params":{"username":"Admin","password":"zabbix"},"id":1}' | jq -r .result)
  fi
  _get -H 'Content-Type: application/json' -H "Authorization: Bearer $ZBX_TOKEN" localhost:8081/api_jsonrpc.php \
    -d "{\"jsonrpc\":\"2.0\",\"method\":\"$1\",\"params\":${2:-{\}},\"id\":1}"
}

# Tempo에서 트레이스 하나를 받아 span 트리로 출력: trace <trace_id>
trace() {
  _get "localhost:3200/api/v2/traces/$1" | python3 -c '
import json, sys
d = json.load(sys.stdin).get("trace", {})
spans = {}
for rs in d.get("resourceSpans", []):
    attrs = {a["key"]: list(a["value"].values())[0] for a in rs["resource"]["attributes"]}
    for ss in rs.get("scopeSpans", []):
        for s in ss["spans"]:
            s["_svc"], s["_host"] = attrs.get("service.name"), attrs.get("host.name")
            spans[s["spanId"]] = s
if not spans:
    sys.exit("트레이스 없음(아직 저장 전이거나 ID가 틀림)")
t0 = min(int(s["startTimeUnixNano"]) for s in spans.values())
def show(s, depth):
    st, en = int(s["startTimeUnixNano"]), int(s["endTimeUnixNano"])
    err = " [ERROR " + s["status"].get("message", "") + "]" if s.get("status", {}).get("code") == "STATUS_CODE_ERROR" else ""
    who = "%s@%s  %s" % (s["_svc"], s["_host"], s["name"])
    print("%7.1fms %7.1fms  %s%s%s" % ((st - t0) / 1e6, (en - st) / 1e6, "  " * depth, who, err))
    for c in sorted((c for c in spans.values() if c.get("parentSpanId") == s["spanId"]), key=lambda c: int(c["startTimeUnixNano"])):
        show(c, depth + 1)
print("  시작     길이    span")
for root in [s for s in spans.values() if not s.get("parentSpanId") or s["parentSpanId"] not in spans]:
    show(root, 0)
'
}
