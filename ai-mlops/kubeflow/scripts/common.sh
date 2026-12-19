#!/usr/bin/env bash
set -euo pipefail
LAB_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=../versions.env
source "$LAB_ROOT/versions.env"
if [[ -f /etc/kubeflow-lab-vm && $(id -un) == vagrant ]]; then
  LAB_RUNTIME=vagrant
elif [[ -f "$HOME/.config/kubeflow-course/wsl2" ]] &&
     [[ $(cat "$HOME/.config/kubeflow-course/wsl2") == "$LAB_ROOT" ]]; then
  if grep -qi microsoft /proc/sys/kernel/osrelease; then LAB_RUNTIME=wsl2; else LAB_RUNTIME=linux; fi
else
  echo 'Run in the course Vagrant VM, or complete 00-wsl-prepare.sh in WSL2 or on a Linux host.' >&2
  exit 1
fi
export PATH="$HOME/.local/bin:$PATH"
export KUBECONFIG="$HOME/.kube/kubeflow-lab"
MANIFESTS="$HOME/kubeflow-manifests"
k() { kubectl --context kind-kubeflow "$@"; }
require_cluster() {
  [[ $(kubectl config current-context) == kind-kubeflow ]] || exit 1
  k get nodes
}
