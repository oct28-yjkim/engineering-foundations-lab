# Istio LAB 공용 함수. 사용: cd ~/netlab && source env.sh
# 리포 루트에서 먼저: mkdir -p ~/netlab && cp -r service-network/istio/labs/* ~/netlab/
export ISTIO_VERSION=${ISTIO_VERSION:-1.32.1}
export K8S_VERSION=${K8S_VERSION:-v1.35.0}
export KIND_VERSION=${KIND_VERSION:-v0.31.0}
export GATEWAY_API_VERSION=${GATEWAY_API_VERSION:-v1.6.1}
export PATH=$HOME/netlab/bin:$HOME/netlab/istio-$ISTIO_VERSION/bin:$PATH
export NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1

tools_install() {   # kubectl, kind, istioctl(+samples) 를 ~/netlab 아래에 설치
  mkdir -p ~/netlab/bin && cd ~/netlab || return
  [ -x bin/kubectl ] || curl -sLo bin/kubectl "https://dl.k8s.io/release/$K8S_VERSION/bin/linux/amd64/kubectl"
  [ -x bin/kind ] || curl -sLo bin/kind "https://kind.sigs.k8s.io/dl/$KIND_VERSION/kind-linux-amd64"
  chmod +x bin/kubectl bin/kind
  [ -d "istio-$ISTIO_VERSION" ] || curl -sL https://istio.io/downloadIstio | ISTIO_VERSION=$ISTIO_VERSION sh -
  kubectl version --client | head -1; kind version; istioctl version --remote=false
}

gateway_api_crds() {
  kubectl get crd gateways.gateway.networking.k8s.io >/dev/null 2>&1 || \
    kubectl apply --server-side -f "https://github.com/kubernetes-sigs/gateway-api/releases/download/$GATEWAY_API_VERSION/standard-install.yaml"
}

sidecar_up() {      # I-01~I-03: 클러스터 + Istio default profile
  kind create cluster --config ~/netlab/kind-istio.yaml --image "kindest/node:$K8S_VERSION"
  gateway_api_crds
  istioctl install --set profile=default -y
  kubectl -n istio-system get pods
}

ambient_up() {      # I-04: 별도 클러스터 + ambient profile
  kind create cluster --config ~/netlab/kind-ambient.yaml --image "kindest/node:$K8S_VERSION"
  gateway_api_crds
  istioctl install --set profile=ambient --skip-confirmation
  kubectl -n istio-system get ds,deploy
}

lab_down() { kind delete cluster --name istio-lab 2>/dev/null; kind delete cluster --name ambient-lab 2>/dev/null; true; }
