# Istio LAB 공용 함수. 사용(저장소 루트): source service-network/istio/labs/env.sh
#   lab_up     도구 설치(~/netlab) → kind 클러스터 istio-lab → Istio default profile (sidecar_up). 이미 있으면 건너뜀
#   lab_check  sidecar 주입 namespace에 helloworld·curl을 띄워 mesh 안 호출이 되는지 확인 후 삭제
#   lab_down   istio-lab·ambient-lab 클러스터 삭제
ISTIO_LAB_SRC="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
export ISTIO_VERSION=${ISTIO_VERSION:-${VERSION_ISTIO:-1.32.1}}
export K8S_VERSION=${K8S_VERSION:-v${VERSION_KUBERNETES:-1.35.0}}
export KIND_VERSION=${KIND_VERSION:-v${VERSION_KIND:-0.31.0}}
export GATEWAY_API_VERSION=${GATEWAY_API_VERSION:-v${VERSION_GATEWAY_API:-1.6.1}}
export PATH=$HOME/netlab/bin:$HOME/netlab/istio-$ISTIO_VERSION/bin:$PATH
export NO_PROXY=localhost,127.0.0.1 no_proxy=localhost,127.0.0.1

tools_install() {   # kubectl, kind, istioctl(+samples) 를 ~/netlab 아래에 설치 (버전 고정)
  local n=$HOME/netlab
  mkdir -p "$n/bin" || return 1
  [ -x "$n/bin/kubectl" ] || curl -sLo "$n/bin/kubectl" "https://dl.k8s.io/release/$K8S_VERSION/bin/linux/amd64/kubectl"
  [ -x "$n/bin/kind" ] || curl -sLo "$n/bin/kind" "https://kind.sigs.k8s.io/dl/$KIND_VERSION/kind-linux-amd64"
  chmod +x "$n/bin/kubectl" "$n/bin/kind"
  [ -d "$n/istio-$ISTIO_VERSION" ] || ( cd "$n" && curl -sL https://istio.io/downloadIstio | ISTIO_VERSION=$ISTIO_VERSION sh - >/dev/null )
  kubectl version --client | head -1; kind version; istioctl version --remote=false
}

gateway_api_crds() {
  kubectl get crd gateways.gateway.networking.k8s.io >/dev/null 2>&1 || \
    kubectl apply --server-side -f "https://github.com/kubernetes-sigs/gateway-api/releases/download/$GATEWAY_API_VERSION/standard-install.yaml"
}

sidecar_up() {      # I-01~I-03: 클러스터 + Istio default profile. 두 번 불러도 안전
  tools_install >/dev/null || return 1
  kind get clusters 2>/dev/null | grep -qx istio-lab || \
    kind create cluster --config "$ISTIO_LAB_SRC/kind-istio.yaml" --image "kindest/node:$K8S_VERSION" || return 1
  kubectl config use-context kind-istio-lab >/dev/null
  gateway_api_crds >/dev/null || return 1
  kubectl -n istio-system get deploy istiod >/dev/null 2>&1 || istioctl install --set profile=default -y || return 1
  kubectl -n istio-system rollout status deploy/istiod --timeout=300s >/dev/null || return 1
  kubectl -n istio-system get pods
}
lab_up() { sidecar_up; }

lab_check() {       # I-01 정상 경로: sidecar 주입 + mesh 안 호출. 통과 exit 0, 실패면 FAIL: 이유
  local ns=lab-check s=$HOME/netlab/istio-$ISTIO_VERSION/samples out c
  kubectl create ns "$ns" >/dev/null 2>&1
  kubectl label ns "$ns" istio-injection=enabled --overwrite >/dev/null
  kubectl -n "$ns" apply -f "$s/helloworld/helloworld.yaml" -l service=helloworld >/dev/null
  kubectl -n "$ns" apply -f "$s/helloworld/helloworld.yaml" -l version=v1 >/dev/null
  kubectl -n "$ns" apply -f "$s/curl/curl.yaml" >/dev/null || { echo "FAIL: 샘플 배포 실패"; return 1; }
  kubectl -n "$ns" wait --for=condition=Ready pod --all --timeout=300s >/dev/null || { echo "FAIL: Pod가 Ready가 아님"; return 1; }
  c=$(kubectl -n "$ns" get pod -l app=helloworld -o jsonpath='{.items[0].spec.containers[*].name} {.items[0].spec.initContainers[*].name}')
  case "$c" in *istio-proxy*) ;; *) echo "FAIL: sidecar(istio-proxy)가 주입되지 않음($c)"; return 1 ;; esac
  out=$(kubectl -n "$ns" exec deploy/curl -c curl -- curl -s -m 5 helloworld:5000/hello)
  kubectl delete ns "$ns" --wait=false >/dev/null
  case "$out" in "Hello version: v1"*) echo "OK: curl → istio-proxy → helloworld ($out)" ;;
    *) echo "FAIL: mesh 안 호출 응답이 다름($out)"; return 1 ;; esac
}

ambient_up() {      # I-04: 별도 클러스터 + ambient profile
  tools_install >/dev/null || return 1
  kind create cluster --config "$ISTIO_LAB_SRC/kind-ambient.yaml" --image "kindest/node:$K8S_VERSION"
  gateway_api_crds
  istioctl install --set profile=ambient --skip-confirmation
  kubectl -n istio-system get ds,deploy
}

lab_down() {
  kind delete cluster --name istio-lab >/dev/null 2>&1; kind delete cluster --name ambient-lab >/dev/null 2>&1
  echo "남은 kind 노드 컨테이너(istio-lab·ambient-lab): $(docker ps -aq --filter label=io.x-k8s.kind.cluster=istio-lab | wc -l)·$(docker ps -aq --filter label=io.x-k8s.kind.cluster=ambient-lab | wc -l)"
}
