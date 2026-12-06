#!/usr/bin/env bash
# 02 강의 로컬 LAB: kind + Prometheus + KEDA + 가짜 vLLM + k6
#   source ai/inference/cloud-gpu-serving/labs/local/run.sh
#   up; install; deploy; load; watch_scale; down
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)

up() {
  kind create cluster --config "$HERE/kind.yaml"
  kubectl create namespace serving
  kubectl create namespace monitoring
}

install() {
  helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null
  helm repo add kedacore https://kedacore.github.io/charts >/dev/null
  helm repo update >/dev/null
  # prometheus 차트의 기본 scrape 설정은 prometheus.io/scrape 어노테이션이 붙은 Pod를 수집합니다
  helm upgrade --install prometheus prometheus-community/prometheus -n monitoring \
    --set alertmanager.enabled=false --set prometheus-pushgateway.enabled=false \
    --set server.global.scrape_interval=5s --wait
  helm upgrade --install keda kedacore/keda -n keda --create-namespace --wait
  kubectl get pods -n monitoring
  kubectl get pods -n keda
}

deploy() {
  kubectl create configmap fake-vllm-script -n serving --from-file="$HERE/fake_vllm.py" \
    --dry-run=client -o yaml | kubectl apply -f -
  kubectl apply -f "$HERE/fake-vllm.yaml"
  kubectl rollout status -n serving deploy/fake-vllm
  kubectl apply -f "$HERE/scaledobject.yaml"
  kubectl get scaledobject -n serving
  kubectl get hpa -n serving
}

load() {
  kubectl create configmap k6-script -n serving --from-file="$HERE/saturation.js" \
    --dry-run=client -o yaml | kubectl apply -f -
  kubectl delete job k6-load -n serving --ignore-not-found
  kubectl apply -f "$HERE/k6-job.yaml"
}

watch_scale() {
  # 10초마다 replica 수, HPA가 본 지표, 대기열 합계
  while true; do
    printf '%s replicas=%s ' "$(date +%H:%M:%S)" "$(kubectl get deploy fake-vllm -n serving -o jsonpath='{.status.readyReplicas}')"
    kubectl get hpa -n serving --no-headers -o custom-columns=TARGETS:.status.currentMetrics[*].external.current.averageValue | tr '\n' ' '
    echo
    sleep 10
  done
}

promq() {
  # 사용: promq 'sum(vllm:num_requests_waiting)'
  kubectl exec -n monitoring deploy/prometheus-server -c prometheus-server -- \
    wget -qO- "http://localhost:9090/api/v1/query?query=$(python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1]))' "$1")"
  echo
}

down() {
  kind delete cluster --name autoscale-lab
}
