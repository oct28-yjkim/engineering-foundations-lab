#!/bin/bash
# 모든 노드: 공유 볼륨의 munge 키를 설치하고 munged → (node1만 slurmctld) → slurmd 순서로 기동
set -euo pipefail
KEY_DIR=/shared/munge
if [ "$(hostname)" = node1 ] && [ ! -f "$KEY_DIR/munge.key" ]; then
  mkdir -p "$KEY_DIR"
  dd if=/dev/urandom bs=1 count=1024 of="$KEY_DIR/munge.key" status=none
fi
until [ -f "$KEY_DIR/munge.key" ]; do sleep 1; done
install -o munge -g munge -m 400 "$KEY_DIR/munge.key" /etc/munge/munge.key
su -s /bin/sh munge -c /usr/sbin/munged
if [ "$(hostname)" = node1 ]; then
  slurmctld
fi
exec slurmd -D -s
