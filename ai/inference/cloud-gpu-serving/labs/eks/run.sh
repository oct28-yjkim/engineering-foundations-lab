#!/usr/bin/env bash
# 01·02 강의 EKS LAB: Auto Mode 클러스터 + g6.xlarge GPU 노드 + vLLM + KEDA
#   source ai/inference/cloud-gpu-serving/labs/eks/run.sh
#   up; gpu_test; vllm_up; keda_up; load; down
# 비용: 클러스터 $0.10/h + g6.xlarge $0.805/h(대당, Auto Mode 관리비 별도) — us-east-2
# 이 스크립트는 AWS 계정 없이 검증할 수 없어 저장소에서 실행해 보지 못했습니다.
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$HERE/../aws-lab.sh"
export CLUSTER_NAME=${CLUSTER_NAME:-gpu-serving-lab}
LOCAL="$HERE/../local"

up() {
  echo "g6.xlarge 판매 AZ: $(offered g6.xlarge)"
  quota_check
  eksctl create cluster -f "$HERE/eksctl-cluster.yaml"    # 약 15분
  kubectl apply -f "$HERE/gpu-nodepool.yaml"
  kubectl get nodepool gpu-g6
  lab_start serving 0.10
}

gpu_test() {
  kubectl apply -f "$HERE/cuda-test.yaml"
  lab_start serving 0.91                                  # 클러스터 + g6.xlarge 1대
  kubectl get nodeclaims
  kubectl wait --for=jsonpath='{.status.phase}'=Succeeded pod/cuda-vectoradd --timeout=900s
  kubectl logs cuda-vectoradd
  kubectl get nodes -L node.kubernetes.io/instance-type,eks.amazonaws.com/instance-gpu-manufacturer
  kubectl delete pod cuda-vectoradd
}

vllm_up() {
  kubectl create namespace serving --dry-run=client -o yaml | kubectl apply -f -
  kubectl apply -f "$HERE/vllm.yaml"
  kubectl rollout status -n serving deploy/vllm --timeout=900s
  kubectl port-forward -n serving svc/vllm 8000:8000 >/dev/null 2>&1 &
  sleep 3
  curl --noproxy '*' -fsS localhost:8000/v1/models | jq .
}

keda_up() {
  helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null
  helm repo add kedacore https://kedacore.github.io/charts >/dev/null
  helm repo update >/dev/null
  helm upgrade --install prometheus prometheus-community/prometheus -n monitoring --create-namespace \
    --set alertmanager.enabled=false --set prometheus-pushgateway.enabled=false \
    --set server.global.scrape_interval=5s --wait
  helm upgrade --install keda kedacore/keda -n keda --create-namespace --wait
  kubectl apply -f "$HERE/scaledobject.yaml"
  kubectl get scaledobject,hpa -n serving
}

load() {
  # 클러스터 안에서 k6 실행. 실제 vLLM은 가짜보다 훨씬 많은 RPS를 받으므로 단계를 크게 잡습니다.
  kubectl create configmap k6-script -n serving --from-file="$LOCAL/saturation.js" \
    --dry-run=client -o yaml | kubectl apply -f -
  kubectl delete job k6-load -n serving --ignore-not-found
  sed -e 's|http://fake-vllm.serving.svc:8000|http://vllm.serving.svc:8000|' \
      -e 's|"4,8,12,16,20,24"|"5,10,20,30,40,50,60,70"|' "$LOCAL/k6-job.yaml" |
    sed -e 's|value: "fake-llm"|value: "lab-model"|' | kubectl apply -f -
  echo "관찰: kubectl get hpa -n serving -w   /   kubectl get nodeclaims -w"
}

down() {
  pkill -f "kubectl port-forward" || true
  kubectl delete -f "$HERE/scaledobject.yaml" --ignore-not-found
  kubectl delete -f "$HERE/vllm.yaml" --ignore-not-found
  helm uninstall keda -n keda 2>/dev/null
  helm uninstall prometheus -n monitoring 2>/dev/null
  kubectl delete -f "$HERE/gpu-nodepool.yaml" --ignore-not-found
  eksctl delete cluster --name "$CLUSTER_NAME" --region "$AWS_REGION"
  lab_cost serving
  gpu_left
  cluster_left
}
