# Cilium Gateway API LAB 공용 함수. 사용: cd ~/netlab && source env.sh
# 리포 루트에서 먼저: mkdir -p ~/netlab && cp -r service-network/cilium-gateway/labs/* ~/netlab/
export CILIUM_VERSION=${CILIUM_VERSION:-1.20.5}
export K8S_VERSION=${K8S_VERSION:-v1.35.0}
export KIND_VERSION=${KIND_VERSION:-v0.31.0}
export GATEWAY_API_VERSION=${GATEWAY_API_VERSION:-v1.6.3}
export PATH=$HOME/netlab/bin:$PATH
export NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1

tools_install() {   # kubectl, kind, cilium CLI 를 ~/netlab/bin 에 설치
  mkdir -p ~/netlab/bin && cd ~/netlab || return
  [ -x bin/kubectl ] || curl -sLo bin/kubectl "https://dl.k8s.io/release/$K8S_VERSION/bin/linux/amd64/kubectl"
  [ -x bin/kind ] || curl -sLo bin/kind "https://kind.sigs.k8s.io/dl/$KIND_VERSION/kind-linux-amd64"
  if [ ! -x bin/cilium ]; then
    v=$(curl -s https://raw.githubusercontent.com/cilium/cilium-cli/main/stable.txt)
    curl -sL "https://github.com/cilium/cilium-cli/releases/download/$v/cilium-linux-amd64.tar.gz" | tar xz -C bin
  fi
  chmod +x bin/*
  kubectl version --client | head -1; kind version; cilium version --client | head -1
}

gateway_api_crds() {  # Cilium보다 먼저 설치해야 Gateway API 기능이 켜짐
  local base="https://raw.githubusercontent.com/kubernetes-sigs/gateway-api/$GATEWAY_API_VERSION/config/crd/standard"
  for r in gatewayclasses gateways httproutes referencegrants grpcroutes backendtlspolicies tlsroutes; do
    kubectl apply --server-side -f "$base/gateway.networking.k8s.io_${r}.yaml"
  done
}

lab_up() {          # 클러스터 → CRD → Cilium(Gateway API 켬) → 상태 확인
  kind create cluster --config ~/netlab/kind-cilium.yaml --image "kindest/node:$K8S_VERSION"
  gateway_api_crds
  cilium install --version "$CILIUM_VERSION" \
    --set kubeProxyReplacement=true \
    --set k8sServiceHost=cilium-lab-control-plane --set k8sServicePort=6443 \
    --set gatewayAPI.enabled=true --set gatewayAPI.hostNetwork.enabled=true
  cilium status --wait
  kubectl get gatewayclass
}

hubble_up() { cilium hubble enable && cilium status --wait; }
lab_down() { kind delete cluster --name cilium-lab; }
