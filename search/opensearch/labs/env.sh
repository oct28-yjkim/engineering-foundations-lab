# OpenSearch LAB 환경 — 저장소 루트에서: source search/opensearch/labs/env.sh
# 규격: foundations/lab-standard.md (lab_up / lab_down / lab_check)
#   lab_up        단일 노드(compose.yaml, 127.0.0.1:19200) 기동, healthy까지 대기
#   lab_check     engine_lab.py --run-local: 색인·검색·정렬·집계·OCC 정답 비교
#   lab_down      단일 노드·3/4노드(compose.cluster.yaml) 컨테이너와 볼륨 삭제
#   cluster_up    3노드(os-a·os-b·os-c, 127.0.0.1:19210) 기동
#   os_api METHOD PATH [JSON|-]  단일 노드 REST 호출(- 이면 표준 입력)
#   os_bulk PATH < NDJSON         _bulk 요청
#   os_reset 인덱스...            LAB 인덱스 삭제(없으면 무시)
#   os_wait                       재시작 뒤 응답할 때까지 대기
# Linux 호스트는 vm.max_map_count가 262144 이상이어야 합니다(3노드 bootstrap check).
#   확인: sysctl vm.max_map_count   설정: sudo sysctl -w vm.max_map_count=262144
# 컨테이너 안의 Docker처럼 memlock·nofile 한도를 올릴 수 없는 호스트에서는 lab_up 전에 os_limited_host를
# 실행합니다(단일 노드만 가능. 3노드는 bootstrap check가 파일 디스크립터 65535 이상을 요구).

OS_LAB_HOME=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
OS_VERSION=3.9.0
EP=http://127.0.0.1:19200
OSC="docker compose -f $OS_LAB_HOME/compose.yaml"
OSCC="docker compose -f $OS_LAB_HOME/compose.cluster.yaml"

os_api() {  # os_api METHOD PATH [JSON | -]   (- 이면 표준 입력의 JSON을 보냄)
  local method=$1 path=$2 body=${3-}
  if [ "$body" = "-" ]; then
    curl -sS --noproxy '*' -m 30 -X "$method" "$EP$path" -H 'Content-Type: application/json' --data-binary @-
  elif [ -n "$body" ]; then
    curl -sS --noproxy '*' -m 30 -X "$method" "$EP$path" -H 'Content-Type: application/json' --data-binary "$body"
  else
    curl -sS --noproxy '*' -m 30 -X "$method" "$EP$path"
  fi
  echo
}

os_bulk() {  # os_bulk PATH < NDJSON   (_bulk 본문은 줄마다 JSON 하나, 마지막 줄바꿈 필수)
  curl -sS --noproxy '*' -m 60 -X POST "$EP$1" -H 'Content-Type: application/x-ndjson' --data-binary @-
  echo
}

os_reset() {  # os_reset 인덱스...   LAB용 인덱스를 지우고 다시 시작(없으면 조용히 넘어감)
  local i
  for i in "$@"; do curl -sS --noproxy '*' -m 30 -o /dev/null -X DELETE "$EP/$i"; done
}

os_limited_host() {  # 호스트 한도에 맞춰 compose의 ulimits와 memory_lock을 낮춤
  export OS_NOFILE=$(ulimit -Hn) OS_MEMLOCK=$(( $(ulimit -Hl) * 1024 )) OS_MEMORY_LOCK=false
  echo "nofile=$OS_NOFILE memlock=${OS_MEMLOCK}B memory_lock=false (단일 노드 전용)"
}

lab_up() {
  $OSC up -d --wait --quiet-pull || { echo "FAIL: 기동 실패 — $OSC logs --tail=60 opensearch"; return 1; }
  # 새 named volume은 root 소유로 만들어지므로 스냅샷 리포지토리 경로를 opensearch(uid 1000)에게 넘깁니다.
  $OSC exec -T -u 0 opensearch chown 1000:1000 /usr/share/opensearch/snapshots
}

os_wait() {  # 재시작 뒤 REST가 응답하고 클러스터가 yellow 이상이 될 때까지 대기(최대 약 2분)
  local i
  for i in $(seq 1 60); do
    curl -sf --noproxy '*' -m 6 -o /dev/null "$EP/_cluster/health?wait_for_status=yellow&timeout=5s" && return 0
    sleep 2
  done
  echo "FAIL: OpenSearch 응답 없음"; return 1
}

cluster_up() {
  local m
  m=$(sysctl -n vm.max_map_count 2>/dev/null || echo 0)
  [ "$m" -ge 262144 ] || { echo "FAIL: vm.max_map_count=$m (262144 이상 필요)"; return 1; }
  $OSCC up -d --wait --quiet-pull os-a os-b os-c || { echo "FAIL: 3노드 기동 실패"; return 1; }
}

lab_check() {
  local out
  out=$(python3 -B "$OS_LAB_HOME/labs/engine_lab.py" --run-local 2>&1)
  echo "$out" | jq -e '.status == "PASS"' > /dev/null 2>&1 || { echo "FAIL: engine_lab 실패"; echo "$out" | tail -5; return 1; }
  echo "OK: OpenSearch $OS_VERSION engine_lab PASS"
}

lab_down() {
  $OSC down -v --remove-orphans > /dev/null 2>&1
  $OSCC --profile expansion down -v --remove-orphans > /dev/null 2>&1
  local p left=0
  for p in engineering-foundations-opensearch-lab engineering-foundations-opensearch-cluster-lab; do
    left=$(( left + $(docker ps -aq --filter "label=com.docker.compose.project=$p" | wc -l) \
                  + $(docker volume ls -q --filter "label=com.docker.compose.project=$p" | wc -l) ))
  done
  echo "남은 OpenSearch LAB 컨테이너·볼륨: $left"
  [ "$left" = 0 ]
}
