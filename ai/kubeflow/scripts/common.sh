#!/usr/bin/env bash
set -euo pipefail
LAB_ROOT=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
# shellcheck source=../versions.env
source "$LAB_ROOT/versions.env"
[[ -f /etc/kubeflow-lab-vm && $(id -un) == vagrant ]] || {
  echo 'Run as vagrant inside this course VM.' >&2; exit 1;
}
export PATH="$HOME/.local/bin:$PATH"
export KUBECONFIG="$HOME/.kube/kubeflow-lab"
MANIFESTS="$HOME/kubeflow-manifests"
k() { kubectl --context kind-kubeflow "$@"; }
require_cluster() {
  [[ $(kubectl config current-context) == kind-kubeflow ]] || exit 1
  k get nodes
}
