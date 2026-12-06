#!/usr/bin/env bash
# 03 강의 LAB: KubeRay + Megatron Bridge LoRA (EKS Auto Mode, g6e.12xlarge 1대)
# 튜토리얼 원본 매니페스트(고정 커밋)를 그대로 쓰고, 단계마다 함수로 나눴습니다.
#
#   source ai/mlops/distributed-training/labs/kuberay/run.sh
#   step0_get; step1_cluster; step2_nodes; step3_image; step4_operator; step5_submit
#   watch_job; verify; fetch_adapter; cleanup
#
# 비용: g6e.12xlarge $10.493 + Auto Mode 관리비 $0.818 + EKS $0.10 = 약 $11.41/h (us-east-2)
# 이 스크립트는 AWS 계정 없이 검증할 수 없어 저장소에서 실행해 보지 못했습니다. labs/validation.md 참고.

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$HERE/../aws-lab.sh"
export CLUSTER_NAME=${CLUSTER_NAME:-megatron-ray-lab}
LAB_DIR="$TUT_LABS/megatron-kuberay"

step0_get() {
  tut_get
  quota_check
  echo "g6e.12xlarge 판매 AZ: $(offered g6e.12xlarge)"
}

step1_cluster() {
  # 매니페스트의 metadata.name / region을 바꿨다면 CLUSTER_NAME, AWS_REGION도 맞춥니다
  (cd "$LAB_DIR" && eksctl create cluster -f manifests/eksctl-cluster.yaml) || return 1
  lab_start megatron 0.10     # 클러스터만 있을 때 요금. GPU 노드가 뜨면 step5에서 다시 시작
  export NODE_ROLE=$(kubectl get nodeclass default -o jsonpath='{.spec.role}')
  echo "Auto Mode 노드 역할: $NODE_ROLE"
}

step2_nodes() {
  [ -n "$NODE_ROLE" ] || export NODE_ROLE=$(kubectl get nodeclass default -o jsonpath='{.spec.role}')
  (cd "$LAB_DIR" &&
    sed -i.bak -e "s|REPLACE_WITH_NODE_ROLE|${NODE_ROLE}|" \
               -e "s|REPLACE_WITH_CLUSTER_NAME|${CLUSTER_NAME}|" manifests/gpu-nodeclass.yaml &&
    kubectl apply -f manifests/gpu-nodeclass.yaml &&
    kubectl apply -f manifests/gpu-nodepool.yaml &&
    kubectl apply -f manifests/storage.yaml)
  kubectl get nodeclass gpu-g6e
  kubectl get nodepool gpu-g6e
  kubectl get pvc megatron-data          # 첫 Pod가 마운트할 때까지 Pending이 정상
}

step3_image() {
  # NeMo 26.08 기반 18GiB 이미지. 빌드 머신에 디스크 100GB 필요
  export ECR="$(aws sts get-caller-identity --query Account --output text).dkr.ecr.${AWS_REGION}.amazonaws.com"
  export IMAGE="${ECR}/megatron-bridge-ray:nemo26.08-ray2.56.1"
  aws ecr create-repository --region "$AWS_REGION" --repository-name megatron-bridge-ray >/dev/null 2>&1 || true
  aws ecr get-login-password --region "$AWS_REGION" | docker login --username AWS --password-stdin "$ECR"
  (cd "$LAB_DIR" && docker buildx build --platform linux/amd64 -f Dockerfile.bridge -t "$IMAGE" --push .)
}

step4_operator() {
  helm repo add kuberay https://ray-project.github.io/kuberay-helm/ >/dev/null
  helm repo update >/dev/null
  helm install kuberay-operator kuberay/kuberay-operator --version 1.7.0 \
    --namespace kuberay-system --create-namespace
  kubectl get pods -n kuberay-system
}

step5_submit() {
  [ -n "$IMAGE" ] || { echo "IMAGE가 비어 있습니다. step3_image 먼저"; return 1; }
  (cd "$LAB_DIR" &&
    kubectl create configmap megatron-launcher \
      --from-file=launch_bridge_finetune.py=scripts/launch_bridge_finetune.py &&
    sed -i.bak "s|REPLACE_WITH_IMAGE|${IMAGE}|g" manifests/finetune-rayjob.yaml &&
    kubectl apply -f manifests/finetune-rayjob.yaml)
  lab_start megatron 11.41
}

watch_job() {
  kubectl get rayjob qwen3-lora
  kubectl get nodeclaims
  export RC=$(kubectl get rayjob qwen3-lora -o jsonpath='{.status.rayClusterName}')
  export HEAD=$(kubectl get pod -l ray.io/cluster=${RC},ray.io/node-type=head -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
  export WORKER=$(kubectl get pod -l ray.io/cluster=${RC},ray.io/node-type=worker -o jsonpath='{.items[0].metadata.name}' 2>/dev/null)
  echo "RayCluster=$RC head=$HEAD worker=$WORKER"
  echo "로그: kubectl logs -f $HEAD -c ray-job-submitter"
  lab_cost megatron
}

verify() {
  kubectl exec "$WORKER" -- nvidia-smi --query-gpu=index,name,memory.used,memory.total,driver_version --format=csv
  kubectl exec "$HEAD" -c ray-head -- ray status | grep -E "GPU|CPU"
  kubectl logs "$HEAD" -c ray-job-submitter | grep -E "NCCL INFO (Channel|Using network|ncclCommInitRank)" | head -20
  kubectl exec "$WORKER" -- ls -la /data/adapters/qwen3-8b-lora /data/checkpoints/qwen3-8b-lora
}

fetch_adapter() {
  # RayCluster는 잡이 끝나고 10분 뒤 삭제됩니다. 그 전에 복사합니다.
  mkdir -p "$LAB_WS/out"
  kubectl cp "$WORKER:/data/adapters/qwen3-8b-lora" "$LAB_WS/out/qwen3-8b-lora"
  ls -la "$LAB_WS/out/qwen3-8b-lora"
}

cleanup() {
  kubectl delete rayjob qwen3-lora --ignore-not-found
  kubectl delete configmap megatron-launcher --ignore-not-found
  helm uninstall kuberay-operator -n kuberay-system
  (cd "$LAB_DIR" &&
    kubectl delete -f manifests/storage.yaml --ignore-not-found &&      # EBS 볼륨(모델 캐시·체크포인트)도 삭제됨
    kubectl delete -f manifests/gpu-nodepool.yaml --ignore-not-found &&
    kubectl delete -f manifests/gpu-nodeclass.yaml --ignore-not-found)
  eksctl delete cluster --name "$CLUSTER_NAME" --region "$AWS_REGION"
  aws ecr delete-repository --region "$AWS_REGION" --repository-name megatron-bridge-ray --force >/dev/null 2>&1 || true
  lab_cost megatron
  gpu_left
  cluster_left
}
