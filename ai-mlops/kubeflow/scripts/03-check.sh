#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
require_cluster
k wait --for=condition=Ready nodes --all --timeout=300s
for ns in cert-manager istio-system auth oauth2-proxy kubeflow kubeflow-system kubeflow-workspaces kserve knative-serving "$KF_NAMESPACE"; do
  k -n "$ns" wait --for=condition=Available deployment --all --timeout=900s
done
k -n kubeflow wait --for=condition=Established crd/profiles.kubeflow.org --timeout=60s
k get pods -A
k get pvc -A
k get storageclass
# StatefulSets and DaemonSets are checked independently of Deployments.
while read -r ns name; do
  k -n "$ns" rollout status "statefulset/$name" --timeout=900s
done < <(k get statefulsets -A -o json | jq -r '.items[] | [.metadata.namespace, .metadata.name] | @tsv')
while read -r ns name; do
  k -n "$ns" rollout status "daemonset/$name" --timeout=900s
done < <(k get daemonsets -A -o json | jq -r '.items[] | [.metadata.namespace, .metadata.name] | @tsv')
k get statefulsets -A -o json | jq -e 'all(.items[]; (.status.readyReplicas // 0) == (.spec.replicas // 1))' >/dev/null
k get pvc -A -o json | jq -e '(.items | length > 0) and all(.items[]; .status.phase == "Bound")' >/dev/null
echo 'Infrastructure checks passed. Complete UI login and LAB 03 run checks separately.'
