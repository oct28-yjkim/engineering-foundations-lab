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

# 06강 복제본 컨테이너의 psql
pgr() {
  docker exec -i pg-replica psql -X -U lab -d lab "$@"
}

# 기동 (처음이면 초기 데이터 생성까지 10초 정도)
pg_up() {
  docker compose -f "$PG_COMPOSE_FILE" up -d --wait postgres
}

# 강의용 실험 스키마 (commerce 원본 데이터는 건드리지 않습니다)
pg_lab_schema() {
  pg -qc "CREATE SCHEMA IF NOT EXISTS dd"
}
