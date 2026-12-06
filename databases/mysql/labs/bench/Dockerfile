# sysbench 1.0.20(Ubuntu 24.04 패키지) + Percona sysbench-tpcc 스크립트
# 빌드: docker build -t efl-sysbench databases/mysql/labs/bench
FROM ubuntu:24.04
RUN apt-get update \
 && apt-get install -y --no-install-recommends sysbench git ca-certificates \
 && git clone https://github.com/Percona-Lab/sysbench-tpcc /opt/sysbench-tpcc \
 && git -C /opt/sysbench-tpcc checkout f110afa \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /opt/sysbench-tpcc
