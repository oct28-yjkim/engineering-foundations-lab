#!/usr/bin/env bash
# Neo4j LAB 환경. 저장소 루트에서: source databases/neo4j/labs/env.sh
# Ubuntu·Amazon Linux 공용. Docker 컨테이너 하나(neo4j-lab)와 볼륨 하나(neo4j-lab-data)를 씁니다.
NEO4J_COURSE_LABS="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export NEO4J_COURSE_LABS
export NEO4J_LAB="${NEO4J_LAB:-$HOME/neo4j-lab}"          # import·backups 폴더가 생기는 곳
NEO4J_IMAGE="neo4j:2026.10.2-community"
NEO4J_CONTAINER="neo4j-lab"
NEO4J_VOLUME="neo4j-lab-data"
NEO4J_PASSWORD="neo4jlab-password"

# cypher-shell (stdin 또는 인자). 예: cyp <<< "MATCH (n) RETURN count(n);"
cyp() { docker exec -i "$NEO4J_CONTAINER" cypher-shell -u neo4j -p "$NEO4J_PASSWORD" "$@"; }

# 컨테이너를 (다시) 만듭니다. 추가 설정은 -e 옵션으로: neo4j_run -e NEO4J_db_memory_transaction_max=20m
neo4j_run() {
  docker rm -f "$NEO4J_CONTAINER" >/dev/null 2>&1
  mkdir -p "$NEO4J_LAB/import" "$NEO4J_LAB/backups" && chmod 777 "$NEO4J_LAB/backups" 2>/dev/null
  touch "$NEO4J_LAB/.efl-neo4j-lab"
  docker run -d --name "$NEO4J_CONTAINER" --label efl.course=neo4j \
    -p 127.0.0.1:7474:7474 -p 127.0.0.1:7687:7687 \
    -e NEO4J_AUTH="neo4j/$NEO4J_PASSWORD" \
    -e NEO4J_server_memory_heap_max__size=1G \
    -e NEO4J_server_memory_pagecache_size=512M \
    "$@" \
    -v "$NEO4J_VOLUME:/data" \
    -v "$NEO4J_LAB/import:/var/lib/neo4j/import" \
    "$NEO4J_IMAGE" >/dev/null && neo4j_wait
}

# cypher-shell이 응답할 때까지 기다립니다(최대 90초).
neo4j_wait() {
  local i
  for i in $(seq 1 90); do
    cyp <<< "RETURN 1;" >/dev/null 2>&1 && return 0
    sleep 1
  done
  echo "FAIL: Neo4j가 90초 안에 준비되지 않음"; docker logs --tail 20 "$NEO4J_CONTAINER"; return 1
}

# 실습 데이터를 처음 상태로(인덱스·제약은 남음)
neo4j_reset() { cyp < "$NEO4J_COURSE_LABS/setup.cypher"; }

# ---- LAB 표준 함수 (foundations/lab-standard.md) ----
# 컨테이너가 없으면 만들고, 멈춰 있으면 시작하고, 데이터가 없으면 setup.cypher를 넣습니다. 두 번 불러도 안전합니다.
lab_up() {
  command -v docker >/dev/null || { echo "FAIL: docker 없음 — labs/README.md 1단계"; return 1; }
  if ! docker inspect "$NEO4J_CONTAINER" >/dev/null 2>&1; then
    neo4j_run || return 1
  elif [ "$(docker inspect -f '{{.State.Running}}' "$NEO4J_CONTAINER")" != "true" ]; then
    docker start "$NEO4J_CONTAINER" >/dev/null && neo4j_wait || return 1
  fi
  if [ "$(cyp --format plain <<< "MATCH (u:User) RETURN count(u);" | tail -1)" != "1000" ]; then
    neo4j_reset >/dev/null || { echo "FAIL: setup.cypher 실패"; return 1; }
  fi
  echo "준비 완료: $(cyp --format plain <<< "CALL dbms.components() YIELD name, versions, edition WHERE name = 'Neo4j Kernel' RETURN name + ' ' + versions[0] + ' ' + edition;" | tail -1 | tr -d '"')"
}

# 컨테이너·볼륨과 실습 폴더($NEO4J_LAB, lab_up이 만든 경우만)를 지웁니다.
lab_down() {
  docker rm -f "$NEO4J_CONTAINER" >/dev/null 2>&1
  docker volume rm "$NEO4J_VOLUME" >/dev/null 2>&1
  if [ -f "$NEO4J_LAB/.efl-neo4j-lab" ]; then
    # import·backups 안 파일은 컨테이너의 neo4j(7474) 소유라 일반 사용자가 못 지움 → 같은 이미지로 지움
    docker run --rm --entrypoint sh -v "$NEO4J_LAB:/w" "$NEO4J_IMAGE" -c 'rm -rf /w/import /w/backups' >/dev/null 2>&1
    rm -rf "$NEO4J_LAB"
  fi
  local left
  left="$(docker ps -aq --filter label=efl.course=neo4j)$(docker volume ls -q --filter name="^${NEO4J_VOLUME}$")"
  [ -z "$left" ] && echo "남은 것 없음: 컨테이너·볼륨·$NEO4J_LAB 삭제됨" || echo "남은 것: $left"
}

# 노드·관계 수와 쓰기·읽기를 확인합니다.
lab_check() {
  local out
  out="$(cyp --format plain <<< "MATCH (u:User) WITH count(u) AS users MATCH ()-[f:FOLLOWS]->() RETURN users, count(f);" 2>&1 | tail -1)" \
    || { echo "FAIL: cypher-shell 접속 실패: $out"; return 1; }
  [ "$out" = "1000, 4996" ] || { echo "FAIL: User·FOLLOWS 수가 1000, 4996이 아님: $out"; return 1; }
  out="$(cyp --format plain <<< "CREATE (c:LabCheck) WITH c DELETE c RETURN 'ok';" 2>&1 | tail -1)"
  [ "$out" = '"ok"' ] || { echo "FAIL: 쓰기 실패: $out"; return 1; }
  echo "OK: User 1000·FOLLOWS 4996, 쓰기·읽기 정상"
}
