#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
docker info >/dev/null
[[ $(docker info --format '{{.NCPU}}') -ge 8 ]] || { echo 'Allocate at least 8 CPUs to the Docker engine.' >&2; exit 1; }
[[ $(docker info --format '{{.MemTotal}}') -ge 23000000000 ]] || { echo 'Allocate 24 GiB RAM to the Docker engine.' >&2; exit 1; }
if [[ "$LAB_RUNTIME" == vagrant ]]; then
  [[ $(df --output=avail -BG /srv/kubeflow | tail -1 | tr -dc 0-9) -ge 100 ]] || {
    echo 'Need at least 100 GiB free on the lab data disk.' >&2; exit 1;
  }
else
  echo 'WSL2: verify 180 GB host free space and Docker virtual-disk capacity before continuing.'
fi
if [[ ! -d "$MANIFESTS" ]]; then
  git clone --depth 1 --branch "$KCD_VERSION" https://github.com/kubeflow/community-distribution.git "$MANIFESTS"
fi
[[ $(git -C "$MANIFESTS" rev-parse HEAD) == "$KCD_COMMIT" ]] || { echo 'Manifest revision mismatch.' >&2; exit 1; }
if docker ps -a --format '{{.Names}}' | grep -q '^kubeflow-'; then
  echo 'Cluster containers already exist; inspect before retrying. No automatic deletion.' >&2
  exit 1
fi
mkdir -p "$HOME/.kube"
cd "$MANIFESTS"
# This pinned official helper creates 1 control-plane + 2 worker containers.
# Force the non-CI path: upstream CI-only cleanup must never run in this VM.
export GITHUB_ACTIONS=false
unset KIND_NODE_IMAGE KUBECTL_VERSION
bash tests/install_KinD_create_KinD_cluster_install_kustomize.sh
chmod 600 "$KUBECONFIG"
k wait --for=condition=Ready nodes --all --timeout=300s
k get storageclass
mkdir -p "$LAB_ROOT/runs"
{ git rev-parse HEAD; kind version; kubectl version; kustomize version; docker version; } > "$LAB_ROOT/runs/versions.txt"
echo "Cluster ready. Next: bash $LAB_ROOT/scripts/02-install.sh"
