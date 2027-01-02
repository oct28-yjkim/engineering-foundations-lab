#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
[[ ${CONFIRM_LAB_CLEANUP:-} == llmd-lab ]] || { echo 'Set CONFIRM_LAB_CLEANUP=llmd-lab after saving evidence.' >&2; exit 1; }
h uninstall "$LAB_RELEASE" -n "$LAB_NAMESPACE"
k delete namespace "$LAB_NAMESPACE"
echo 'Shared CRDs and cluster were retained. kind delete cluster --name llmd-lab is a separate choice.'
