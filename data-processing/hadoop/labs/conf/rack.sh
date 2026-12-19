#!/usr/bin/env bash
# HDFS·YARN 랙 매핑 스크립트(net.topology.script.file.name). 인자로 IP나 호스트 이름이 여러 개 오면
# 한 줄씩 랙 경로를 출력합니다. LAB 배치: worker1·worker2 = /rack1, worker3 = /rack2.
for host in "$@"; do
  name=$(getent hosts "$host" | awk '{print $2; exit}')
  case "${name:-$host}" in
    *worker3*) echo /rack2 ;;
    *worker*)  echo /rack1 ;;
    *)        echo /default-rack ;;
  esac
done
