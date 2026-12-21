#!/usr/bin/env bash
# MySQL LAB 환경. 저장소 루트에서: source databases/mysql/labs/env.sh
# Ubuntu·Amazon Linux 공용. 호스트 포트 없이 컨테이너 안 Unix socket으로 접속합니다(호스트 mysql client 불필요).
MY_COMPOSE_FILE="${MY_COMPOSE_FILE:-databases/mysql/compose.yaml}"
MY_PROJECT="engineering-foundations-mysql-lab"
MY_LAB_DB="${MY_LAB_DB:-efl_lab}"      # 강의 SQL을 실행하는 개인 schema

# 컨테이너 안 mysql client(root, socket). 예: my -e "SELECT VERSION()"   my efl_lab < file.sql
my() {
  docker compose -f "$MY_COMPOSE_FILE" exec -T mysql sh -c \
    'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql --no-defaults --no-login-paths --default-character-set=utf8mb4 --protocol=socket --socket=/var/run/mysqld/mysqld.sock -uroot "$@"' mysql "$@"
}
# 개인 schema(efl_lab)에서 실행. 표 형식으로 출력합니다. 예: myl <<< "SELECT 1"
myl() { my --table "$MY_LAB_DB" "$@"; }
# 개인 schema에서 머리글·표 없이 원문 그대로(EXPLAIN FORMAT=TREE처럼 여러 줄 값). 예: myr -e "EXPLAIN FORMAT=TREE SELECT ..."
myr() { my -N -r --batch "$MY_LAB_DB" "$@"; }
# 개인 schema를 비우고 새로 만듭니다(다른 DB는 건드리지 않음).
my_lab_schema() { my -e "DROP DATABASE IF EXISTS \`$MY_LAB_DB\`; CREATE DATABASE \`$MY_LAB_DB\`"; }
# 컨테이너 안에서 셸 명령 한 줄(MYSQL_PWD 설정됨). 예: mysh 'ls /var/lib/mysql'   mysh 'mysqldump -uroot efl_lab'
mysh() { docker compose -f "$MY_COMPOSE_FILE" exec -T mysql sh -c 'export MYSQL_PWD="$MYSQL_ROOT_PASSWORD"; '"$1"; }
# 컨테이너 안 파일을 호스트로 복사(바이트 분석용). 예: mycp /var/lib/mysql/efl_lab/fmt.ibd "$LAB_TMP/fmt.ibd"
mycp() { docker compose -f "$MY_COMPOSE_FILE" cp "mysql:$1" "$2" 2>/dev/null; }
# 데이터 파일 바이트 해석 도구(labs/innodb_files.py)
ibf() { python3 "$(dirname "$MY_COMPOSE_FILE")/labs/innodb_files.py" "$@"; }

# ---- 두 번째 서버 replica (05강 복원 대상, 06강 복제본) ----
my2() {
  docker compose -f "$MY_COMPOSE_FILE" --profile replica exec -T replica sh -c \
    'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql --no-defaults --no-login-paths --default-character-set=utf8mb4 --protocol=socket --socket=/var/run/mysqld/mysqld.sock -uroot "$@"' mysql "$@"
}
my2l() { my2 --table "$@"; }
# 두 번째 서버를 데이터째 지우고 새로 띄웁니다. 실제 서버(@@skip_networking=0)가 뜰 때까지 기다립니다.
my2_fresh() {
  docker compose -f "$MY_COMPOSE_FILE" --profile replica rm -sfv replica >/dev/null 2>&1
  docker compose -f "$MY_COMPOSE_FILE" --profile replica up -d --wait replica >/dev/null 2>&1 || { echo "FAIL: replica 기동 실패"; return 1; }
  local i
  for i in $(seq 1 120); do
    [ "$(my2 -N -e 'SELECT @@skip_networking' 2>/dev/null)" = "0" ] && break
    sleep 1
  done
  [ "$(my2 -N -e 'SELECT @@skip_networking' 2>/dev/null)" = "0" ] || { echo "FAIL: replica가 120초 안에 뜨지 않음"; return 1; }
  echo "replica 준비 완료: server_id=$(my2 -N -e 'SELECT @@server_id')"
}

# ---- LAB 표준 함수 (foundations/lab-standard.md) ----
# 기동하고 Healthy까지 대기, 개인 schema 준비. 두 번 불러도 안전합니다.
lab_up() {
  local out
  out="$(docker compose -f "$MY_COMPOSE_FILE" up -d --wait 2>&1)" || { echo "$out"; echo "FAIL: mysql 기동 실패"; return 1; }
  # 첫 기동의 초기화용 임시 서버(--skip-networking)에도 healthcheck가 통과하므로, 실제 서버가 뜰 때까지 기다립니다.
  local i
  for i in $(seq 1 120); do
    [ "$(my -N -e 'SELECT @@skip_networking' 2>/dev/null)" = "0" ] && break
    sleep 1
  done
  [ "$(my -N -e 'SELECT @@skip_networking' 2>/dev/null)" = "0" ] || { echo "FAIL: 초기화 후 실제 서버가 120초 안에 뜨지 않음"; return 1; }
  my -e "CREATE DATABASE IF NOT EXISTS \`$MY_LAB_DB\`" || { echo "FAIL: 개인 schema 생성 실패"; return 1; }
  echo "준비 완료: MySQL $(my -N -e 'SELECT VERSION()'), schema $MY_LAB_DB"
}

# 컨테이너·볼륨·네트워크를 모두 지웁니다.
lab_down() {
  docker compose -f "$MY_COMPOSE_FILE" --profile replica down -v --remove-orphans >/dev/null 2>&1
  local left
  left="$(docker ps -aq --filter label=com.docker.compose.project=$MY_PROJECT)$(docker volume ls -q --filter label=com.docker.compose.project=$MY_PROJECT)"
  [ -z "$left" ] && echo "남은 것 없음: 컨테이너·볼륨 삭제됨" || echo "남은 것: $left"
}

# 내구성 설정과 InnoDB 쓰기·읽기를 확인합니다.
lab_check() {
  local out
  out="$(my -N -e "SELECT @@innodb_flush_log_at_trx_commit, @@sync_binlog, @@gtid_mode, @@default_storage_engine" 2>&1)" \
    || { echo "FAIL: mysql 접속 실패: $out"; return 1; }
  [ "$(echo "$out" | tr -s '\t' ' ')" = "1 1 ON InnoDB" ] || { echo "FAIL: 설정이 compose와 다름: $out"; return 1; }
  out="$(my -N "$MY_LAB_DB" -e "CREATE TABLE lab_check (id INT PRIMARY KEY) ENGINE=InnoDB; INSERT INTO lab_check VALUES (1); SELECT COUNT(*) FROM lab_check; DROP TABLE lab_check;" 2>&1)"
  [ "$out" = "1" ] || { echo "FAIL: InnoDB 쓰기·읽기 실패: $out"; return 1; }
  echo "OK: 내구성 설정(1/1/GTID ON), InnoDB 쓰기·읽기 정상"
}
