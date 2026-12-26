# C-01. Cilium Gateway API 딥다이브 — 첫 Gateway와 HTTPRoute

[← Envoy E-05 TLS·xDS](../../envoy/lessons/05-tls-xds.md) · [Cilium 시작](../README.md) · [다음: C-02 라우팅·TLS →](02-routing-tls.md)

Kubernetes에 띄운 앱을 안에서 직접 부르면 `echo-v1`이라는 답이 옵니다. 그런데 밖에서 같은 앱을 부르니 `404`가 돌아옵니다. 앱이 멀쩡한데도 요청이 어디선가 길을 잃은 겁니다.

클러스터 바깥에서 들어오는 요청을 받는 곳을 **Gateway**, 그 요청을 어느 서비스로 보낼지 정한 규칙을 **HTTPRoute**라고 합니다. Cilium은 이 두 설정을 읽고 실제로 요청이 흘러갈 수 있게 연결합니다.

실습에서는 정상 응답을 먼저 확인한 뒤 규칙에 적힌 입구 이름을 `http`에서 `https`로 바꿉니다. 그런 이름의 입구를 만든 적이 없으니 규칙을 연결할 곳도 없습니다. 이때 `NoMatchingParent`가 어디에 표시되는지 찾아보면, 다음에 같은 증상을 만났을 때 앱 로그보다 먼저 열어 볼 곳이 생깁니다.

[공식 문서: Cilium Gateway API](https://docs.cilium.io/en/stable/network/servicemesh/gateway-api/gateway-api/) · [kind 설치](https://docs.cilium.io/en/stable/installation/kind/) · [Gateway API 개념](https://gateway-api.sigs.k8s.io/concepts/api-overview/)

이 강의를 마치면:

- GatewayClass → Gateway → HTTPRoute → Service → 파드 연결을 그리고 각 리소스의 담당자를 말합니다.
- kind에 Cilium(kube-proxy 대체 + Gateway API)을 설치하고 `cilium status`로 확인합니다.
- 첫 HTTPRoute를 만들고 status condition(Accepted, ResolvedRefs, Programmed)을 읽습니다.
- "API는 성공인데 요청은 실패"하는 사건을 route 연결·backend 쪽으로 나눠 찾습니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Gateway API | 건물 출입 관리 규정 | 클러스터 밖에서 들어온 요청을 어떤 서비스로 보낼지 여러 담당자가 역할에 맞게 나눠 설정하는 Kubernetes 표준 |
| GatewayClass | 경비 회사 선택 | 어떤 구현체가 Gateway를 처리할지. Cilium은 이름 `cilium`, controller `io.cilium/gateway-controller` |
| Gateway | 정문 하나 | 포트·프로토콜·호스트 이름·TLS를 가진 listener 목록. 보통 인프라 담당자가 관리 |
| HTTPRoute | 정문 안내 규칙 | 경로·header 조건과 backend Service. 보통 앱 담당자가 관리 |
| parentRefs | 이 규칙을 붙일 정문 | HTTPRoute가 연결될 Gateway(와 listener 이름) |
| backendRefs | 보낼 곳 | Service 이름·포트·가중치 |
| kube-proxy replacement | 교통 신호를 eBPF로 직접 | Service 로드밸런싱을 iptables 대신 Cilium eBPF로 처리. Gateway API 기능의 전제 |
| cilium-envoy | Cilium 안의 L7 처리 담당 | 노드마다 뜨는 Envoy DaemonSet. Gateway의 HTTP 라우팅을 실제로 수행 |

## 2. 구조

**그림 1-1. 물리 구조: kind 노드의 데이터 경로와 선언 객체**

```mermaid
flowchart LR
    U["curl<br/>localhost:8080"] --> N["kind 노드 :8080"]
    subgraph K8S["Kubernetes 선언"]
        GC["GatewayClass cilium"] --> GW["Gateway web-gw<br/>listener http :8080"]
        HR["HTTPRoute web"] -->|parentRefs| GW
        HR -->|backendRefs| SVC["Service echo-v1"]
    end
    subgraph NODE["노드 데이터 경로"]
        N --> BPF["Cilium eBPF<br/>TPROXY로 Envoy에 넘김"]
        BPF --> E["cilium-envoy<br/>L7 route"]
        E --> P["echo-v1 파드"]
    end
    OP["cilium-operator"] -. Gateway/HTTPRoute 읽기 .-> K8S
    OP -. CiliumEnvoyConfig 생성 .-> AG["cilium-agent"]
    AG -. 설정 전달 .-> E
```

**그림 1-2. 논리 구조: Gateway API 객체와 상태**

```mermaid
flowchart LR
    GC["GatewayClass cilium<br/>controllerName"] -->|"구현 지정"| GW["Gateway web-gw<br/>listener http :8080"]
    HR["HTTPRoute web"] -->|"parentRefs"| GW
    HR -->|"backendRefs"| SVC["Service echo-v1"]
    SVC -->|"selector"| POD["echo-v1 파드"]
    GW -.->|"status: Accepted · Programmed"| ST1["Gateway 상태"]
    HR -.->|"status: Accepted · ResolvedRefs"| ST2["HTTPRoute 상태"]
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class ST1,ST2 ctrl
```

| 구성 | 하는 일 | 확인 명령 |
| --- | --- | --- |
| cilium-operator | Gateway·HTTPRoute를 읽어 status를 쓰고 CiliumEnvoyConfig·Service를 생성 | `kubectl -n kube-system logs deploy/cilium-operator` |
| cilium-agent (DaemonSet) | 노드의 eBPF 프로그램, Service LB, 정책, Envoy에 설정 전달 | `kubectl -n kube-system exec ds/cilium -- cilium-dbg status` |
| cilium-envoy (DaemonSet) | L7 HTTP 처리(route 매칭, header 조작, TLS 종료) | `kubectl -n kube-system get ds cilium-envoy` |
| CiliumEnvoyConfig | Gateway를 Envoy listener/route/cluster로 번역한 결과 | `kubectl -n netlab get ciliumenvoyconfig` |
| Gateway Service | Gateway마다 생성(LoadBalancer 또는 host network 모드면 NodePort) | `kubectl -n netlab get svc cilium-gateway-web-gw` |

역할 분리:

| 리소스 | 주로 누가 | 바꾸면 영향 |
| --- | --- | --- |
| GatewayClass | 클러스터 운영자 | 클러스터 전체 |
| Gateway | 플랫폼·인프라 팀 | 그 정문의 모든 route |
| HTTPRoute | 앱 팀 | 자기 경로만 |

## 3. 동작 흐름: 선언부터 첫 요청까지

**그림 1-3a. 동작 흐름: Gateway 설정을 프록시에 반영**

```mermaid
sequenceDiagram
    autonumber
    participant D as 사용자 (kubectl)
    participant A as API 서버
    participant O as cilium-operator
    participant G as cilium-agent
    participant E as cilium-envoy
    D->>A: Gateway, HTTPRoute 생성
    O->>A: watch로 감지
    O->>A: Gateway status Accepted/Programmed, Route status Accepted/ResolvedRefs
    O->>A: CiliumEnvoyConfig + Gateway Service 생성
    G->>E: listener :8080, route "/", cluster netlab/echo-v1 전달
```

프록시에 수신 포트와 경로가 반영됐습니다. 이제 첫 요청을 보냅니다.

**그림 1-3b. 동작 흐름: 첫 HTTP 요청을 서비스에 전달**

```mermaid
sequenceDiagram
    autonumber
    participant D as 사용자 (kubectl)
    participant E as cilium-envoy
    participant P as echo-v1 Pod
    Note over D,P: 이제 요청
    D->>E: GET http://localhost:8080/ (eBPF가 Envoy로 넘김)
    E->>E: Host·경로로 route 매칭
    E->>P: Service endpoint 중 하나로 전달
    P-->>D: echo-v1
```

- 3번(status)이 True여도 5번(Envoy 설정)이나 요청 경로(노드 포트, 방화벽)가 실패할 수 있습니다. **status 확인과 실제 요청은 따로 합니다.**

## 4. 기능 한눈에

| 기능 | 명령·설정 |
| --- | --- |
| 설치 | `cilium install --version 1.20.5 --set kubeProxyReplacement=true --set gatewayAPI.enabled=true` |
| 상태 | `cilium status --wait` |
| GatewayClass 확인 | `kubectl get gatewayclass` |
| Gateway 노출 방식 | 기본 LoadBalancer / `gatewayAPI.hostNetwork.enabled=true`면 노드 포트에 직접 |
| route 상태 | `kubectl get httproute web -o jsonpath='{.status.parents[*].conditions}'` |
| 번역 결과 | `kubectl get ciliumenvoyconfig -o yaml` |
| 연결성 자체 점검 | `cilium connectivity test` (시간이 오래 걸림, 선택) |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　서비스 안팎에서 보낸 요청 → 게이트웨이와 라우트의 수락 상태

1. **Skydive에 요청** “이 실습에서 ‘서비스 안팎에서 보낸 요청’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 클러스터의 현재 컨텍스트를 확인하세요. 변경 전 상태를 기록하고 아래 절차를 한 묶음씩 진행하세요. 첫 실습은 ‘LAB 1-1. 도구와 클러스터’입니다.
3. **결과 확인** **게이트웨이와 라우트의 수락 상태**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** HTTPRoute의 Accepted와 ResolvedRefs가 둘 다 True인데 503이 납니다. 무엇을 확인하나요?

실행기 계획 · 실행 후 직접 확인 9 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비물: Docker, 4 CPU·8GiB, `curl`, `jq`. Windows는 WSL2 Ubuntu에서 실행합니다.

### LAB 1-1. 도구와 클러스터

```bash
mkdir -p ~/netlab/bin && cd ~/netlab
export PATH=$HOME/netlab/bin:$PATH
curl -sLo bin/kubectl https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl
curl -sLo bin/kind https://kind.sigs.k8s.io/dl/v0.31.0/kind-linux-amd64
curl -sL https://github.com/cilium/cilium-cli/releases/download/v0.20.3/cilium-linux-amd64.tar.gz | tar xz -C bin
chmod +x bin/*

cat > kind-cilium.yaml <<'EOF'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
name: cilium-lab
networking:
  disableDefaultCNI: true
  kubeProxyMode: none
nodes:
- role: control-plane
  extraPortMappings:
  - containerPort: 8080
    hostPort: 8080
  - containerPort: 8443
    hostPort: 8443
- role: worker
EOF
kind create cluster --config kind-cilium.yaml --image kindest/node:v1.35.0
kubectl get nodes
```

출력 예시 (CNI가 없어서 아직 NotReady):
```text
NAME                       STATUS     ROLES           AGE   VERSION
cilium-lab-control-plane   NotReady   control-plane   40s   v1.35.0
cilium-lab-worker          NotReady   <none>          20s   v1.35.0
```

### LAB 1-2. Gateway API CRD → Cilium 설치

CRD를 **Cilium보다 먼저** 넣습니다. operator가 시작할 때 CRD가 없으면 Gateway API 기능을 끕니다.

```bash
BASE=https://raw.githubusercontent.com/kubernetes-sigs/gateway-api/v1.6.3/config/crd/standard
for r in gatewayclasses gateways httproutes referencegrants grpcroutes backendtlspolicies tlsroutes; do
  kubectl apply --server-side -f $BASE/gateway.networking.k8s.io_${r}.yaml
done

cilium install --version 1.20.5 \
  --set kubeProxyReplacement=true \
  --set k8sServiceHost=cilium-lab-control-plane \
  --set k8sServicePort=6443 \
  --set gatewayAPI.enabled=true \
  --set gatewayAPI.hostNetwork.enabled=true
cilium status --wait
kubectl get nodes
kubectl get gatewayclass
```

출력 예시:
```text
    /¯¯\
 /¯¯\__/¯¯\    Cilium:             OK
 \__/¯¯\__/    Operator:           OK
 /¯¯\__/¯¯\    Envoy DaemonSet:    OK
 \__/¯¯\__/    Hubble Relay:       disabled
    \__/       ClusterMesh:        disabled

DaemonSet              cilium                   Desired: 2, Ready: 2/2, Available: 2/2
DaemonSet              cilium-envoy             Desired: 2, Ready: 2/2, Available: 2/2
Deployment             cilium-operator          Desired: 1, Ready: 1/1, Available: 1/1
...
NAME                       STATUS   ROLES           AGE   VERSION
cilium-lab-control-plane   Ready    control-plane   3m    v1.35.0
cilium-lab-worker          Ready    <none>          3m    v1.35.0
NAME     CONTROLLER                     ACCEPTED   AGE
cilium   io.cilium/gateway-controller   True       1m
```

`kubeProxyMode: none`으로 kube-proxy 없이 만들었으므로 `k8sServiceHost/Port`로 API 서버 주소를 직접 알려 줘야 합니다. `gatewayAPI.hostNetwork.enabled=true`는 kind처럼 LoadBalancer가 없는 환경에서 **Gateway listener를 노드 포트에 직접 여는** 설정입니다.

### LAB 1-3. backend 준비와 직접 요청

```bash
kubectl create ns netlab
cat <<'EOF' | kubectl apply -f -
apiVersion: apps/v1
kind: Deployment
metadata: {name: echo-v1, namespace: netlab}
spec:
  replicas: 2
  selector: {matchLabels: {app: echo, version: v1}}
  template:
    metadata: {labels: {app: echo, version: v1}}
    spec:
      containers:
      - name: echo
        image: hashicorp/http-echo:1.0.0
        args: ["-listen=:8080", "-text=echo-v1"]
        ports: [{containerPort: 8080}]
---
apiVersion: v1
kind: Service
metadata: {name: echo-v1, namespace: netlab}
spec:
  selector: {app: echo, version: v1}
  ports: [{name: http, port: 8080}]
EOF
kubectl -n netlab rollout status deploy/echo-v1
kubectl -n netlab run tmp --rm -i --image=curlimages/curl:8.23.0 --restart=Never -- \
  curl -s echo-v1:8080/
```

출력 예시:
```text
deployment "echo-v1" successfully rolled out
echo-v1
pod "tmp" deleted
```

프록시를 넣기 전 **backend 직접 요청의 정답**(`echo-v1`)을 먼저 확보했습니다.

### LAB 1-4. 첫 Gateway와 HTTPRoute

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: web-gw
  namespace: netlab
spec:
  gatewayClassName: cilium
  listeners:
  - name: http
    port: 8080
    protocol: HTTP
    allowedRoutes:
      namespaces:
        from: Same
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: web
  namespace: netlab
spec:
  parentRefs:
  - name: web-gw
    sectionName: http
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /
    backendRefs:
    - name: echo-v1
      port: 8080
EOF
kubectl -n netlab wait --for=condition=Programmed gateway/web-gw --timeout=120s
kubectl -n netlab get gateway web-gw
kubectl -n netlab get httproute web -o json | jq -c '.status.parents[0].conditions[] | {type,status,reason}'
kubectl -n netlab get ciliumenvoyconfig,svc
```

출력 예시:
```text
gateway.gateway.networking.k8s.io/web-gw condition met
NAME     CLASS    ADDRESS      PROGRAMMED   AGE
web-gw   cilium   172.18.0.3   True         15s
{"type":"Accepted","status":"True","reason":"Accepted"}
{"type":"ResolvedRefs","status":"True","reason":"ResolvedRefs"}
NAME                                                    AGE
ciliumenvoyconfig.cilium.io/cilium-gateway-web-gw       15s
NAME                            TYPE        CLUSTER-IP     PORT(S)          AGE
service/cilium-gateway-web-gw   NodePort    10.96.44.120   8080:31234/TCP   15s
service/echo-v1                 ClusterIP   10.96.10.15    8080/TCP         2m
```

| status | 뜻 | False이면 |
| --- | --- | --- |
| Gateway `Accepted` | GatewayClass가 이 Gateway를 맡음 | 클래스 이름 오타, Cilium Gateway 기능 꺼짐 |
| Gateway `Programmed` | 데이터 경로(Envoy·Service) 구성 완료 | 포트 충돌, 주소 할당 실패 |
| Route `Accepted` | 부모 Gateway가 이 route를 받아 줌 | parentRefs·sectionName 오타, allowedRoutes 제한 |
| Route `ResolvedRefs` | backend 참조가 모두 해석됨 | Service 없음, 포트 틀림, 다른 namespace인데 ReferenceGrant 없음 |

### LAB 1-5. 밖에서 요청 20건

```bash
for i in $(seq 1 20); do curl -s localhost:8080/; done | sort | uniq -c
curl -sI localhost:8080/ | grep -iE '^HTTP|server|x-envoy'
```

출력 예시:
```text
     20 echo-v1
HTTP/1.1 200 OK
server: envoy
x-envoy-upstream-service-time: 1
```

`server: envoy`는 http-echo가 아니라 **cilium-envoy가 응답을 중계했다**는 표시입니다.

### LAB 1-6. 사건 A: route가 붙지 않음

```bash
kubectl -n netlab patch httproute web --type=json \
  -p='[{"op":"replace","path":"/spec/parentRefs/0/sectionName","value":"https"}]'
sleep 3
kubectl -n netlab get httproute web -o json | jq -c '.status.parents[0].conditions[] | {type,status,reason}'
curl -s -o /dev/null -w '%{http_code}\n' localhost:8080/
```

출력 예시:
```text
{"type":"Accepted","status":"False","reason":"NoMatchingParent"}
{"type":"ResolvedRefs","status":"True","reason":"ResolvedRefs"}
404
```

`https`라는 listener가 없어 route가 정문에 붙지 않았습니다. Gateway는 살아 있으니 **route가 없다는 뜻의 404**를 Envoy가 냅니다. backend 로그에는 아무것도 없습니다. 원복:

```bash
kubectl -n netlab patch httproute web --type=json \
  -p='[{"op":"replace","path":"/spec/parentRefs/0/sectionName","value":"http"}]'
```

### LAB 1-7. 사건 B: route는 정상, backend가 없음

```bash
kubectl -n netlab scale deploy/echo-v1 --replicas=0
sleep 5
kubectl -n netlab get httproute web -o json | jq -c '.status.parents[0].conditions[] | {type,status}'
kubectl -n netlab get endpointslices -l kubernetes.io/service-name=echo-v1 -o json | jq '[.items[].endpoints // [] | length] | add'
curl -s -w '\n%{http_code}\n' localhost:8080/
kubectl -n netlab scale deploy/echo-v1 --replicas=2
```

출력 예시:
```text
{"type":"Accepted","status":"True"}
{"type":"ResolvedRefs","status":"True"}
0
no healthy upstream
503
```

route status는 모두 True입니다(Service는 존재하므로). 실제로는 endpoint가 0개라 Envoy가 `503 no healthy upstream`을 냅니다. **사건 A(404, Accepted False)와 사건 B(503, status 정상, endpoint 0)는 증거가 다릅니다.**

### 정리 (다음 강의로 이어서 할 경우 건너뜀)

```bash
kind delete cluster --name cilium-lab
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| kube-proxy replacement 필수 | 꺼져 있으면 Gateway API 기능이 동작하지 않음 | 설치 때 `kubeProxyReplacement=true` |
| CRD 먼저 | Cilium 뒤에 CRD를 넣으면 기능이 꺼진 채 시작 | CRD 설치 후 `kubectl -n kube-system rollout restart deploy/cilium-operator ds/cilium` |
| Gateway API 버전 맞춤 | 지원 버전보다 새 CRD의 필드는 무시되거나 오류 | Cilium 1.20 문서 기준 v1.6.3 standard |
| 기본 Service는 LoadBalancer | kind·온프렘은 주소가 안 생김(PROGRAMMED False 또는 주소 없음) | host network 모드, 또는 LB-IPAM + L2 announcement |
| host network 모드 | LoadBalancer 모드 꺼짐, 모든 인터페이스에 바인딩, TCPRoute·UDPRoute 불가 | 1024 이상 포트, 노드 선택자로 범위 제한 |
| Gateway 주소 | IPAddress 타입만, 최대 16개 | `spec.addresses`로 지정 |
| TLS passthrough | backend가 보는 출발지 IP가 Envoy IP | 원래 IP가 필요하면 TLS 종료 + X-Forwarded-For |
| cgroup | Socket LB 등 일부 기능은 cgroup v2 필요 | 최신 Ubuntu·WSL2 사용 |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| `kubectl get gatewayclass`가 비어 있음 | CRD를 Cilium 뒤에 설치했는지, `cilium config view | grep gateway`, operator 로그 |
| Gateway PROGRAMMED False | `kubectl describe gateway`의 reason, LB 주소 할당, 포트 충돌 |
| Route Accepted False `NoMatchingParent` | parentRefs 이름·sectionName·포트 |
| Route Accepted False `NotAllowedByListeners` | Gateway `allowedRoutes.namespaces` |
| Route ResolvedRefs False `BackendNotFound` | Service 이름·포트 |
| Route ResolvedRefs False `RefNotPermitted` | 다른 namespace backend인데 ReferenceGrant 없음 (C-02) |
| 404 + `server: envoy` | route 매칭 실패(경로·hostname) |
| 503 `no healthy upstream` | EndpointSlice가 비었는지, 파드 Ready |
| curl이 연결 자체 실패 | kind extraPortMappings, host network 모드, 노드에서 `ss -ltnp | grep 8080` |
| kind에서 kubelet unhealthy, `cgroup v1 ... unsupported` | kind 설정에 `kubeadmConfigPatches`로 `KubeletConfiguration` `failCgroupV1: false` (Istio I-01 7절) |

## 확인 문제

1. HTTPRoute의 Accepted와 ResolvedRefs가 둘 다 True인데 503이 납니다. 무엇을 확인하나요?
2. 404와 503 중 어느 것이 "route가 붙지 않음"에 가까운 증상인가요?
3. Gateway API CRD를 Cilium 설치 뒤에 넣었더니 GatewayClass가 생기지 않았습니다. 해결법은?
4. Gateway와 HTTPRoute를 왜 다른 리소스로 나눴을까요?

<details><summary>답 보기</summary>

1. backend Service의 EndpointSlice(Ready endpoint 수)와 파드 상태를 확인합니다. status는 참조만 검사하고 파드가 살아 있는지는 보지 않습니다.
2. 404입니다. Gateway는 요청을 받았지만 맞는 route가 없습니다. 503은 route는 찾았는데 보낼 endpoint가 없거나 연결에 실패한 경우입니다.
3. `kubectl -n kube-system rollout restart deploy/cilium-operator`와 `ds/cilium`으로 다시 시작해 CRD를 인식하게 합니다.
4. 정문(포트·TLS·주소)은 인프라 팀이, 경로 규칙은 앱 팀이 따로 관리하도록 권한과 책임을 나누기 위해서입니다.

</details>

---

[← Envoy E-05 TLS·xDS](../../envoy/lessons/05-tls-xds.md) · [Cilium 시작](../README.md) · [다음: C-02 라우팅·TLS →](02-routing-tls.md)
