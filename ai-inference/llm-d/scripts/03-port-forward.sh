#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
exec kubectl --context "$LAB_KUBE_CONTEXT" -n "$LAB_NAMESPACE" \
  port-forward --address 127.0.0.1 service/llmd-lab-epp 8001:8081 9091:9090
