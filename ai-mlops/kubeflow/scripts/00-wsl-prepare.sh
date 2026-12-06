#!/usr/bin/env bash
set -euo pipefail
LAB_ROOT=$(cd "$(dirname "$0")/.." && pwd)
[[ $(uname -m) == x86_64 ]] || { echo 'This lab requires x86_64.' >&2; exit 1; }
# Works in WSL2 Ubuntu and on native Linux hosts (Ubuntu, Amazon Linux) with a local Docker engine.
[[ $(uname -s) == Linux ]] || { echo 'Run inside WSL2 or on a Linux host.' >&2; exit 1; }
[[ $(id -u) -ne 0 ]] || { echo 'Run as your normal user, not root.' >&2; exit 1; }
case "$LAB_ROOT" in
  /mnt/*) echo 'Clone the repository into the WSL Linux filesystem, for example ~/src.' >&2; exit 1 ;;
esac
for command in docker git curl jq python3 htpasswd; do
  command -v "$command" >/dev/null || { echo "Missing dependency: $command" >&2; exit 1; }
done
[[ $(docker info --format '{{.OSType}}') == linux ]] || exit 1
echo 'Docker context:'
docker context show
echo 'Docker engine resource budget:'
docker info --format 'CPUs={{.NCPU}} MemoryBytes={{.MemTotal}}'
echo 'This course will create a dedicated kind cluster named kubeflow on that engine.'
mkdir -p "$HOME/.config/kubeflow-course"
printf '%s\n' "$LAB_ROOT" > "$HOME/.config/kubeflow-course/wsl2"
echo 'Preparation recorded. Next: bash scripts/01-cluster.sh'
