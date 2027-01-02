#!/usr/bin/env bash
set -euo pipefail
LLMD_LAB=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
source "$LLMD_LAB/versions.env"
: "${LAB_KUBE_CONTEXT:?set LAB_KUBE_CONTEXT=kind-llmd-lab, or your dedicated GPU lab context}"
k() { kubectl --context "$LAB_KUBE_CONTEXT" "$@"; }
h() { helm --kube-context "$LAB_KUBE_CONTEXT" "$@"; }
mkdir -p "$LLMD_LAB/runs"
