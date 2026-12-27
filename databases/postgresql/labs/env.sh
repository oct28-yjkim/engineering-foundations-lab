# PostgreSQL 딥다이브 LAB 공통 함수
# 사용법: 저장소 루트에서  source databases/postgresql/labs/env.sh
# Ubuntu 22.04/24.04, Amazon Linux 2023, Windows WSL2(Ubuntu)에서 같은 명령으로 동작합니다.

PG_COMPOSE_FILE="${PG_COMPOSE_FILE:-databases/postgresql/compose.yaml}"
PG_NETWORK="engineering-foundations-postgresql-lab_default"

# 컨테이너 안의 psql (호스트에 psql을 설치하지 않아도 됩니다)
pg() {
  docker compose -f "$PG_COMPOSE_FILE" exec -T postgres psql -X -U lab -d lab "$@"
}

# 컨테이너 안에서 셸 명령 실행 (ps, pg_dump 등)
pgsh() {
  docker compose -f "$PG_COMPOSE_FILE" exec -T postgres bash -c "$*"
}

# 01~03강과 M14의 공통 주문 실습. 컨테이너에 포함된 psql과 pgbench를 사용합니다.
pg_orders() {
  docker compose -f "$PG_COMPOSE_FILE" exec -T --user postgres postgres \
    bash /lab/sql/orders/run.sh "$@"
}

# 06강 복제본 컨테이너의 psql
pgr() {
  docker exec -i pg-replica psql -X -U lab -d lab "$@"
}

# 기동 (처음이면 초기 데이터 생성까지 10초 정도)
pg_up() { lab_up; }   # 옛 이름(별칭)

# 강의용 실험 스키마 (commerce 원본 데이터는 건드리지 않습니다)
pg_lab_schema() {
  pg -qc "SET client_min_messages = warning" -c "CREATE SCHEMA IF NOT EXISTS dd"
}

# ---- LAB 표준 함수 (foundations/lab-standard.md) ----
# 기동하고 Healthy까지 대기, 실험 스키마 dd 준비. 두 번 불러도 안전합니다.
lab_up() {
  local out
  out="$(docker compose -f "$PG_COMPOSE_FILE" up -d --wait postgres 2>&1)" || { echo "$out"; echo "FAIL: postgres 기동 실패"; return 1; }
  pg_lab_schema || { echo "FAIL: 실험 스키마 dd 생성 실패"; return 1; }
  echo "준비 완료: PostgreSQL $(pg -Atc 'SHOW server_version' | cut -d' ' -f1), commerce.orders $(pg -Atc 'SELECT count(*) FROM commerce.orders')행"
}

# 컨테이너·볼륨·네트워크(06강 복제본 pg-replica 포함)를 모두 지웁니다.
lab_down() {
  docker rm -f pg-replica >/dev/null 2>&1
  docker compose -f "$PG_COMPOSE_FILE" down -v --remove-orphans >/dev/null 2>&1
  local left
  left="$(docker ps -aq --filter label=com.docker.compose.project=engineering-foundations-postgresql-lab --filter name=pg-replica)"
  left="$left$(docker volume ls -q --filter label=com.docker.compose.project=engineering-foundations-postgresql-lab)"
  [ -z "$left" ] && echo "남은 것 없음: 컨테이너·볼륨 삭제됨" || echo "남은 것: $left"
}

# 초기 데이터와 쓰기·읽기를 확인합니다.
lab_check() {
  local n
  n="$(pg -Atc "SELECT count(*) FROM commerce.orders" 2>&1)" || { echo "FAIL: psql 접속 실패: $n"; return 1; }
  [ "$n" -gt 0 ] 2>/dev/null || { echo "FAIL: commerce.orders가 비어 있음: $n"; return 1; }
  pg -Atqc "CREATE TABLE IF NOT EXISTS dd.lab_check (id int); INSERT INTO dd.lab_check VALUES (1); DROP TABLE dd.lab_check" \
    || { echo "FAIL: dd 스키마 쓰기 실패"; return 1; }
  echo "OK: commerce.orders ${n}행, dd 쓰기 가능"
}
