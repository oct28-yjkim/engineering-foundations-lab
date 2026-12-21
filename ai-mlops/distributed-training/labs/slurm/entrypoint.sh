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
  # 루트와 system.slice 양쪽에서 컨트롤러를 아래로 내려 줍니다(systemd가 있는 실서버와 같은 모양).
  # system.slice에서 막히면 slurmstepd가 잡 cgroup을 못 만들어 srun이 "Task launch failed"로 끝납니다.
  for d in /sys/fs/cgroup /sys/fs/cgroup/system.slice; do
    for c in $(cat /sys/fs/cgroup/cgroup.controllers); do
      echo "+$c" > "$d/cgroup.subtree_control" 2>/dev/null || :
    done
  done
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
# slurmd를 PID 1로 exec하지 않습니다. cgroup v2에서 slurmstepd는 /proc/1/cgroup을 기준으로
# slurmd 자리(system.slice/<노드>_slurmstepd.scope)를 계산하는데, PID 1이 slurmd이면 그 안으로
# 옮겨간 뒤라 경로가 두 번 겹쳐 srun이 "Task launch failed"로 끝납니다(실서버의 PID 1은 systemd).
slurmd -D -s &
pid=$!
trap 'kill -TERM "$pid" 2>/dev/null' TERM INT
wait "$pid"
