#!/usr/bin/env bash
set -euo pipefail
[[ $(uname -m) == x86_64 ]] || { echo 'This lab requires x86_64.' >&2; exit 1; }
export DEBIAN_FRONTEND=noninteractive
apt-get update
apt-get install -y ca-certificates curl git jq python3-venv apache2-utils docker.io

# Only the dedicated extra VirtualBox disk is initialized, never the OS disk.
disk=/dev/sdb
[[ -b "$disk" ]] || { echo 'Missing lab data disk /dev/sdb. Inspect lsblk.' >&2; exit 1; }
[[ $(lsblk -dn -o TYPE "$disk") == disk ]] || exit 1
[[ $(lsblk -dn -o SIZE -b "$disk") -ge 130000000000 ]] || exit 1
label=$(blkid -s LABEL -o value "$disk" || true)
if [[ "$label" != kubeflow-data ]]; then
  [[ -z $(wipefs -n --noheadings "$disk") ]] || { echo 'Refusing a disk with existing signatures.' >&2; exit 1; }
  [[ $(lsblk -nr -o NAME "$disk" | wc -l) -eq 1 ]] || exit 1
  [[ -z $(lsblk -nr -o MOUNTPOINTS "$disk" | tr -d '[:space:]') ]] || exit 1
  mkfs.ext4 -L kubeflow-data "$disk"
fi
mkdir -p /srv/kubeflow
uuid=$(blkid -s UUID -o value "$disk")
grep -q "UUID=$uuid " /etc/fstab || printf 'UUID=%s /srv/kubeflow ext4 defaults 0 2\n' "$uuid" >> /etc/fstab
mountpoint -q /srv/kubeflow || mount /srv/kubeflow
mkdir -p /etc/docker
if [[ -f /etc/docker/daemon.json ]]; then
  jq -e '."data-root" == "/srv/kubeflow/docker"' /etc/docker/daemon.json >/dev/null || {
    echo 'Existing Docker configuration differs; inspect manually.' >&2; exit 1;
  }
else
  printf '{"data-root":"/srv/kubeflow/docker"}\n' > /etc/docker/daemon.json
fi
systemctl enable docker
systemctl restart docker
usermod -aG docker vagrant
cat > /etc/sysctl.d/99-kubeflow-lab.conf <<'EOF'
fs.inotify.max_user_instances=2280
fs.inotify.max_user_watches=1255360
EOF
sysctl --system >/dev/null
cat > /etc/profile.d/kubeflow-lab.sh <<'EOF'
export PATH="$HOME/.local/bin:$PATH"
export KUBECONFIG="$HOME/.kube/kubeflow-lab"
EOF
touch /etc/kubeflow-lab-vm
echo 'VM prepared. Log in with vagrant ssh, then run the cluster script manually.'
