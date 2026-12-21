#!/usr/bin/env bash
# Explicit, disposable lab targets only. Never modify the default namespace.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
ctx=$(kubectl config current-context)
case "${1:-}" in
  kind) [[ "$ctx" == kind-efl-rollout ]] || { echo 'Expected kind-efl-rollout' >&2; exit 1; } ;;
  gke)
    : "${LAB_ID:?Source the GCP lab environment first}" "${PROJECT:?}" "${ZONE:?}" "${CLUSTER:?}"
    [[ "$PROJECT" == "$LAB_ID-lab" && "$CLUSTER" == "$LAB_ID-gke" &&
       "$ctx" == "gke_${PROJECT}_${ZONE}_${CLUSTER}" ]] || { echo 'Unexpected GKE target' >&2; exit 1; }
    label=$(gcloud projects describe "$PROJECT" --format='value(labels.labid)')
    [[ "$label" == "$LAB_ID" ]] || { echo 'No matching lab label' >&2; exit 1; } ;;
  *) echo 'Usage: bash rollout.sh kind|gke' >&2; exit 2 ;;
esac
ns=efl-rollout-$(od -An -N6 -tx1 /dev/urandom | tr -d ' \n')
k() { kubectl --context="$ctx" -n "$ns" --request-timeout=150s "$@"; }
echo "context=$ctx namespace=$ns"
kubectl --context="$ctx" create namespace "$ns"
cleanup() {
  rc=$?
  trap - EXIT
  if ((rc != 0)); then
    k get pods -o wide || true
    k get events --sort-by=.metadata.creationTimestamp | tail -15 || true
  fi
  kubectl --context="$ctx" delete namespace "$ns" --timeout=120s || {
    echo "Check remaining namespace $ns in $ctx" >&2; exit 1;
  }
  exit "$rc"
}
trap cleanup EXIT
k apply -f "$here/rollout.yaml"
ready() { k rollout status deployment/orders --timeout=120s; }
observe() { k exec -i observer -- python - "$1" < "$here/observe.py"; }
ready
k wait --for=condition=Ready pod/observer --timeout=120s
k get pods -o wide
k get pdb
observe baseline
for stage in unsafe gated; do
  observe "$stage" &
  observer_pid=$!
  sleep 3
  if [[ "$stage" == unsafe ]]; then
    k patch deployment orders --type=strategic -p '{"spec":{"template":{"spec":{"containers":[{"name":"api","readinessProbe":null,"env":[{"name":"VERSION","value":"v2"}]}]}}}}'
  else
    k set env deployment/orders VERSION=v2
  fi
  ready
  wait "$observer_pid"
  k rollout undo deployment/orders
  ready
  observe rollback
done
