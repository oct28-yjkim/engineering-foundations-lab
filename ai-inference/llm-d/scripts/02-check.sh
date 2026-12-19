#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
stamp=$(date -u +%Y%m%dT%H%M%SZ)
dir="$LLMD_LAB/runs/$stamp"
mkdir -p "$dir"
k -n "$LAB_NAMESPACE" get pods,inferencepool,svc -o wide | tee "$dir/resources.txt"
k -n "$LAB_NAMESPACE" get events --sort-by=.lastTimestamp > "$dir/events.txt"
k -n "$LAB_NAMESPACE" get deployment -o yaml > "$dir/deployments.yaml"
for pod in $(k -n "$LAB_NAMESPACE" get pods -l app=llmd-lab-model -o name); do
  name=${pod#pod/}
  k get --raw "/api/v1/namespaces/$LAB_NAMESPACE/pods/$name:8000/proxy/metrics" > "$dir/$name.metrics"
done
h get values "$LAB_RELEASE" -n "$LAB_NAMESPACE" -a > "$dir/helm-values.yaml"
echo "Saved $dir"
