# Qdrant LAB 환경 — 저장소 루트에서: source search/qdrant/labs/env.sh
# 규격: foundations/lab-standard.md (lab_up / lab_down / lab_check)
#   lab_up        단일 노드(compose.yaml) 기동, /readyz까지 대기 (REST 127.0.0.1:16333)
#   lab_check     버전 확인 + 임시 collection 생성·쓰기·exact 검색·삭제
#   lab_down      단일 노드·3노드(compose.cluster.yaml) 컨테이너와 볼륨 삭제
#   cluster_up    3노드(16343~16345) 기동, peer 3개가 모일 때까지 대기
#   qc METHOD PATH [JSON] [포트]  3노드 REST 호출(기본 16343, time 칸 지움)
#   qc_states NAME          피어마다 보이는 샤드 복제본 상태를 Active=n Dead=n으로 요약
#   qc_wait_active NAME 개수 [초]  세 피어 모두 준비되고 복제본 '개수'개가 Active일 때까지 대기
#   qd METHOD PATH [JSON]   단일 노드 REST 호출(응답 JSON 한 줄, 매번 바뀌는 "time" 칸은 지움)
#   qd_code METHOD PATH [JSON]  HTTP 상태 코드와 오류 문구만
#   qd_new [접미어]         실행마다 새 컬렉션 이름(efl_qdrant_<32자리 16진수>[_접미어])
#   qd_fixture NAME         강의 공통 6개 포인트(dense 4차원 Cosine + sparse lexical) 컬렉션 만들기
#   qdx 명령...             Qdrant 컨테이너 안에서 sh -c 실행(저장 디렉터리 보기)
#   secure_up / secure_down 인증을 켠 별도 컨테이너(127.0.0.1:16336, API 키·읽기 전용 키·JWT RBAC) 기동/삭제
#   qds 인증헤더 METHOD PATH [JSON]  인증 컨테이너 호출, "HTTP 코드 결과·오류" 한 줄
#   qd_jwt 'ACCESS_JSON'    관리자 키로 서명한 JWT(HS256, 10분) 만들기

QDRANT_LAB_HOME=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
QDRANT_VERSION=1.19.1
QD=http://127.0.0.1:16333
QDC="docker compose -f $QDRANT_LAB_HOME/compose.yaml"
QDCC="docker compose -f $QDRANT_LAB_HOME/compose.cluster.yaml"
QDS=http://127.0.0.1:16336
QDS_CONTAINER=efl-qdrant-secure
QDS_ADMIN_KEY=lab-admin-key-not-secret     # 학습용 고정 값. 실제 키는 저장소에 넣지 않음
QDS_READ_KEY=lab-read-key-not-secret

_qd_raw() {  # _qd_raw BASE METHOD PATH [JSON]
  local base=$1 method=$2 path=$3 body=${4-}
  if [ -n "$body" ]; then
    curl -sS --noproxy '*' -m 20 -X "$method" "$base$path" -H 'Content-Type: application/json' -d "$body"
  else
    curl -sS --noproxy '*' -m 20 -X "$method" "$base$path"
  fi
}

qd() {
  local out
  out=$(_qd_raw "$QD" "$@")
  jq -c 'del(.time?)' <<< "$out" 2>/dev/null || echo "$out"
}

qd_code() {
  local method=$1 path=$2 body=${3-} code
  local data=()
  [ -n "$body" ] && data=(-d "$body")
  code=$(curl -sS --noproxy '*' -m 20 -o /tmp/qd-last.json -w '%{http_code}' -X "$method" "$QD$path" \
    -H 'Content-Type: application/json' "${data[@]}")
  echo "HTTP $code $(jq -r '.status.error // .status' /tmp/qd-last.json 2>/dev/null)"
}

qd_new() {
  echo "efl_qdrant_$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')${1:+_$1}"
}

qd_fixture() {
  local name=$1
  qd PUT "/collections/$name" '{"vectors":{"dense":{"size":4,"distance":"Cosine"}},"sparse_vectors":{"lexical":{}}}' > /dev/null
  qd PUT "/collections/$name/points?wait=true" '{"points":[
    {"id":1,"vector":{"dense":[1,0,0,0],"lexical":{"indices":[0],"values":[4]}},"payload":{"tenant":"alpha","doc":"a1","rating":5}},
    {"id":2,"vector":{"dense":[0.8,0.6,0,0],"lexical":{"indices":[0],"values":[6]}},"payload":{"tenant":"alpha","doc":"a2","rating":4}},
    {"id":3,"vector":{"dense":[0.6,0.8,0,0],"lexical":{"indices":[0],"values":[3]}},"payload":{"tenant":"beta","doc":"b1","rating":3}},
    {"id":4,"vector":{"dense":[0,1,0,0],"lexical":{"indices":[0],"values":[5]}},"payload":{"tenant":"alpha","doc":"a3","rating":2}},
    {"id":5,"vector":{"dense":[-0.6,0.8,0,0],"lexical":{"indices":[0],"values":[2]}},"payload":{"tenant":"beta","doc":"b2","rating":1}},
    {"id":6,"vector":{"dense":[-1,0,0,0],"lexical":{"indices":[0],"values":[1]}},"payload":{"tenant":"beta","doc":"b3","rating":0}}
  ]}' | jq -r '.result.status'
}

qdx() {
  $QDC exec -T qdrant sh -c "$*"
}

secure_up() {
  docker rm -fv "$QDS_CONTAINER" > /dev/null 2>&1
  docker run -d --name "$QDS_CONTAINER" --label efl.lab=qdrant -p 127.0.0.1:16336:6333 --memory 512m --cpus 1 \
    -e QDRANT__TELEMETRY_DISABLED=true -e QDRANT__SERVICE__JWT_RBAC=true \
    -e QDRANT__SERVICE__API_KEY="$QDS_ADMIN_KEY" -e QDRANT__SERVICE__READ_ONLY_API_KEY="$QDS_READ_KEY" \
    "qdrant/qdrant:v$QDRANT_VERSION" > /dev/null || { echo "FAIL: docker run 실패"; return 1; }
  _qd_wait "$QDS" 60 || { echo "FAIL: 인증 컨테이너가 준비되지 않음 — docker logs $QDS_CONTAINER"; return 1; }
  echo "인증 컨테이너 준비: $QDS"
}

secure_down() {
  docker rm -fv "$QDS_CONTAINER" > /dev/null 2>&1
  echo "인증 컨테이너 삭제"
}

qds() {  # qds '-H api-key: KEY' METHOD PATH [JSON]   (인증 헤더 없이 부르려면 첫 인자를 '')
  local auth=$1 method=$2 path=$3 body=${4-} code
  local args=(-sS --noproxy '*' -m 20 -o /tmp/qds-last.json -w '%{http_code}' -X "$method")
  [ -n "$auth" ] && args+=(-H "${auth#-H }")
  [ -n "$body" ] && args+=(-H 'Content-Type: application/json' -d "$body")
  code=$(curl "${args[@]}" "$QDS$path")
  echo "HTTP $code $(jq -c 'if (.status | type) == "object" then .status.error else .result end' /tmp/qds-last.json 2>/dev/null \
    || head -c 100 /tmp/qds-last.json)"
}

qd_jwt() {
  python3 - "$QDS_ADMIN_KEY" "$1" <<'PY'
import base64, hashlib, hmac, json, sys, time
enc = lambda raw: base64.urlsafe_b64encode(raw).rstrip(b"=")
part = lambda obj: enc(json.dumps(obj, separators=(",", ":")).encode())
head = part({"alg": "HS256", "typ": "JWT"})
body = part({"exp": int(time.time()) + 600, "access": json.loads(sys.argv[2])})
sig = enc(hmac.new(sys.argv[1].encode(), head + b"." + body, hashlib.sha256).digest())
print((head + b"." + body + b"." + sig).decode())
PY
}

_qd_wait() {  # _qd_wait URL 초
  local url=$1 limit=${2:-60} i
  for ((i = 0; i < limit; i++)); do
    curl -fsS --noproxy '*' -m 2 "$url/readyz" > /dev/null 2>&1 && return 0
    sleep 1
  done
  return 1
}

lab_up() {
  $QDC up -d --quiet-pull || { echo "FAIL: compose up 실패"; return 1; }
  _qd_wait "$QD" 60 || { echo "FAIL: 60초 안에 /readyz 응답 없음 — $QDC logs --tail 80 qdrant"; return 1; }
}

cluster_up() {
  $QDCC up -d --quiet-pull qdrant1 || return 1
  _qd_wait http://127.0.0.1:16343 60 || { echo "FAIL: qdrant1 준비 안 됨"; return 1; }
  $QDCC up -d --quiet-pull qdrant2 qdrant3 || return 1
  local port i n
  for port in 16344 16345; do _qd_wait "http://127.0.0.1:$port" 60 || { echo "FAIL: $port 준비 안 됨"; return 1; }; done
  local leaders
  for ((i = 0; i < 60; i++)); do
    n=$(curl -sS --noproxy '*' -m 5 http://127.0.0.1:16343/cluster | jq '.result.peers | length' 2>/dev/null)
    leaders=$(for port in 16343 16344 16345; do
      curl -sS --noproxy '*' -m 5 "http://127.0.0.1:$port/cluster" | jq -r '.result.raft_info.leader // empty' 2>/dev/null
    done | sort -u)
    # 피어 3개가 모이고, 세 피어가 모두 같은 Raft 리더를 볼 때까지(재시작 직후엔 리더 선출 중일 수 있음)
    [ "$n" = 3 ] && [ "$(wc -w <<< "$leaders")" = 1 ] && [ "$(for port in 16343 16344 16345; do
      curl -sS --noproxy '*' -m 5 "http://127.0.0.1:$port/cluster" | jq -r '.result.raft_info.leader // "none"'; done | grep -c none)" = 0 ] && return 0
    sleep 1
  done
  echo "FAIL: peer 3개·공통 리더가 준비되지 않음(peers=$n)"; return 1
}

QC_PORTS="16343 16344 16345"

qc() {
  local method=$1 path=$2 body=${3-} port=${4:-16343} out
  case " $QC_PORTS " in *" $port "*) ;; *) echo 'LAB endpoint만 허용' >&2; return 2 ;; esac
  out=$(_qd_raw "http://127.0.0.1:$port" "$method" "$path" "$body")
  jq -c 'del(.time?)' <<< "$out" 2>/dev/null || echo "$out"
}

_qc_copies() {  # _qc_copies NAME 포트 → 상태 목록(JSON 배열)
  qc GET "/collections/$1/cluster" '' "$2" 2>/dev/null \
    | jq -c '[.result.local_shards[].state, .result.remote_shards[].state]' 2>/dev/null
}

qc_states() {
  local port out
  for port in $QC_PORTS; do
    out=$(_qc_copies "$1" "$port" | jq -r 'group_by(.) | map("\(.[0])=\(length)") | join(" ")' 2>/dev/null)
    echo "$port ${out:-응답 없음}"
  done
}

qc_wait_active() {
  local name=$1 want=$2 limit=${3:-60} i port ok
  for ((i = 0; i < limit; i++)); do
    ok=1
    for port in $QC_PORTS; do
      curl -fsS --noproxy '*' -m 2 "http://127.0.0.1:$port/readyz" > /dev/null 2>&1 || ok=0
      [ "$(_qc_copies "$name" "$port" | jq 'map(select(. == "Active")) | length' 2>/dev/null)" = "$want" ] || ok=0
    done
    [ $ok = 1 ] && { echo "복제본 ${want}개 모두 Active"; return 0; }
    sleep 1
  done
  echo "FAIL: ${limit}초 안에 Active로 돌아오지 않음"; qc_states "$name"; return 1
}

lab_check() {
  local v name out
  v=$(curl -sS --noproxy '*' -m 5 "$QD/" | jq -r .version)
  [ "$v" = "$QDRANT_VERSION" ] || { echo "FAIL: 버전 $v (기대 $QDRANT_VERSION)"; return 1; }
  name=efl_qdrant_check_$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')
  qd PUT "/collections/$name" '{"vectors":{"size":2,"distance":"Dot"}}' > /dev/null
  qd PUT "/collections/$name/points?wait=true" \
    '{"points":[{"id":1,"vector":[1,0]},{"id":2,"vector":[0,1]}]}' > /dev/null
  out=$(qd POST "/collections/$name/points/query" '{"query":[1,0],"limit":1,"params":{"exact":true}}' \
    | jq -r '.result.points[0].id')
  qd DELETE "/collections/$name" > /dev/null
  [ "$out" = 1 ] || { echo "FAIL: exact 검색 결과가 1이 아님($out)"; return 1; }
  echo "OK: Qdrant $v, $name 생성·쓰기·검색·삭제"
}

lab_down() {
  docker rm -fv "$QDS_CONTAINER" > /dev/null 2>&1
  $QDC down -v --remove-orphans > /dev/null 2>&1
  $QDCC down -v --remove-orphans > /dev/null 2>&1
  local p left=0
  for p in engineering-foundations-qdrant-lab engineering-foundations-qdrant-cluster-lab; do
    left=$(( left + $(docker ps -aq --filter "label=com.docker.compose.project=$p" | wc -l) \
                  + $(docker volume ls -q --filter "label=com.docker.compose.project=$p" | wc -l) ))
  done
  left=$(( left + $(docker ps -aq --filter label=efl.lab=qdrant | wc -l) ))
  echo "남은 Qdrant LAB 컨테이너·볼륨: $left"
  [ "$left" = 0 ]
}
