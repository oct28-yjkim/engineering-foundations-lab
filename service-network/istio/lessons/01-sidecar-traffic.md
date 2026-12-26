# I-01. Istio Sidecar 딥다이브 — 내 파드 옆에 Envoy가 붙는 순간

[← Cilium C-03 정책·Hubble](../../cilium-gateway/lessons/03-policy-hubble-troubleshooting.md) · [Istio 시작](../README.md) · [다음: I-02 트래픽 정책 →](02-traffic-policy.md)

설정은 바꿨는데 실행 중인 앱에는 변화가 없습니다. Istio가 앱 곁에 요청을 대신 주고받는 프로그램을 붙여 준다길래 자동 주입을 켰지만, `kubectl get pods`를 실행해 보면 준비된 컨테이너 수는 여전히 `1/1`입니다.

이 설정이 적용되는 시점은 Kubernetes가 앱의 실행 단위인 파드를 **새로 만들 때**입니다. 그래서 실습에서는 기존 파드를 그대로 둔 상태와 새로 만든 뒤의 상태를 비교합니다. `2/2`로 바뀌었다면 앱 옆에서 함께 실행되는 `istio-proxy`를 찾아보세요. 이 컨테이너가 바로 사이드카입니다.

이제 앱 코드를 건드리지 않고도 서비스 사이의 통신에 관여할 자리가 생겼습니다. 두 버전의 앱에 요청을 보내면서 사이드카 안의 Envoy가 어떤 설정을 받아 쓰는지 확인해 보겠습니다.

[공식 문서: Sidecar 설치](https://istio.io/latest/docs/setup/install/istioctl/) · [Gateway API로 진입](https://istio.io/latest/docs/tasks/traffic-management/ingress/gateway-api/) · [istioctl proxy-config](https://istio.io/latest/docs/reference/commands/istioctl/#istioctl-proxy-config)

이 강의를 마치면:

- istiod, sidecar(istio-proxy), istio-init, Gateway가 각각 무엇을 하는지 설명합니다.
- namespace label 하나로 sidecar가 자동 주입되는 과정을 파드의 컨테이너 수(1/1 → 2/2)로 확인합니다.
- `istioctl proxy-status`, `proxy-config`로 istiod가 내려준 실제 Envoy 설정(listener·route·cluster·endpoint)을 읽습니다.
- Gateway API(Gateway + HTTPRoute)로 클러스터 밖 요청을 mesh 안 서비스에 연결합니다.

## 1. 쉬운 말로 먼저

| 용어 | 비유 | 실제 뜻 |
| --- | --- | --- |
| Service mesh | 모든 서비스 사이에 깔린 전용 우편망 | 서비스 간 요청을 프록시가 대신 주고받으며 보안·라우팅·관측을 붙이는 구조 |
| istiod | 우편망 본부 | Kubernetes의 Service·파드·정책을 읽어 각 Envoy에 xDS로 설정을 보내고, 인증서(신원)도 발급 |
| Sidecar (istio-proxy) | 집집마다 붙은 개인 비서 | 앱과 같은 파드에서 실행되며 앱으로 들어오거나 나가는 요청을 대신 처리하는 Envoy 컨테이너 |
| istio-init / istio-cni | 비서에게 우편물이 가도록 배선 공사 | 파드의 iptables 규칙을 바꿔 앱 트래픽을 15001(나가는)·15006(들어오는) 포트로 돌림 |
| Injection | 비서 자동 배치 | namespace에 `istio-injection=enabled`가 있으면 새 파드에 sidecar를 자동 추가 |
| Gateway (Gateway API) | 건물 정문 | 클러스터 밖 요청을 받는 Envoy. `gatewayClassName: istio`면 Istio가 Deployment·Service를 자동 생성 |
| HTTPRoute | 정문 안내 데스크 규칙 | "`/hello`로 오면 helloworld Service로" 같은 연결 규칙 |
| xDS | 본부가 보내는 업무 지시서 | LDS(listener)·RDS(route)·CDS(cluster)·EDS(endpoint) 설정을 gRPC 스트림으로 전달 |

## 2. 구조

**그림 1-1. 물리 구조: 파드마다 붙은 istio-proxy와 istiod**

```mermaid
flowchart LR
    U["클러스터 밖 curl"] --> GW["Gateway 파드<br/>Envoy"]
    subgraph CP["control plane: istio-system"]
        ISTIOD["istiod<br/>xDS + CA"]
    end
    subgraph NS["namespace netlab · istio-injection=enabled"]
        subgraph P1["curl 파드"]
            C["curl 컨테이너"] --> S1["istio-proxy"]
        end
        subgraph P2["helloworld-v1 파드"]
            S2["istio-proxy"] --> A2["앱 :5000"]
        end
        subgraph P3["helloworld-v2 파드"]
            S3["istio-proxy"] --> A3["앱 :5000"]
        end
    end
    GW -->|mTLS| S2
    GW -->|mTLS| S3
    S1 -->|mTLS| S2
    S1 -->|mTLS| S3
    ISTIOD -. xDS 설정·인증서 .-> GW
    ISTIOD -. xDS .-> S1
    ISTIOD -. xDS .-> S2
    ISTIOD -. xDS .-> S3
```

**그림 1-2. 논리 구조: Service가 Envoy 설정이 되는 방식**

```mermaid
flowchart LR
    SVC["Service helloworld :5000"] -->|"selector"| EPS["EndpointSlice<br/>v1 · v2 파드 IP"]
    SVC -->|"istiod가 번역"| CL["Envoy cluster<br/>outbound|5000||helloworld"]
    EPS -->|"EDS"| CL
    OUT["outbound listener :15001<br/>iptables로 가로챔"] -->|"route"| CL
    IN["inbound listener :15006"] -->|"로컬 앱"| APP["앱 :5000"]
    INJ["istio-injection=enabled"] -.->|"파드 생성 시 sidecar 추가"| OUT
    classDef ctrl fill:#f3e5f5,stroke:#6a1b9a,color:#4a148c
    class INJ ctrl
```

| 구성 | 하는 일 | 어디서 확인 |
| --- | --- | --- |
| istiod | Service·Endpoint·VirtualService·정책을 Envoy 설정으로 번역, 워크로드 인증서 발급 | `kubectl -n istio-system get deploy istiod` |
| istio-proxy | 파드 안 Envoy. 15001 outbound, 15006 inbound, 15000 admin, 15021 health | `kubectl get pod <pod> -o jsonpath='{.spec.containers[*].name}'` |
| istio-init | 파드 시작 시 iptables로 트래픽을 sidecar에 돌리는 init 컨테이너 | `kubectl get pod <pod> -o jsonpath='{.spec.initContainers[*].name}'` |
| 주입 webhook | 파드 생성 요청을 가로채 sidecar를 추가 | `kubectl get mutatingwebhookconfiguration` |
| Gateway Deployment | Gateway 리소스마다 Istio가 만든 Envoy 파드와 Service | `kubectl -n netlab get deploy,svc -l gateway.networking.k8s.io/gateway-name=hello-gw` |

포트 번호는 고정입니다. 장애 때 "어느 포트에서 끊겼나"를 바로 읽을 수 있도록 외워 둡니다.

| 포트 | 용도 |
| --- | --- |
| 15001 | 앱이 밖으로 보내는 요청을 받는 outbound listener |
| 15006 | 밖에서 앱으로 오는 요청을 받는 inbound listener |
| 15000 | Envoy admin (파드 안 localhost) |
| 15020 / 15021 | 병합 metrics / health(readiness) |
| 15012 | istiod xDS(mTLS) |

## 3. 동작 흐름: curl 파드가 helloworld를 부를 때

**그림 1-3a. 동작 흐름: 파드 생성과 프록시 설정**

```mermaid
sequenceDiagram
    autonumber
    participant K as kubectl
    participant W as 주입 webhook(istiod)
    participant O as curl Pod의 istio-proxy
    participant I as istiod
    K->>W: Pod 생성 요청
    W-->>K: istio-init + istio-proxy 컨테이너를 추가한 Pod
    O->>I: xDS 연결 (내 신원 증명, 인증서 요청)
    I-->>O: listener/route/cluster/endpoint + SPIFFE 인증서
```

프록시가 경로와 인증서를 받은 뒤 앱이 보낸 요청을 따라가 봅니다.

**그림 1-3b. 동작 흐름: curl에서 helloworld까지 왕복**

```mermaid
sequenceDiagram
    autonumber
    participant C as curl 컨테이너
    participant O as curl Pod의 istio-proxy
    participant H as helloworld Pod의 istio-proxy
    participant A as helloworld 앱
    C->>O: GET http://helloworld:5000/hello (iptables가 15001로 돌림)
    O->>O: Host로 route 찾기 → cluster outbound|5000||helloworld → endpoint 선택
    O->>H: mTLS로 요청 (서로 인증서 확인)
    H->>A: 15006에서 받아 localhost:5000으로 전달
    A-->>H: Hello version: v1
    H-->>O: 응답
    O-->>C: 200 + 응답 본문
```

- 앱은 **평문 HTTP로 `helloworld:5000`만 부릅니다.** 암호화·endpoint 선택·재시도는 양쪽 sidecar가 처리합니다.
- 5~6단계가 끝나야 파드가 Ready가 됩니다. istiod가 죽어도 **이미 받은 설정으로는 계속 동작**하지만, 새 파드·새 정책은 반영되지 않습니다.

## 4. 기능 한눈에

| 기능 | 명령 예 |
| --- | --- |
| 설치(sidecar) | `istioctl install --set profile=default -y` |
| 자동 주입 켜기 | `kubectl label ns netlab istio-injection=enabled` |
| 특정 파드 주입 제외 | 파드 label `sidecar.istio.io/inject: "false"` |
| 설정 동기화 상태 | `istioctl proxy-status` |
| 실제 Envoy 설정 보기 | `istioctl proxy-config listeners|routes|clusters|endpoints <pod>.<ns>` |
| 설정 오류 미리 찾기 | `istioctl analyze -n netlab` / 파일만: `istioctl analyze --use-kube=false x.yaml` |
| 진입 Gateway | `Gateway(gatewayClassName: istio)` + `HTTPRoute` |
| sidecar 로그 수준 변경 | `istioctl proxy-config log <pod> --level debug` |

## 5. LAB

<details class="skydive" markdown="1">
<summary>ChatGPT Skydive와 한 단계씩 실습하기</summary>

**실습 목표**　프록시 주입 전후의 파드 → 버전별 실제 응답 수

1. **Skydive에 요청** “이 실습에서 ‘프록시 주입 전후의 파드’에 해당하는 부분을 짚어 줘. 내가 결과를 예상한 뒤 한 단계씩 안내해 줘.”
2. **직접 실습** 실습 클러스터의 현재 컨텍스트를 확인하세요. 변경 전 상태를 기록하고 아래 절차를 한 묶음씩 진행하세요. 첫 실습은 ‘LAB 1-0. 도구 설치와 클러스터’입니다.
3. **결과 확인** **버전별 실제 응답 수**에 주목하세요. “화면에서 판단의 근거를 짚어 줘. 예상과 다르면 처음 갈라진 지점을 찾아 줘.” 종료 코드와 함께 본문이 요구한 상태나 수치를 직접 확인하세요.

**마무리 질문** namespace에 istio-injection=enabled를 붙였는데 kubectl get pods가 계속 1/1입니다. 이유와 해결책은?

실행기 계획 · 실행 후 직접 확인 11 · [Skydive 사용법](../../../foundations/preparation.md#skydive)

</details>

준비물: Docker가 동작하는 Linux(Ubuntu·Amazon Linux, Windows는 WSL2 Ubuntu), 4 CPU·8GiB, `curl`, `jq`. 아래는 kind 단일 노드 클러스터를 씁니다.

### LAB 1-0. 도구 설치와 클러스터

```bash
mkdir -p ~/netlab/bin && cd ~/netlab
export PATH=$HOME/netlab/bin:$PATH

# kubectl, kind
curl -sLo bin/kubectl https://dl.k8s.io/release/v1.35.0/bin/linux/amd64/kubectl
curl -sLo bin/kind https://kind.sigs.k8s.io/dl/v0.31.0/kind-linux-amd64
chmod +x bin/kubectl bin/kind

# Istio 1.32.1 (istioctl + samples 폴더)
curl -sL https://istio.io/downloadIstio | ISTIO_VERSION=1.32.1 sh -
export PATH=$HOME/netlab/istio-1.32.1/bin:$PATH
istioctl version --remote=false

cat > kind-istio.yaml <<'EOF'
kind: Cluster
apiVersion: kind.x-k8s.io/v1alpha4
name: istio-lab
EOF
kind create cluster --config kind-istio.yaml --image kindest/node:v1.35.0
kubectl get nodes
```

출력 예시:
```text
client version: 1.32.1
...
NAME                      STATUS   ROLES           AGE   VERSION
istio-lab-control-plane   Ready    control-plane   40s   v1.35.0
```

> cgroup v1 호스트(오래된 커널·일부 VM)에서는 kubelet이 시작하지 않습니다. 7절 문제 해결의 `failCgroupV1: false` 설정을 넣고 다시 만듭니다.

### LAB 1-1. Istio 설치와 구성 요소 확인

```bash
# Gateway API CRD (Istio 1.32 문서 기준 v1.6.1)
kubectl get crd gateways.gateway.networking.k8s.io >/dev/null 2>&1 || \
  kubectl apply --server-side -f https://github.com/kubernetes-sigs/gateway-api/releases/download/v1.6.1/standard-install.yaml

istioctl install --set profile=default -y
kubectl -n istio-system get pods
kubectl get crd | grep -c istio.io
```

출력 예시:
```text
✔ Istio core installed ⛵️
✔ Istiod installed 🧠
✔ Ingress gateways installed 🛬
✔ Installation complete
NAME                                    READY   STATUS    RESTARTS   AGE
istio-ingressgateway-6c8f7b8d6b-x2k9p   1/1     Running   0          30s
istiod-5d9c8d7b9f-q8m2l                 1/1     Running   0          45s
15
```

`default` profile은 istiod와 예전 방식 ingress gateway를 설치합니다. 이 강의는 Gateway API로 별도 Gateway를 만듭니다. CRD 15개는 이 리포에서 `istioctl manifest generate --set profile=default`로 실제로 센 값입니다.

### LAB 1-2. 주입 전후 비교

```bash
kubectl create ns netlab
kubectl -n netlab apply -f istio-1.32.1/samples/helloworld/helloworld.yaml
kubectl -n netlab apply -f istio-1.32.1/samples/curl/curl.yaml
kubectl -n netlab wait --for=condition=Ready pod --all --timeout=180s
kubectl -n netlab get pods
```

출력 예시 (아직 label 없음 → 컨테이너 1개):
```text
NAME                             READY   STATUS    RESTARTS   AGE
curl-6b9c8d7f8d-abcde            1/1     Running   0          20s
helloworld-v1-7d9f6b8b4c-fghij   1/1     Running   0          20s
helloworld-v2-6c8d7b9f5d-klmno   1/1     Running   0          20s
```

```bash
kubectl label ns netlab istio-injection=enabled
kubectl -n netlab rollout restart deploy
kubectl -n netlab rollout status deploy/helloworld-v1
kubectl -n netlab get pods
POD=$(kubectl -n netlab get pod -l app=helloworld,version=v1 -o jsonpath='{.items[0].metadata.name}')
kubectl -n netlab get pod "$POD" -o jsonpath='{.spec.initContainers[*].name}{"\n"}{.spec.containers[*].name}{"\n"}'
```

출력 예시:
```text
NAME                             READY   STATUS    RESTARTS   AGE
curl-7f9d6c8b5f-pqrst            2/2     Running   0          15s
helloworld-v1-5b8c9d7f6c-uvwxy   2/2     Running   0          15s
helloworld-v2-7c9d8b6f4d-zabcd   2/2     Running   0          15s
istio-init
helloworld istio-proxy
```

label은 **이미 떠 있는 파드를 바꾸지 않습니다.** 재시작해서 새로 만들어진 파드에만 sidecar가 들어갑니다. (Istio 1.32에서 istio-proxy는 native sidecar로 initContainers에 들어갈 수 있습니다. 그때는 initContainers 줄에 `istio-init istio-proxy`가 함께 보입니다.)

### LAB 1-3. mesh 안 호출과 v1/v2 분배 세기

```bash
CURL=$(kubectl -n netlab get pod -l app=curl -o jsonpath='{.items[0].metadata.name}')
kubectl -n netlab exec "$CURL" -c curl -- curl -s helloworld:5000/hello

for i in $(seq 1 20); do
  kubectl -n netlab exec "$CURL" -c curl -- curl -s helloworld:5000/hello
done | awk '{print $3}' | sort | uniq -c
```

출력 예시:
```text
Hello version: v1, instance: helloworld-v1-5b8c9d7f6c-uvwxy
     10 v1,
      9 v2,
```

정책이 없으면 Service의 endpoint 두 개에 고르게(round robin 계열) 나눕니다. 20건이라 정확히 10:10이 아닐 수 있습니다.

응답 header에서 sidecar를 거쳤다는 흔적을 봅니다.

```bash
kubectl -n netlab exec "$CURL" -c curl -- curl -sI helloworld:5000/hello | grep -iE 'server|x-envoy'
```

```text
server: envoy
x-envoy-upstream-service-time: 3
```

### LAB 1-4. istiod가 내려준 설정 읽기

```bash
istioctl proxy-status
istioctl proxy-config listeners "$CURL.netlab" --port 5000
istioctl proxy-config routes "$CURL.netlab" --name 5000 -o json | jq -r '.[0].virtualHosts[].name' | head -3
istioctl proxy-config clusters "$CURL.netlab" --fqdn helloworld.netlab.svc.cluster.local
istioctl proxy-config endpoints "$CURL.netlab" --cluster "outbound|5000||helloworld.netlab.svc.cluster.local"
```

출력 예시:
```text
NAME                              CLUSTER      ISTIOD                    VERSION   SUBSCRIBED TYPES
curl-7f9d6c8b5f-pqrst.netlab      Kubernetes   istiod-5d9c8d7b9f-q8m2l   1.32.1    4 (CDS,LDS,EDS,RDS)
helloworld-v1-...netlab           Kubernetes   istiod-5d9c8d7b9f-q8m2l   1.32.1    4 (CDS,LDS,EDS,RDS)
...
ADDRESSES PORT MATCH                                DESTINATION
0.0.0.0   5000 Trans: raw_buffer; App: http/1.1,h2c Route: 5000
0.0.0.0   5000 ALL                                  PassthroughCluster
helloworld.netlab.svc.cluster.local:5000
...
SERVICE FQDN                          PORT SUBSET DIRECTION TYPE DESTINATION RULE
helloworld.netlab.svc.cluster.local   5000 -      outbound  EDS
ENDPOINT          STATUS    OUTLIER CHECK CLUSTER
10.244.0.12:5000  HEALTHY   OK            outbound|5000||helloworld.netlab.svc.cluster.local
10.244.0.13:5000  HEALTHY   OK            outbound|5000||helloworld.netlab.svc.cluster.local
```

이 표는 Envoy 강의의 listener → route → cluster → endpoint와 **같은 구조**입니다. 차이는 사람이 파일로 쓰지 않고 istiod가 Kubernetes Service를 보고 만들었다는 점입니다. cluster 이름 `outbound|포트|subset|FQDN` 형식은 다음 강의(subset)에서 다시 씁니다.

### LAB 1-5. Gateway API로 밖에서 들어오기

```bash
cat <<'EOF' | kubectl apply -f -
apiVersion: gateway.networking.k8s.io/v1
kind: Gateway
metadata:
  name: hello-gw
  namespace: netlab
spec:
  gatewayClassName: istio
  listeners:
  - name: http
    port: 80
    protocol: HTTP
    allowedRoutes:
      namespaces:
        from: Same
---
apiVersion: gateway.networking.k8s.io/v1
kind: HTTPRoute
metadata:
  name: hello
  namespace: netlab
spec:
  parentRefs:
  - name: hello-gw
  rules:
  - matches:
    - path:
        type: PathPrefix
        value: /hello
    backendRefs:
    - name: helloworld
      port: 5000
EOF
kubectl -n netlab wait --for=condition=programmed gateway/hello-gw --timeout=120s
kubectl -n netlab get gateway,httproute
kubectl -n netlab get httproute hello -o json | jq '.status.parents[0].conditions[] | {type,status,reason}'
```

출력 예시:
```text
gateway.gateway.networking.k8s.io/hello-gw programmed
NAME                                         CLASS   ADDRESS   PROGRAMMED   AGE
gateway.gateway.networking.k8s.io/hello-gw   istio             True         20s
NAME                                        HOSTNAMES   AGE
httproute.gateway.networking.k8s.io/hello               20s
{ "type": "Accepted", "status": "True", "reason": "Accepted" }
{ "type": "ResolvedRefs", "status": "True", "reason": "ResolvedRefs" }
```

kind에는 LoadBalancer IP를 줄 장치가 없어 ADDRESS가 비어 있습니다. port-forward로 Gateway Service에 붙습니다.

```bash
kubectl -n netlab port-forward svc/hello-gw-istio 8080:80 >/dev/null 2>&1 &
sleep 2
curl -s localhost:8080/hello
curl -s -o /dev/null -w '%{http_code}\n' localhost:8080/other
kill %1
```

```text
Hello version: v2, instance: helloworld-v2-7c9d8b6f4d-zabcd
404
```

`/other`의 404는 앱이 아니라 **Gateway Envoy가 route를 못 찾아서** 낸 응답입니다(helloworld 로그에 기록이 없음).

### LAB 1-6. 사건: sidecar 없는 파드가 섞이면

```bash
kubectl -n netlab run nomesh --image=curlimages/curl:8.23.0 \
  --labels=sidecar.istio.io/inject=false --restart=Never --command -- sleep 3600
kubectl -n netlab wait --for=condition=Ready pod/nomesh --timeout=60s
kubectl -n netlab get pod nomesh
kubectl -n netlab exec nomesh -- curl -s helloworld:5000/hello
```

```text
NAME     READY   STATUS    RESTARTS   AGE
nomesh   1/1     Running   0          10s
Hello version: v1, instance: helloworld-v1-5b8c9d7f6c-uvwxy
```

기본(PERMISSIVE) 모드에서는 mesh 밖 평문 요청도 받아 줍니다. I-03에서 STRICT로 바꾸면 이 요청이 끊깁니다. 이 파드는 I-03까지 남겨 둡니다.

### 정리 (다음 강의로 이어서 할 경우 건너뜀)

```bash
kind delete cluster --name istio-lab
```

## 6. 제약사항과 주의점

| 제약 | 무슨 일이 생기나 | 어떻게 대비하나 |
| --- | --- | --- |
| label은 새 파드에만 적용 | label 붙인 뒤에도 기존 파드는 1/1 | `kubectl rollout restart` |
| 파드마다 Envoy 1개 | 파드 수만큼 CPU·메모리(대략 수십 MiB씩)와 지연(왕복 두 번 프록시) 증가 | 리소스 request 지정, 규모가 크면 ambient(I-04) 검토 |
| 앱이 sidecar보다 먼저 네트워크 사용 | 시작 직후 요청 실패 | native sidecar(K8s 1.29+) 사용 또는 `holdApplicationUntilProxyStarts` |
| Job/CronJob 종료 | 앱이 끝나도 sidecar가 남아 Job이 완료되지 않음 | native sidecar 모드면 해결, 아니면 종료 시 `curl -XPOST localhost:15020/quitquitquit` |
| iptables 권한 | istio-init은 NET_ADMIN 권한 필요 | 권한 제한 클러스터는 istio-cni 사용 |
| 포트 이름·appProtocol | 프로토콜을 잘못 추측하면 HTTP 기능(route, retry)이 안 붙음 | Service port name을 `http-*`, `grpc-*`로 하거나 `appProtocol` 지정 |
| kind에는 LoadBalancer 없음 | Gateway ADDRESS가 비어 있음 | port-forward, NodePort, 또는 MetalLB/cloud-provider-kind |
| istiod 장애 | 기존 트래픽은 유지, 새 파드·설정 변경·인증서 갱신이 멈춤 | istiod 2개 이상, PDB |

## 7. 문제 해결

| 증상 | 먼저 볼 것 |
| --- | --- |
| 파드가 1/1 (sidecar 없음) | namespace label, 파드의 `sidecar.istio.io/inject`, `kubectl get mutatingwebhookconfiguration`, 재시작 여부 |
| 파드가 1/2에서 멈춤 | `kubectl logs <pod> -c istio-proxy`의 xDS 연결 오류, istiod 상태 |
| `proxy-status`에 STALE 또는 목록에 없음 | istiod 로그, 15012 연결, NetworkPolicy가 istio-system을 막는지 |
| Gateway가 PROGRAMMED False | `kubectl describe gateway`의 reason, GatewayClass `istio` 존재 여부 |
| HTTPRoute Accepted False | parentRefs 이름·namespace, Gateway `allowedRoutes` |
| HTTPRoute ResolvedRefs False | backendRefs Service 이름·포트, 다른 namespace면 ReferenceGrant |
| 404 + `server: istio-envoy` | Gateway route 불일치. `istioctl proxy-config routes deploy/hello-gw-istio -n netlab` |
| kind 생성 시 kubelet unhealthy, 로그에 `cgroup v1 ... unsupported` | kind 설정에 아래 패치 추가 후 재생성 |

```yaml
kubeadmConfigPatches:
- |
  kind: KubeletConfiguration
  failCgroupV1: false
```

cgroup v1 VM에서는 실제로 이 오류가 납니다. 패치 후에도 중첩 컨테이너 실행(`runc ... can't get final child's PID`)이 막혀 있으면 그 호스트에서는 kind를 쓸 수 없으니 일반 Ubuntu VM·WSL2로 옮깁니다.

## 확인 문제

1. namespace에 `istio-injection=enabled`를 붙였는데 `kubectl get pods`가 계속 1/1입니다. 이유와 해결책은?
2. curl 파드 안의 앱은 평문 HTTP로 요청했습니다. 실제 네트워크에서 암호화는 어디서 시작하고 어디서 끝날까요?
3. `/other` 요청의 404를 helloworld 앱이 냈는지 Gateway가 냈는지 어떻게 구별하나요?
4. istiod 파드를 지우면 지금 오가는 요청은 끊길까요?

<details><summary>답 보기</summary>

1. label은 파드 생성 시점에만 적용됩니다. `kubectl -n netlab rollout restart deploy`로 파드를 새로 만들면 2/2가 됩니다.
2. curl 파드의 istio-proxy가 mTLS를 시작하고, helloworld 파드의 istio-proxy가 풀어 localhost로 앱에 넘깁니다. 파드 밖 네트워크 구간만 암호화됩니다.
3. helloworld 로그에 요청이 없고, 응답이 `server: istio-envoy`이며 Gateway access log의 response flag가 `NR`(no route)입니다.
4. 끊기지 않습니다. 각 Envoy는 받은 설정을 메모리에 유지합니다. 다만 새 파드 주입, 설정 변경, 인증서 갱신이 멈춥니다.

</details>

---

[← Cilium C-03 정책·Hubble](../../cilium-gateway/lessons/03-policy-hubble-troubleshooting.md) · [Istio 시작](../README.md) · [다음: I-02 트래픽 정책 →](02-traffic-policy.md)
