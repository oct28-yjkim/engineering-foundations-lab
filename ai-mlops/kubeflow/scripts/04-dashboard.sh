#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
require_cluster
if [[ "$LAB_RUNTIME" == vagrant ]]; then
  echo 'Keep running. In a second host terminal: vagrant ssh -- -L 8080:127.0.0.1:8080'
else
  echo 'Keep running. Open http://localhost:8080 in the Windows browser.'
fi
exec kubectl --context kind-kubeflow -n istio-system port-forward --address=127.0.0.1 svc/istio-ingressgateway 8080:80
