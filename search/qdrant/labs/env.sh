# Qdrant LAB 환경 — 저장소 루트에서: source search/qdrant/labs/env.sh
# 규격: foundations/lab-standard.md (lab_up / lab_down / lab_check)
#   lab_up        단일 노드(compose.yaml) 기동, /readyz까지 대기 (REST 127.0.0.1:16333)
#   lab_check     버전 확인 + 임시 collection 생성·쓰기·exact 검색·삭제
#   lab_down      단일 노드·3노드(compose.cluster.yaml) 컨테이너와 볼륨 삭제
#   cluster_up    3노드(16343~16345) 기동, peer 3개가 모일 때까지 대기
#   qd METHOD PATH [JSON]   단일 노드 REST 호출

QDRANT_LAB_HOME=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
QDRANT_VERSION=1.19.1
QD=http://127.0.0.1:16333
QDC="docker compose -f $QDRANT_LAB_HOME/compose.yaml"
QDCC="docker compose -f $QDRANT_LAB_HOME/compose.cluster.yaml"

qd() {
  local method=$1 path=$2 body=${3-}
  if [ -n "$body" ]; then
    curl -sS --noproxy '*' -m 20 -X "$method" "$QD$path" -H 'Content-Type: application/json' -d "$body"
  else
    curl -sS --noproxy '*' -m 20 -X "$method" "$QD$path"
  fi
  echo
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
  for ((i = 0; i < 60; i++)); do
    n=$(curl -sS --noproxy '*' -m 5 http://127.0.0.1:16343/cluster | jq '.result.peers | length' 2>/dev/null)
    [ "$n" = 3 ] && return 0
    sleep 1
  done
  echo "FAIL: peer가 3개로 모이지 않음($n)"; return 1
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
  $QDC down -v --remove-orphans > /dev/null 2>&1
  $QDCC down -v --remove-orphans > /dev/null 2>&1
  local p left=0
  for p in engineering-foundations-qdrant-lab engineering-foundations-qdrant-cluster-lab; do
    left=$(( left + $(docker ps -aq --filter "label=com.docker.compose.project=$p" | wc -l) \
                  + $(docker volume ls -q --filter "label=com.docker.compose.project=$p" | wc -l) ))
  done
  echo "남은 Qdrant LAB 컨테이너·볼륨: $left"
  [ "$left" = 0 ]
}
