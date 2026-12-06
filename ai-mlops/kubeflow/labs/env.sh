#!/usr/bin/env bash
# Kubeflow LAB 환경. checkout 루트(Vagrant는 /workspace)에서: source ai-mlops/kubeflow/labs/env.sh
# 필요: Docker 8 CPU·24 GiB RAM, kind v0.33.0, kubectl, kustomize v5.8.1 (environment.md). GPU 불필요.
KF_LAB="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export KF_LAB
export KUBECONFIG="$HOME/.kube/kubeflow-lab"
export KF_NAMESPACE="${KF_NAMESPACE:-kubeflow-user-example-com}"

# LAB 표준 함수(foundations/lab-standard.md)
# lab_up: kind 클러스터(1 control-plane + 2 worker) 생성 → KCD 26.10.0 설치 → 인프라 점검. 이미 있으면 점검만.
lab_up() {
  if ! docker ps --format '{{.Names}}' | grep -q '^kubeflow-control-plane$'; then
    bash "$KF_LAB/scripts/01-cluster.sh" || { echo "FAIL: 01-cluster.sh 실패"; return 1; }
    bash "$KF_LAB/scripts/02-install.sh" || { echo "FAIL: 02-install.sh 실패"; return 1; }
  fi
  bash "$KF_LAB/scripts/03-check.sh" >/dev/null || { echo "FAIL: 03-check.sh 인프라 점검 실패"; return 1; }
  echo "Kubeflow 준비됨(context kind-kubeflow, namespace $KF_NAMESPACE)"
}
# lab_down: kind 클러스터 kubeflow 삭제(설치에 수십 분이 걸리므로 다 끝났을 때만)
lab_down() {
  kind delete cluster --name kubeflow >/dev/null 2>&1
  pkill -f "port-forward.*$KF_NAMESPACE" 2>/dev/null
  if docker ps -a --format '{{.Names}}' | grep -q '^kubeflow-'; then echo "FAIL: kubeflow-* 컨테이너가 남아 있음"; return 1; fi
  echo "정리 완료: kind 클러스터 kubeflow 없음(~/kubeflow-manifests 사본과 runs/는 남김)"
}
# lab_check: 노드 Ready, 프로필 namespace, Pipelines·KServe 컨트롤러 Available
lab_check() {
  kubectl --context kind-kubeflow wait --for=condition=Ready nodes --all --timeout=60s >/dev/null 2>&1 || { echo "FAIL: 노드가 Ready가 아님"; return 1; }
  kubectl --context kind-kubeflow get namespace "$KF_NAMESPACE" >/dev/null 2>&1 || { echo "FAIL: 프로필 namespace $KF_NAMESPACE 없음"; return 1; }
  kubectl --context kind-kubeflow -n kubeflow wait --for=condition=Available deployment/ml-pipeline --timeout=60s >/dev/null 2>&1 || { echo "FAIL: ml-pipeline이 Available이 아님"; return 1; }
  kubectl --context kind-kubeflow -n kserve wait --for=condition=Available deployment --all --timeout=60s >/dev/null 2>&1 || { echo "FAIL: KServe 컨트롤러가 Available이 아님"; return 1; }
  echo "OK: 노드 Ready, $KF_NAMESPACE, ml-pipeline, KServe"
}
