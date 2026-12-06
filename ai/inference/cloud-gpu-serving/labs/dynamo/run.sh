#!/usr/bin/env bash
# 03 강의 LAB: NVIDIA Dynamo KV-aware 라우팅 (EKS Auto Mode, g6e.xlarge 2대, Qwen3-8B)
# 튜토리얼 원본(커밋 f7ac3b2)의 dynamo-kv-routing 폴더 매니페스트를 그대로 씁니다.
#   source ai/inference/cloud-gpu-serving/labs/dynamo/run.sh
#   step0_get; step1_cluster; step2_efs; step3_model; step4_monitoring; step5_dynamo; step6_graph
#   smoke; ab_test; tune <credit>; cleanup
# 비용: g6e.xlarge 2대 (1.861+0.145)×2 + EKS 0.10 = 약 $4.11/h (us-east-2) + EFS 약 16GB
# 이 스크립트는 AWS 계정 없이 검증할 수 없어 저장소에서 실행해 보지 못했습니다.
HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
source "$HERE/../aws-lab.sh"
export CLUSTER_NAME=${CLUSTER_NAME:-dynamo-kv-lab}
export DYNAMO_VERSION=1.4.0
LAB_DIR="$TUT_LABS/dynamo-kv-routing"

step0_get() {
  tut_get
  quota_check                                  # G and VT 8 이상
  echo "g6e.xlarge 판매 AZ: $(offered g6e.xlarge)"
}

step1_cluster() {
  (cd "$LAB_DIR" && eksctl create cluster -f manifests/eksctl-cluster.yaml &&
    kubectl apply -f manifests/auto-ebs-sc.yaml &&
    kubectl apply -f manifests/gpu-nodepool.yaml)
  kubectl get nodepool gpu-g6e-xl
  export ACCOUNT_ID=$(aws sts get-caller-identity --query Account --output text)
  lab_start dynamo 0.10
}

step2_efs() {
  # EFS CSI 드라이버 애드온(Pod Identity) → 파일 시스템 → AZ마다 마운트 타깃
  eksctl create podidentityassociation --cluster "$CLUSTER_NAME" --region "$AWS_REGION" \
    --namespace kube-system --service-account-name efs-csi-controller-sa \
    --role-name "${CLUSTER_NAME}-efs-csi" \
    --permission-policy-arns arn:aws:iam::aws:policy/service-role/AmazonEFSCSIDriverPolicy
  local ver
  ver=$(aws eks describe-addon-versions --region "$AWS_REGION" --addon-name aws-efs-csi-driver \
        --kubernetes-version 1.37 --query 'addons[0].addonVersions[0].addonVersion' --output text)
  aws eks create-addon --cluster-name "$CLUSTER_NAME" --region "$AWS_REGION" \
    --addon-name aws-efs-csi-driver --addon-version "$ver"
  aws eks wait addon-active --cluster-name "$CLUSTER_NAME" --region "$AWS_REGION" --addon-name aws-efs-csi-driver

  VPC_ID=$(aws eks describe-cluster --name "$CLUSTER_NAME" --region "$AWS_REGION" \
    --query cluster.resourcesVpcConfig.vpcId --output text)
  VPC_CIDR=$(aws ec2 describe-vpcs --vpc-ids "$VPC_ID" --region "$AWS_REGION" --query 'Vpcs[0].CidrBlock' --output text)
  EFS_SG=$(aws ec2 create-security-group --region "$AWS_REGION" --vpc-id "$VPC_ID" \
    --group-name "${CLUSTER_NAME}-efs" --description "NFS from VPC" --query GroupId --output text)
  aws ec2 authorize-security-group-ingress --region "$AWS_REGION" --group-id "$EFS_SG" \
    --protocol tcp --port 2049 --cidr "$VPC_CIDR" >/dev/null
  EFS_ID=$(aws efs create-file-system --region "$AWS_REGION" --encrypted \
    --performance-mode generalPurpose --throughput-mode elastic \
    --tags Key=Name,Value="${CLUSTER_NAME}-models" --query FileSystemId --output text)
  until [ "$(aws efs describe-file-systems --region "$AWS_REGION" --file-system-id "$EFS_ID" \
    --query 'FileSystems[0].LifeCycleState' --output text)" = available ]; do sleep 5; done
  kubectl get nodeclass default -o jsonpath='{range .status.subnets[*]}{.zone} {.id}{"\n"}{end}' | sort -u -k1,1 |
  while read -r az subnet; do
    aws efs create-mount-target --region "$AWS_REGION" --file-system-id "$EFS_ID" \
      --subnet-id "$subnet" --security-groups "$EFS_SG" --query MountTargetId --output text
  done
  until [ -z "$(aws efs describe-mount-targets --region "$AWS_REGION" --file-system-id "$EFS_ID" \
    --query "MountTargets[?LifeCycleState!='available'].MountTargetId" --output text)" ]; do sleep 10; done
  export VPC_ID EFS_SG EFS_ID
  echo "EFS_ID=$EFS_ID"
}

step3_model() {
  [ -n "$EFS_ID" ] || { echo "EFS_ID가 비어 있습니다 (step2_efs)"; return 1; }
  kubectl create namespace dynamo-system --dry-run=client -o yaml | kubectl apply -f -
  (cd "$LAB_DIR" &&
    sed -i.bak "s|REPLACE_WITH_EFS_ID|${EFS_ID}|" manifests/efs-model-storage.yaml &&
    kubectl apply -f manifests/efs-model-storage.yaml &&
    kubectl apply -f manifests/model-download-job.yaml)
  kubectl get pvc model-cache -n dynamo-system
  kubectl logs -n dynamo-system -f job/qwen3-8b-to-efs        # DOWNLOAD_COMPLETE 로 끝남 (5~10분)
}

step4_monitoring() {
  helm repo add prometheus-community https://prometheus-community.github.io/helm-charts >/dev/null
  helm repo add gpu-helm-charts https://nvidia.github.io/dcgm-exporter/helm-charts >/dev/null
  helm repo update >/dev/null
  (cd "$LAB_DIR" &&
    helm upgrade --install kube-prometheus-stack prometheus-community/kube-prometheus-stack \
      --version 92.17.1 --namespace monitoring --create-namespace \
      -f manifests/monitoring/kube-prometheus-stack-values.yaml &&
    helm upgrade --install dcgm-exporter gpu-helm-charts/dcgm-exporter \
      --version 4.8.4 --namespace monitoring -f manifests/monitoring/dcgm-exporter-values.yaml &&
    kubectl apply -f manifests/monitoring/kv-routing-dashboard.yaml)
}

step5_dynamo() {
  (cd "$LAB_DIR" &&
    helm fetch "https://helm.ngc.nvidia.com/nvidia/ai-dynamo/charts/dynamo-platform-${DYNAMO_VERSION}.tgz" &&
    helm install dynamo-platform "dynamo-platform-${DYNAMO_VERSION}.tgz" --namespace dynamo-system)
  kubectl get pods -n dynamo-system
}

step6_graph() {
  (cd "$LAB_DIR" &&
    kubectl create configmap dynamo-dlc-launcher -n dynamo-system --from-file=scripts/dlc-dynamo-entrypoint.sh &&
    kubectl apply -f manifests/qwen3-8b-kv-router.yaml)
  lab_start dynamo 4.11
  echo "관찰: kubectl get nodeclaims -w ; kubectl get pods -n dynamo-system -o wide -w"
}

smoke() {
  kubectl port-forward -n dynamo-system svc/qwen3-8b-kv-frontend 8000:8000 >/dev/null 2>&1 &
  kubectl port-forward -n dynamo-system svc/qwen3-8b-kv-frontendrr 8001:8000 >/dev/null 2>&1 &
  sleep 3
  curl --noproxy '*' -fsS localhost:8000/v1/models | jq .
  curl --noproxy '*' -fsS localhost:8000/v1/chat/completions -H 'Content-Type: application/json' -d '{
    "model": "Qwen/Qwen3-8B",
    "messages": [{"role": "user", "content": "In one sentence, what is KV-aware routing?"}],
    "max_tokens": 64, "chat_template_kwargs": {"enable_thinking": false}}' | jq -r '.choices[0].message.content'
  kubectl logs -n dynamo-system -l nvidia.com/dynamo-component=Frontend --tail=100 | grep -iE "kv|router|worker" | tail -10
}

_bench() {   # _bench <frontend service> <label> <seed> [추가 인자...]
  local svc=$1 label=$2 seed=$3; shift 3
  local wm
  wm=$(kubectl get pod -n dynamo-system -l nvidia.com/dynamo-component-type=worker \
       -o jsonpath='{range .items[*]}http://{.status.podIP}:9090,{end}')
  kubectl run "kv-bench-$seed" -n dynamo-system --rm -i --restart=Never \
    --image=public.ecr.aws/docker/library/python:3.12-slim -- \
    python3 - --url "http://$svc:8000" --label "$label" --seed "$seed" --worker-metrics "$wm" "$@" \
    < "$LAB_DIR/scripts/kv_routing_bench.py" | tee "$LAB_WS/out-$label-$seed.txt"
}

ab_test() {
  mkdir -p "$LAB_WS"
  local s=$((RANDOM + 1000))
  _bench qwen3-8b-kv-frontend kv-router "$s"
  _bench qwen3-8b-kv-frontendrr round-robin "$((s + 1))"
  lab_cost dynamo
}

tune() {   # tune 1.0  → overlap credit을 바꾸고 frontend만 재시작
  local credit=${1:-1.0}
  (cd "$LAB_DIR" &&
    sed -i.bak -E "s/(DYN_ROUTER_KV_OVERLAP_SCORE_CREDIT, value: \")[0-9.]+\"/\\1${credit}\"/" manifests/qwen3-8b-kv-router.yaml &&
    grep DYN_ROUTER_KV_OVERLAP_SCORE_CREDIT manifests/qwen3-8b-kv-router.yaml &&
    kubectl apply -f manifests/qwen3-8b-kv-router.yaml)
}

cleanup() {
  pkill -f "kubectl port-forward" || true
  (cd "$LAB_DIR" &&
    kubectl delete -f manifests/qwen3-8b-kv-router.yaml --ignore-not-found
    kubectl delete -f manifests/model-download-job.yaml --ignore-not-found
    kubectl delete configmap dynamo-dlc-launcher -n dynamo-system --ignore-not-found
    helm uninstall dynamo-platform -n dynamo-system
    kubectl delete pvc -n dynamo-system --all
    helm uninstall dcgm-exporter -n monitoring
    helm uninstall kube-prometheus-stack -n monitoring
    kubectl delete -f manifests/monitoring/kv-routing-dashboard.yaml --ignore-not-found
    kubectl delete -f manifests/efs-model-storage.yaml --ignore-not-found
    aws eks delete-addon --cluster-name "$CLUSTER_NAME" --region "$AWS_REGION" --addon-name aws-efs-csi-driver
    kubectl delete -f manifests/gpu-nodepool.yaml
    kubectl delete -f manifests/auto-ebs-sc.yaml)
  # EFS는 클러스터보다 먼저 지웁니다. 마운트 타깃 ENI가 VPC 삭제를 막기 때문입니다.
  VPC_ID=$(aws eks describe-cluster --name "$CLUSTER_NAME" --region "$AWS_REGION" --query cluster.resourcesVpcConfig.vpcId --output text)
  EFS_ID=$(aws efs describe-file-systems --region "$AWS_REGION" \
    --query "FileSystems[?Name=='${CLUSTER_NAME}-models'].FileSystemId" --output text)
  EFS_SG=$(aws ec2 describe-security-groups --region "$AWS_REGION" \
    --filters Name=vpc-id,Values="$VPC_ID" Name=group-name,Values="${CLUSTER_NAME}-efs" \
    --query 'SecurityGroups[0].GroupId' --output text)
  for mt in $(aws efs describe-mount-targets --region "$AWS_REGION" --file-system-id "$EFS_ID" \
      --query 'MountTargets[].MountTargetId' --output text); do
    aws efs delete-mount-target --region "$AWS_REGION" --mount-target-id "$mt"
  done
  until [ "$(aws efs describe-mount-targets --region "$AWS_REGION" --file-system-id "$EFS_ID" \
    --query 'length(MountTargets)' --output text)" = 0 ]; do sleep 10; done
  aws efs delete-file-system --region "$AWS_REGION" --file-system-id "$EFS_ID"
  sleep 60
  aws ec2 delete-security-group --region "$AWS_REGION" --group-id "$EFS_SG" || echo "ENI 분리 중. 1분 뒤 다시: aws ec2 delete-security-group --group-id $EFS_SG"
  eksctl delete cluster --name "$CLUSTER_NAME" --region "$AWS_REGION"
  aws iam list-attached-role-policies --role-name "${CLUSTER_NAME}-efs-csi" --query 'AttachedPolicies[].PolicyArn' --output text 2>/dev/null |
    tr '\t' '\n' | while read -r p; do [ -n "$p" ] && aws iam detach-role-policy --role-name "${CLUSTER_NAME}-efs-csi" --policy-arn "$p"; done
  aws iam delete-role --role-name "${CLUSTER_NAME}-efs-csi" 2>/dev/null || true
  lab_cost dynamo
  gpu_left
  cluster_left
}
