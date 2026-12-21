#!/usr/bin/env bash
set -euo pipefail
LLMD_LAB=$(cd "$(dirname "$0")/.." && pwd)
source "$LLMD_LAB/versions.env"
docker info >/dev/null
[[ $(kind version) == *"$KIND_VERSION"* ]] || { echo "Use kind $KIND_VERSION" >&2; exit 1; }
if kind get clusters 2>/dev/null | grep -qx llmd-lab; then
  echo 'llmd-lab already exists; inspect it. Nothing deleted.' >&2; exit 1
fi
mkdir -p "$LLMD_LAB/runs"
kind create cluster --name llmd-lab --image "$KIND_NODE" \
  --kubeconfig "$LLMD_LAB/runs/kubeconfig" --wait 180s
echo "export KUBECONFIG=$LLMD_LAB/runs/kubeconfig"
echo 'export LAB_KUBE_CONTEXT=kind-llmd-lab'
