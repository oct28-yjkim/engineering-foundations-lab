#!/bin/bash
# 모든 노드: 공유 볼륨의 munge 키를 설치하고 munged → (node1만 slurmctld) → slurmd 순서로 기동
set -euo pipefail
# cgroup v2 호스트(GitHub 러너, 최신 Ubuntu): 컨테이너 cgroup 루트에 프로세스가 있으면
# "no internal processes" 규칙 때문에 slurmd가 subtree_control을 켜지 못해 기동에 실패합니다.
# docker-in-docker처럼 지금 프로세스를 하위 cgroup(init)으로 옮기고 컨트롤러를 켭니다. v1이면 건너뜁니다.
if [ -f /sys/fs/cgroup/cgroup.controllers ]; then
  # IgnoreSystemd=yes일 때 slurmd는 system.slice/<노드>_slurmstepd.scope만 mkdir하므로 부모를 미리 만듭니다.
  mkdir -p /sys/fs/cgroup/init /sys/fs/cgroup/system.slice
  xargs -rn1 < /sys/fs/cgroup/cgroup.procs > /sys/fs/cgroup/init/cgroup.procs 2>/dev/null || :
  sed -e 's/ / +/g' -e 's/^/+/' < /sys/fs/cgroup/cgroup.controllers > /sys/fs/cgroup/cgroup.subtree_control 2>/dev/null || :
fi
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
