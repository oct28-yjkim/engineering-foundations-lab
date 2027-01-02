#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/common.sh"
k cluster-info
k create namespace "$LAB_NAMESPACE" --dry-run=client -o yaml | k apply -f -
# Use only a dedicated lab cluster: this is a cluster-scoped CRD installation.
k apply -f "https://github.com/kubernetes-sigs/gateway-api-inference-extension/releases/download/$GAIE_VERSION/v1-manifests.yaml"
k wait --for=condition=Established crd/inferencepools.inference.networking.k8s.io --timeout=120s
k apply -f "$LLMD_LAB/manifests/simulator.yaml"
k -n "$LAB_NAMESPACE" rollout status deployment/llmd-sim --timeout=300s
h template "$LAB_RELEASE" "$ROUTER_CHART" --version "$ROUTER_CHART_VERSION" \
  -n "$LAB_NAMESPACE" -f "$LLMD_LAB/values/router.yaml" > "$LLMD_LAB/runs/router-rendered.yaml"
h upgrade --install "$LAB_RELEASE" "$ROUTER_CHART" --version "$ROUTER_CHART_VERSION" \
  -n "$LAB_NAMESPACE" -f "$LLMD_LAB/values/router.yaml" --wait --timeout 5m
k -n "$LAB_NAMESPACE" get pods,inferencepool,svc
{ kind version; helm version --short; k version; } > "$LLMD_LAB/runs/versions.txt"
