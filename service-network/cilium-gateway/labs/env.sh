# Cilium Gateway API LAB 공용 함수. 사용(저장소 루트): source service-network/cilium-gateway/labs/env.sh
#   lab_up     도구 설치(~/netlab/bin) → kind 클러스터 → Gateway API CRD → Cilium. 이미 있으면 건너뜀
#   lab_check  echo 앱 + Gateway + HTTPRoute를 만들어 localhost:8080 요청이 echo-v1까지 가는지 확인 후 삭제
#   lab_down   kind 클러스터 삭제
CILIUM_LAB_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export CILIUM_VERSION=${CILIUM_VERSION:-${VERSION_CILIUM:-1.20.5}}
export CILIUM_CLI_VERSION=${CILIUM_CLI_VERSION:-v${VERSION_CILIUM_CLI:-0.20.3}}
export K8S_VERSION=${K8S_VERSION:-v${VERSION_KUBERNETES:-1.35.0}}
export KIND_VERSION=${KIND_VERSION:-v${VERSION_KIND:-0.31.0}}
export GATEWAY_API_VERSION=${GATEWAY_API_VERSION:-v${VERSION_GATEWAY_API:-1.6.3}}
export PATH=$HOME/netlab/bin:$PATH
export NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1

tools_install() {   # kubectl, kind, cilium CLI 를 ~/netlab/bin 에 설치 (버전 고정)
  local b=$HOME/netlab/bin
  mkdir -p "$b" || return 1
  [ -x "$b/kubectl" ] || curl -sLo "$b/kubectl" "https://dl.k8s.io/release/$K8S_VERSION/bin/linux/amd64/kubectl"
  [ -x "$b/kind" ] || curl -sLo "$b/kind" "https://kind.sigs.k8s.io/dl/$KIND_VERSION/kind-linux-amd64"
  [ -x "$b/cilium" ] || curl -sL "https://github.com/cilium/cilium-cli/releases/download/$CILIUM_CLI_VERSION/cilium-linux-amd64.tar.gz" | tar xz -C "$b"
  chmod +x "$b"/*
  kubectl version --client | head -1; kind version; cilium version --client | head -1
}

gateway_api_crds() {  # Cilium보다 먼저 설치해야 Gateway API 기능이 켜짐
  local base="https://raw.githubusercontent.com/kubernetes-sigs/gateway-api/$GATEWAY_API_VERSION/config/crd/standard"
  for r in gatewayclasses gateways httproutes referencegrants grpcroutes backendtlspolicies tlsroutes; do
    kubectl apply --server-side -f "$base/gateway.networking.k8s.io_${r}.yaml"
  done
}

lab_up() {          # 도구 → 클러스터 → CRD → Cilium(Gateway API 켬) → 상태 확인. 두 번 불러도 안전
  tools_install >/dev/null || return 1
  kind get clusters 2>/dev/null | grep -qx cilium-lab || \
    kind create cluster --config "$CILIUM_LAB_SRC/kind-cilium.yaml" --image "kindest/node:$K8S_VERSION" || return 1
  kubectl config use-context kind-cilium-lab >/dev/null
  if ! kubectl -n kube-system get ds cilium >/dev/null 2>&1; then
    gateway_api_crds >/dev/null || return 1
    cilium install --version "$CILIUM_VERSION" \
      --set kubeProxyReplacement=true \
      --set k8sServiceHost=cilium-lab-control-plane --set k8sServicePort=6443 \
      --set gatewayAPI.enabled=true --set gatewayAPI.hostNetwork.enabled=true || return 1
  fi
  cilium status --wait --wait-duration 10m >/dev/null || { cilium status; return 1; }
  kubectl wait --for=condition=Ready node --all --timeout=300s >/dev/null || return 1
  kubectl get gatewayclass
}

lab_check() {       # C-01 정상 경로: Gateway → HTTPRoute → echo-v1. 통과 exit 0, 실패면 FAIL: 이유
  local ns=lab-check out
  kubectl create ns "$ns" >/dev/null 2>&1
  kubectl -n "$ns" apply -f - >/dev/null <<'YAML' || { echo "FAIL: 리소스 생성 실패"; return 1; }
apiVersion: apps/v1
kind: Deployment
metadata: {name: echo-v1}
spec:
  replicas: 1
  selector: {matchLabels: {app: echo}}
  template:
    metadata: {labels: {app: echo}}
    spec:
      containers:
      - {name: echo, image: hashicorp/http-echo:1.0.0, args: ["-listen=:8080", "-text=echo-v1"], ports: [{containerPort: 8080}]}
---
apiVersion: v1
kind: Service
metadata: {name: echo-v1}
spec: {selector: {app: echo}, ports: [{name: http, port: 8080}]}
---
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata: {name: web-gw}
spec:
  gatewayClassName: cilium
  listeners: [{name: http, port: 8080, protocol: HTTP}]
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata: {name: web}
spec:
  parentRefs: [{name: web-gw}]
  rules: [{backendRefs: [{name: echo-v1, port: 8080}]}]
YAML
  kubectl -n "$ns" rollout status deploy/echo-v1 --timeout=180s >/dev/null || { echo "FAIL: echo-v1 배포가 준비되지 않음"; return 1; }
  kubectl -n "$ns" wait --for=condition=Programmed gateway/web-gw --timeout=180s >/dev/null || { echo "FAIL: Gateway Programmed 아님"; return 1; }
  for _ in $(seq 30); do out=$(curl -s --noproxy '*' -m 2 localhost:8080/); [ "$out" = echo-v1 ] && break; sleep 2; done
  kubectl delete ns "$ns" --wait=false >/dev/null
  [ "$out" = echo-v1 ] || { echo "FAIL: localhost:8080 응답이 echo-v1이 아님($out)"; return 1; }
  echo "OK: localhost:8080 → cilium-envoy → echo-v1"
}

hubble_up() { cilium hubble enable && cilium status --wait; }
lab_down() {
  kind delete cluster --name cilium-lab >/dev/null 2>&1
  echo "남은 cilium-lab 노드 컨테이너: $(docker ps -aq --filter label=io.x-k8s.kind.cluster=cilium-lab | wc -l)"
}
