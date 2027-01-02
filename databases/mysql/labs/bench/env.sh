# MySQL 벤치마크 LAB 공통 함수. 저장소 루트에서: source databases/mysql/labs/bench/env.sh
MY_COMPOSE=databases/mysql/compose.yaml
MY_NET=engineering-foundations-mysql-lab_default

# 컨테이너 안의 mysql 클라이언트(root). 예) myroot -e "SELECT VERSION()"
myroot() {
  docker compose -f "$MY_COMPOSE" exec -T mysql sh -c 'MYSQL_PWD="$MYSQL_ROOT_PASSWORD" exec mysql -uroot "$@"' sh "$@"
}

# sysbench 컨테이너를 MySQL과 같은 Docker 네트워크에서 실행. 예) sb oltp_read_write --threads=4 run
# (Compose가 호스트 포트를 열지 않으므로 서비스 이름 mysql로 접속합니다)
SB_CONN="--db-driver=mysql --mysql-host=mysql --mysql-user=sb --mysql-password=sb_lab_pw --mysql-db=sbtest"
sb() {
  docker run --rm -i --network "$MY_NET" efl-sysbench sysbench "$1" $SB_CONN "${@:2}"
}
# TPC-C 유사 스크립트. 예) sbtpcc --tables=1 --scale=2 prepare
sbtpcc() {
  docker run --rm -i --network "$MY_NET" efl-sysbench ./tpcc.lua $SB_CONN "$@"
}
